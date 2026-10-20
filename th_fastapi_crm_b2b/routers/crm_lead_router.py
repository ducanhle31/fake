# -*- coding: utf-8 -*-
from typing import Annotated, List
from datetime import datetime
from odoo import _

from fastapi import APIRouter, Depends, HTTPException, Path
import re

from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.th_fastapi.routers.th_sync_router_mixin import ThSyncRouterMixin
from odoo.addons.th_fastapi.routers.th_partner_mixin_router import ThPartnerRouterMixin
from ..schemas import ThCrmData, ResponseEndpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi

import time
import logging

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["CRM Cơ hội"])
_th_sync_mixin = ThSyncRouterMixin()
_th_partner_mixin = ThPartnerRouterMixin()
_HANDOVER_ENDPOINT_PATH = '/api/crm_leads/{th_uuid}/handover'


def _th_build_handover_response(
    fastapi,
    crm_data,
    th_uuid,
    start_time,
    status,
    message,
    data=None,
):
    """Tạo response và ghi log thống nhất cho kết quả bàn giao."""
    response = ResponseEndpoint(
        status=status,
        message=message,
        data=data,
    )
    total_time_ms = _th_sync_mixin._th_duration_ms(start_time)
    payload = crm_data.model_dump(exclude_none=True, exclude_unset=True)
    payload['th_uuid'] = th_uuid
    _th_sync_mixin._th_log_api(
        fastapi,
        payload,
        status,
        total_time_ms,
        'crm.lead',
        'th_handover_crm',
        message,
        method='PUT',
        endpoint_path=_HANDOVER_ENDPOINT_PATH,
        status_code=200,
        processing_time_ms=total_time_ms,
        error_details=message if status == 'error' else None,
        response_data=response.model_dump(exclude_none=True),
    )
    return response


def _th_build_crm_vals(values: dict, env) -> dict:
    """
    Chuẩn bị dữ liệu trước khi tạo hoặc cập nhật cơ hội (crm.lead).
    Map các trường uuid sang ID tương ứng.
    """
    field_model_map = {
        'partner_id': 'res.partner',
        'th_origin_id': 'th.origin',
        'user_id': 'res.users',
        'th_channel_id': 'th.info.channel',
        'stage_id': 'crm.stage',
        'th_dividing_ring_id': 'th.dividing.ring',
        'th_source_group_id': 'th.source.group',
        'th_admissions_station_id': 'th.admissions.station',
        'th_admissions_region_id': 'th.admissions.region',
        'th_status_group_id': 'th.status.category',
        'th_status_detail_id': 'th.status.detail',
        'th_major_id': 'th.major',
        'th_graduation_system_id': 'th.graduation.system',
        'th_partner_referred_id': 'res.partner',
        'th_connector_referred_id': 'res.partner',
        'th_ownership_id': 'th.ownership.unit',
        'team_id': 'crm.team',
    }

    #  Gom UUID theo model
    uuids_by_model = {}
    for field_name, model_name in field_model_map.items():
        if field_name in values:
            uuid = values.get(field_name)
            if uuid:
                uuids_by_model.setdefault(model_name, set()).add(uuid)

    id_map_by_model = {}
    for model_name, uuid_set in uuids_by_model.items():
        recs = env[model_name].sudo().search([('th_uuid', 'in', list(uuid_set))])
        id_map_by_model[model_name] = {rec.th_uuid: rec.id for rec in recs}

    # Gán lại giá trị Many2one
    for field_name, model_name in field_model_map.items():
        if field_name in values:
            uuid = values.get(field_name)
            if uuid:
                values[field_name] = id_map_by_model.get(model_name, {}).get(uuid, False)
            else:
                values[field_name] = False

    return values


# check trùng và thông báo
def _th_check_dup_notify(env, new_lead):
    msg = ""
    exist_lead = env['crm.lead'].sudo().search(
        [('id', '!=', new_lead.id), ('th_origin_id', '=', new_lead.th_origin_id.id),
         ('partner_id', '=', new_lead.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)])
    if len(exist_lead) > 1:
        exist_lead_filtered = exist_lead.filtered(lambda l: not l.th_is_close_lead)[:1]
        if not exist_lead_filtered:
            exist_lead_filtered = exist_lead[:1]
        exist_lead = exist_lead_filtered
    if exist_lead:
        msg = (" Cơ hội này đã trùng với cơ hội %s Số điện thoại: %s" % (exist_lead.name, exist_lead.partner_id.phone))
    return msg


# check trùng nếu cơ hội cũ bị thua
def _th_check_dup_notify_lose_lead(env, new_lead):
    if new_lead.th_is_a_duplicate_opportunity:
        return '', ''
    msg = ""
    exist_lead = env['crm.lead'].sudo().search(
        [
            ('id', '!=', new_lead.id),
            ('th_origin_id', '=', new_lead.th_origin_id.id),
            ('partner_id', '=', new_lead.partner_id.id),
            ('th_is_a_duplicate_opportunity', '=', True),
            ('th_ownership_id.th_type', '!=', 'aum')
        ],
        order='write_date desc',
        limit=1,
    )

    if exist_lead:
        msg = _(
            "Phân xử trùng theo ma trận, cơ hội %s - Thắng, cơ hội %s - Thua"
        ) % (
            new_lead.name,
            exist_lead.name,
        )
    return msg, exist_lead.th_uuid


@router.post("/api/crm_leads", response_model=List[ResponseEndpoint])
def th_sync_crms(
    crms: List[ThCrmData],
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """POST: Đồng bộ (tạo mới) danh sách cơ hội (crm.lead) theo th_uuid."""
    if not crms:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Danh sách cơ hội trống", "error_code": "400"},
        )
    env = fastapi.env

    crm_data = [
        _th_partner_mixin._th_bind_partner_uuid_to_item(
            env=env,
            item=crm,
            name_field="partner_name",
            phone_field="phone",
            email_field="email_from",
            partner_field="partner_id",
            module_xmlid="th_setup_parameters.th_crm_module",
            check_module_param="th_check_partner_module",
        )
        for crm in crms
    ]
    results = _th_sync_mixin._th_execute_create_items(
        fastapi, crm_data, 'crm.lead',
        "create_crm_leads", time.perf_counter(),
        '/api/crm_leads',
        build_vals_fn=_th_build_crm_vals,
    )
    lead_ids = [
        res.data['id']
        for res in results
        if res.status == 'success' and res.data and res.data.get('id')
    ]

    lead_map = {lead.id: lead for lead in env['crm.lead'].browse(lead_ids).exists()}

    for res in results:
        if res.status != 'success' or not res.data or not res.data.get('id'):
            continue

        new_lead = lead_map.get(res.data['id'])
        is_duplead = bool(new_lead and new_lead.th_is_a_duplicate_opportunity)
        losed_lead_noti,lose_lead_uuid = _th_check_dup_notify_lose_lead(env, new_lead)

        # data response trả ngược về b2b
        res.data.update({
            'is_duplead': is_duplead,
            'msg': _th_check_dup_notify(env, new_lead) if is_duplead and new_lead else '',
            'th_uuid': new_lead.th_uuid if new_lead else '',
            'name': new_lead.name if new_lead else '',
            'stage_uuid': new_lead.stage_id.th_uuid if new_lead.stage_id else False,
            'th_customer_code': new_lead.partner_id.th_customer_code if new_lead else '',
            'th_partner_uuid': new_lead.partner_id.th_uuid if new_lead else '',
            'th_partner_name': new_lead.partner_id.name if new_lead else '',
            'lose_lead_uuid': lose_lead_uuid if lose_lead_uuid else '',
            'losed_lead_noti': losed_lead_noti if losed_lead_noti else '',
            'th_registration_date': new_lead.th_registration_date if new_lead.th_registration_date else '',
        })

    return results


@router.put("/api/crm_leads/{th_uuid}", response_model=ResponseEndpoint)
def th_update_crm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần cập nhật"),
    crm_data: ThCrmData = None,
):
    """PUT: Cập nhật cơ hội (crm.lead) theo th_uuid."""
    if not crm_data:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Dữ liệu cơ hội trống", "error_code": "400"},
        )
    return _th_sync_mixin._th_execute_update(
        fastapi, th_uuid,
        crm_data.model_dump(exclude_none=True, exclude_unset=True),
        'crm.lead',
        'th_update_crm', "cơ hội", time.perf_counter(),
        '/api/crm_leads/{th_uuid}',
        build_vals_fn=_th_build_crm_vals,
    )

@router.put("/api/crm_leads/{th_uuid}/handover", response_model=ResponseEndpoint)
def th_handover_crm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần bàn giao"),
    crm_data: ThCrmData = None,
):
    """PUT: Xử lý bàn giao cơ hội (BCM -> Sambala), gán vòng chia và user."""
    start_time = time.perf_counter()
    try:
        if not crm_data:
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": "Dữ liệu bàn giao trống", "error_code": "400"},
            )

        if not crm_data.th_dividing_ring_id:
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": "Cần th_dividing_ring_id", "error_code": "400"},
            )

        _logger.info(f"th_handover_crm: Bắt đầu bàn giao {th_uuid} với dividing_ring {crm_data.th_dividing_ring_id}")

        env = fastapi.env
        crm_lead = env['crm.lead'].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
        if not crm_lead:
            raise HTTPException(status_code=404, detail="Không tìm thấy cơ hội trên Sambala.")

        empty_assignment_data = {
            'assigned_user_th_uuid': None,
            'assigned_user_name': None,
            'assigned_user_email': None,
        }
        dividing_ring = env['th.dividing.ring'].sudo().search(
            [('th_uuid', '=', crm_data.th_dividing_ring_id)],
            limit=1,
        )
        if not dividing_ring:
            return _th_build_handover_response(
                fastapi,
                crm_data,
                th_uuid,
                start_time,
                status='error',
                message='Chưa bàn giao vì không tìm thấy vòng chia trên Sambala.',
                data=empty_assignment_data,
            )

        # Phải xác định được nhân viên trước khi ghi nhận bàn giao để tránh
        # trường hợp API trả lỗi nhưng cơ hội vẫn chuyển sang trạng thái bàn giao.
        assigned_user_id = dividing_ring.with_context(
            th_sync=True,
        ).action_assign_leads_dividing_ring()
        assigned_user = env['res.users'].browse(assigned_user_id).exists()
        if not assigned_user:
            return _th_build_handover_response(
                fastapi,
                crm_data,
                th_uuid,
                start_time,
                status='error',
                message=(
                    'Chưa bàn giao vì không phân công được nhân viên phụ trách trên Sambala. '
                    'Vui lòng kiểm tra lại vòng chia hoặc cấu hình nhân viên.'
                ),
                data=empty_assignment_data,
            )

        _logger.info(
            "th_handover_crm: Phân công user_id=%s từ vòng chia %s",
            assigned_user.id,
            dividing_ring.id,
        )

        crm_lead = crm_lead.with_context(th_sync=True)

        # Ghi vòng chia và nhân viên cùng lúc để crm.lead.write không tự chạy
        # vòng chia thêm một lần. Trạng thái bàn giao được ghi ở lần write sau
        # vì logic crm.lead sẽ tự chia lại nếu state và vòng chia cùng xuất hiện.
        crm_lead.write({
            'th_dividing_ring_id': dividing_ring.id,
            'user_id': assigned_user.id,
        })
        crm_lead.write({
            'state': 'transfer',
            'th_delivery_date': datetime.now(),
        })

        result_data = {
            'assigned_user_th_uuid': assigned_user.th_uuid,
            'assigned_user_name': assigned_user.name,
            'assigned_user_email': assigned_user.login,
        }

        _logger.info(f"th_handover_crm: Hoàn thành bàn giao {th_uuid}")

        return _th_build_handover_response(
            fastapi,
            crm_data,
            th_uuid,
            start_time,
            status='success',
            message='Bàn giao trên Sambala hoàn thành',
            data=result_data,
        )
    except HTTPException:
        raise
    except Exception as e:
        _logger.error(f"th_handover_crm: Lỗi không xác định: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": f"Lỗi xử lý bàn giao: {str(e)}", "error_code": "500"},
        )

@router.delete("/api/crm_leads/{th_uuid}", response_model=ResponseEndpoint)
def th_delete_crm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần xóa"),
):
    """DELETE: Xóa cơ hội (crm.lead) theo th_uuid."""
    return _th_sync_mixin._th_execute_delete(
        fastapi, th_uuid, 'crm.lead',
        'th_delete_crm',
        "cơ hội", time.perf_counter(),
        '/api/crm_leads/{th_uuid}',
    )


@router.put("/api/crm_leads/{th_uuid}/proposal_reuse", response_model=ResponseEndpoint)
def th_proposal_reuse_crm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần đề xuất tái kho"),
):
    """PUT: Xử lý đề xuất tái kho cơ hội từ BCM (partner_portal)."""
    try:
        _logger.info(f"th_proposal_reuse_crm: Bắt đầu đề xuất tái kho {th_uuid}")

        crm_lead = fastapi.env['crm.lead'].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
        if not crm_lead:
            raise HTTPException(status_code=404, detail="Không tìm thấy cơ hội trên Sambala.")

        if crm_lead.th_proposal_reuse and crm_lead.th_proposal_state == 'pending':
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": f"Cơ hội '{crm_lead.name}' đã được đề xuất tái kho và đang chờ duyệt.", "error_code": "400"},
            )

        # Cập nhật trạng thái đề xuất tái kho
        crm_lead.with_context(th_sync=True).write({
            'th_proposal_reuse': True,
            'th_proposal_state': 'pending',
        })

        _logger.info(f"th_proposal_reuse_crm: Hoàn thành đề xuất tái kho {th_uuid}")

        return ResponseEndpoint(
            status='success',
            message=f"Cơ hội '{crm_lead.name}' đã được đề xuất tái kho.",
            data={'th_uuid': th_uuid},
        )
    except HTTPException:
        raise
    except Exception as e:
        _logger.error(f"th_proposal_reuse_crm: Lỗi không xác định: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": f"Lỗi xử lý đề xuất tái kho: {str(e)}", "error_code": "500"},
        )
