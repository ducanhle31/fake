# -*- coding: utf-8 -*-
import datetime
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Path

from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.th_fastapi.routers.th_sync_router_mixin import ThSyncRouterMixin
from odoo.addons.th_fastapi.routers.th_partner_mixin_router import ThPartnerRouterMixin

from ..schemas import ThApmData, ResponseEndpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time
import logging

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["APM Cơ hội"])
_th_sync_mixin = ThSyncRouterMixin()
_th_partner_mixin = ThPartnerRouterMixin()



def _th_build_apm_vals(values: dict, env) -> dict:
    """
    Chuẩn bị dữ liệu trước khi tạo hoặc cập nhật cơ hội (th.apm).
    Map các trường uuid sang ID tương ứng.
    """
    if 'th_partner_id' in values:
        uuid = values.get('th_partner_id')
        if uuid:
            rec = env['res.partner'].search([('th_uuid', '=', uuid)], limit=1)
            if not rec:
                values.pop('th_partner_id', None)
            else:
                values['th_partner_id'] = rec.id
        else:
            values.pop('th_partner_id', None)

    if 'th_partner_reference_id' in values:
        uuid = values.get('th_partner_reference_id')
        if uuid:
            rec = env['res.partner'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_partner_reference_id'] = rec.id if rec else False
        else:
            values['th_partner_reference_id'] = False

    if 'th_origin_id' in values:
        uuid = values.get('th_origin_id')
        if uuid:
            rec = env['th.origin'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_origin_id'] = rec.id if rec else False
        else:
            values['th_origin_id'] = False

    if 'th_user_id' in values:
        uuid = values.get('th_user_id')
        if uuid:
            rec = env['res.users'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_user_id'] = rec.id if rec else False
        else:
            values['th_user_id'] = False

    if 'th_ownership_unit_id' in values:
        uuid = values.get('th_ownership_unit_id')
        if uuid:
            rec = env['th.ownership.unit'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_ownership_unit_id'] = rec.id if rec else False
        else:
            values['th_ownership_unit_id'] = False

    if 'th_stage_id' in values:
        uuid = values.get('th_stage_id')
        if uuid:
            rec = env['th.apm.level'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_stage_id'] = rec.id if rec else False
        else:
            values['th_stage_id'] = False

    if 'th_status_category_id' in values:
        uuid = values.get('th_status_category_id')
        if uuid:
            rec = env['th.status.category'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_status_category_id'] = rec.id if rec else False
        else:
            values['th_status_category_id'] = False

    if 'th_status_detail_id' in values:
        uuid = values.get('th_status_detail_id')
        if uuid:
            rec = env['th.status.detail'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_status_detail_id'] = rec.id if rec else False
        else:
            values['th_status_detail_id'] = False

    if 'th_processing_status_id' in values:
        uuid = values.get('th_processing_status_id')
        if uuid:
            rec = env['th.processing.status'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_processing_status_id'] = rec.id if rec else False
        else:
            values['th_processing_status_id'] = False

    if 'th_campaign_id' in values:
        uuid = values.get('th_campaign_id')
        if uuid:
            rec = env['th.apm.campaign'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_campaign_id'] = rec.id if rec else False
        else:
            values['th_campaign_id'] = False

    if 'th_source_group_id' in values:
        uuid = values.get('th_source_group_id')
        if uuid:
            rec = env['th.source.group'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_source_group_id'] = rec.id if rec else False
        else:
            values['th_source_group_id'] = False

    if 'th_channel_id' in values:
        uuid = values.get('th_channel_id')
        if uuid:
            rec = env['th.info.channel'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_channel_id'] = rec.id if rec else False
        else:
            values['th_channel_id'] = False

    if 'th_apm_dividing_ring_id' in values:
        uuid = values.get('th_apm_dividing_ring_id')
        if uuid:
            rec = env['th.apm.dividing.ring'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_apm_dividing_ring_id'] = rec.id if rec else False
        else:
            values['th_apm_dividing_ring_id'] = False

    if 'th_lead_apm_source_id' in values:
        uuid = values.get('th_lead_apm_source_id')
        if uuid:
            rec = env['th.apm'].search([('th_uuid', '=', uuid)], limit=1)
            values['th_lead_apm_source_id'] = rec.id if rec else False
        else:
            values['th_lead_apm_source_id'] = False

    # Map th_product_ids (list uuid product.product) sang Many2many command
    if 'th_product_ids' in values:
        uuids = values.get('th_product_ids') or []
        if uuids:
            products = env['product.product'].search([('th_uuid', 'in', uuids)])
            values['th_product_ids'] = [(6, 0, products.ids)]
            if len(uuids) != len(products):
                values['th_warning_message'] = f"Số lượng sản phẩm không khớp: {len(uuids)} != {len(products)}"
        else:
            values['th_product_ids'] = [(6, 0, [])]

    # Map th_product_category_ids (list uuid product.category) sang Many2many command
    if 'th_product_category_ids' in values:
        uuids = values.get('th_product_category_ids') or []
        if uuids:
            categories = env['product.category'].search([('th_uuid', 'in', uuids)])
            values['th_product_category_ids'] = [(6, 0, categories.ids)]
            if len(uuids) != len(categories):
                existing_warning = values.get('th_warning_message', '')
                values['th_warning_message'] = f"{existing_warning} Số lượng danh mục không khớp: {len(uuids)} != {len(categories)}"
        else:
            values['th_product_category_ids'] = [(6, 0, [])]

    if 'th_estimated_level_up_date' in values and not values['th_estimated_level_up_date']:
        values['th_estimated_level_up_date'] = False

    return values


@router.post("/api/apm_leads", response_model=List[ResponseEndpoint])
def th_sync_apms(
    apms: List[ThApmData],
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """POST: Đồng bộ (tạo mới) danh sách cơ hội (th.apm) theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)
    if not apms:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Danh sách cơ hội trống", "error_code": "400"},
        )

    env = fastapi.env

    apm_data = [
        _th_partner_mixin._th_bind_partner_uuid_to_item(
            env=env,
            item=apm,
            name_field="th_partner_name",
            phone_field="th_partner_phone",
            email_field="th_partner_email",
            partner_field="th_partner_id",
            module_xmlid="th_setup_parameters.th_apm_module",
            check_module_param="th_check_partner_module",
        )
        for apm in apms
    ]

    for apm in apm_data:
        apm.th_partner_name = None

    results = _th_sync_mixin._th_execute_create_items(
        fastapi, apm_data, 'th.apm',
        "cơ hội", time.perf_counter(),
        '/api/apm_leads',
        build_vals_fn=_th_build_apm_vals,
    )

    apm_ids = [
        res.data['id']
        for res in results
        if res.status == 'success' and res.data and res.data.get('id')
    ]

    apm_map = {apm.id: apm for apm in env['th.apm'].sudo().browse(apm_ids).exists()}

    for res in results:
        if res.status != 'success' or not res.data or not res.data.get('id'):
            continue

        apm_rec = apm_map.get(res.data['id'])
        if not apm_rec:
            continue

        res.data['th_uuid'] = apm_rec.th_uuid or ''
        res.data['name'] = apm_rec.name or ''
        res.data['th_customer_code'] = apm_rec.th_partner_id.th_customer_code if apm_rec.th_partner_id else ''
        res.data['th_is_a_duplicate_opportunity'] = apm_rec.th_is_a_duplicate_opportunity
        res.data['th_duplicate_processed_lead'] = apm_rec.th_duplicate_processed_lead
        res.data['th_duplicate_description'] = apm_rec.th_duplicate_description or ''
        res.data['th_duplicate_date'] = apm_rec.th_duplicate_date.strftime('%Y-%m-%d') if apm_rec.th_duplicate_date else None
        res.data['th_duplicate_type'] = apm_rec.th_duplicate_type or ''
        res.data['th_dup_state'] = apm_rec.th_dup_state or ''
        res.data['th_selection_dup_result'] = apm_rec.th_selection_dup_result or ''
        res.data['th_dup_need_admin'] = apm_rec.th_dup_need_admin
        res.data['th_is_under_complaint'] = apm_rec.th_is_under_complaint
        res.data['th_is_close_lead'] = apm_rec.th_is_close_lead
        res.data['th_lead_apm_source_id'] = apm_rec.th_lead_apm_source_id.th_uuid if apm_rec.th_lead_apm_source_id else ''
        res.data['th_duplicate_log_note'] = apm_rec._th_get_duplicate_log_note() or ''
        res.data['th_estimated_level_up_date'] = apm_rec.th_estimated_level_up_date.strftime('%Y-%m-%d') if apm_rec.th_estimated_level_up_date else None
    return results

@router.put("/api/apm_leads/{th_uuid}", response_model=ResponseEndpoint)
def th_update_apm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần cập nhật"),
    apm_data: ThApmData = None,
):
    """PUT: Cập nhật cơ hội (th.apm) theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)
    if not apm_data:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Dữ liệu cơ hội trống", "error_code": "400"},
        )
    raw_values = apm_data.model_dump(exclude_none=True, exclude_unset=True)
    raw_values.pop('th_partner_name', None)

    res = _th_sync_mixin._th_execute_update(
        fastapi, th_uuid,
        raw_values,
        'th.apm',
        'th_update_apm', "cơ hội", time.perf_counter(),
        '/api/apm_leads/{th_uuid}',
        build_vals_fn=_th_build_apm_vals,
    )
    if res.status == 'success' and res.data and res.data.get('id'):
        apm_rec = fastapi.env['th.apm'].sudo().browse(res.data['id'])
        if apm_rec.exists():
            res.data['th_uuid'] = apm_rec.th_uuid or ''
            res.data['name'] = apm_rec.name or ''
            res.data['th_customer_code'] = apm_rec.th_partner_id.th_customer_code if apm_rec.th_partner_id else ''
            res.data['th_is_a_duplicate_opportunity'] = apm_rec.th_is_a_duplicate_opportunity
            res.data['th_duplicate_processed_lead'] = apm_rec.th_duplicate_processed_lead
            res.data['th_duplicate_description'] = apm_rec.th_duplicate_description or ''
            res.data['th_duplicate_date'] = apm_rec.th_duplicate_date.strftime('%Y-%m-%d') if apm_rec.th_duplicate_date else None
            res.data['th_duplicate_type'] = apm_rec.th_duplicate_type or ''
            res.data['th_dup_state'] = apm_rec.th_dup_state or ''
            res.data['th_selection_dup_result'] = apm_rec.th_selection_dup_result or ''
            res.data['th_dup_need_admin'] = apm_rec.th_dup_need_admin
            res.data['th_is_under_complaint'] = apm_rec.th_is_under_complaint
            res.data['th_is_close_lead'] = apm_rec.th_is_close_lead
            res.data['th_lead_apm_source_id'] = apm_rec.th_lead_apm_source_id.th_uuid if apm_rec.th_lead_apm_source_id else ''
            res.data['th_duplicate_log_note'] = apm_rec._th_get_duplicate_log_note() or ''
            res.data['th_estimated_level_up_date'] = apm_rec.th_estimated_level_up_date.strftime('%Y-%m-%d') if apm_rec.th_estimated_level_up_date else None
    return res


@router.delete("/api/apm_leads/{th_uuid}", response_model=ResponseEndpoint)
def th_delete_apm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần xóa"),
):
    """DELETE: Xóa cơ hội (th.apm) theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)
    return _th_sync_mixin._th_execute_delete(
        fastapi, th_uuid, 'th.apm',
        'th_delete_apm',
        "cơ hội", time.perf_counter(),
        '/api/apm_leads/{th_uuid}',
    )

@router.put("/api/apm_leads/{th_uuid}/handover", response_model=ResponseEndpoint)
def th_handover_apm(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của cơ hội cần bàn giao"),
    apm_data: ThApmData = None,
):
    """PUT: Xử lý bàn giao cơ hội (BPM -> Sambala), gán vòng chia và user."""
    try:
        if not apm_data:
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": "Dữ liệu bàn giao trống", "error_code": "400"},
            )

        if not apm_data.th_apm_dividing_ring_id:
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": "Cần th_apm_dividing_ring_id", "error_code": "400"},
            )

        _logger.info(
            f"th_handover_apm: Bắt đầu bàn giao {th_uuid} với "
            f"dividing_ring={apm_data.th_apm_dividing_ring_id}, "
            f"user_uuid={apm_data.th_user_id}"
        )

        update_payload = {'th_apm_dividing_ring_id': apm_data.th_apm_dividing_ring_id}
        if apm_data.th_user_id:
            update_payload['th_user_id'] = apm_data.th_user_id

        # Cập nhật vòng chia (và user nếu có) lên Sambala
        _th_sync_mixin._th_execute_update(
            fastapi, th_uuid,
            update_payload,
            'th.apm',
            'th_handover_apm', "cơ hội", time.perf_counter(),
            '/api/apm_leads/{th_uuid}/handover',
            build_vals_fn=_th_build_apm_vals,
        )

        apm_lead = fastapi.env['th.apm'].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
        if not apm_lead:
            raise HTTPException(status_code=404, detail="Không tìm thấy cơ hội trên Sambala.")

        apm_lead = apm_lead.with_context(th_sync=True)

        assigned_user_obj = None

        if apm_data.th_user_id:
            user_from_bpm = fastapi.env['res.users'].sudo().search(
                [('th_uuid', '=', apm_data.th_user_id)], limit=1
            )
            if user_from_bpm and user_from_bpm.exists():
                assigned_user_obj = user_from_bpm
                _logger.info(f"th_handover_apm: Dùng user từ BPM: {assigned_user_obj.name}")
            else:
                _logger.warning(
                    f"th_handover_apm: Không tìm thấy user với uuid={apm_data.th_user_id} trên Sambala."
                )

        if not assigned_user_obj and apm_lead.th_apm_dividing_ring_id:
            try:
                assigned_user = apm_lead.th_apm_dividing_ring_id.action_assign_leads_dividing_ring()
                _logger.info(f"th_handover_apm: Kết quả chia vòng assigned_user={assigned_user}")
                if assigned_user:
                    if isinstance(assigned_user, int):
                        assigned_user_obj = fastapi.env['res.users'].sudo().browse(assigned_user)
                    else:
                        assigned_user_obj = assigned_user
                    if not (assigned_user_obj and assigned_user_obj.exists()):
                        assigned_user_obj = None
            except AttributeError as e:
                _logger.warning(f"th_handover_apm: action_assign_leads_dividing_ring không tồn tại: {str(e)}")
            except Exception as e:
                _logger.error(f"th_handover_apm: Lỗi chia vòng: {str(e)}", exc_info=True)

        update_vals = {'is_handed_over': True}
        if assigned_user_obj:
            update_vals['th_user_id'] = assigned_user_obj.id
        apm_lead.sudo().write(update_vals)

        result_data = {
            'assigned_user_apm_uuid': assigned_user_obj.th_uuid if assigned_user_obj else None,
            'assigned_user_apm_name': assigned_user_obj.name if assigned_user_obj else None,
        }

        if not assigned_user_obj:
            return ResponseEndpoint(
                status='warning',
                message='Đã bàn giao nhưng chưa phân công được người chăm sóc trên Sambala. Vui lòng kiểm tra lại vòng chia hoặc cấu hình nhân viên.',
                data=result_data,
            )

        _logger.info(f"th_handover_apm: Hoàn thành bàn giao {th_uuid}, user={assigned_user_obj.name}")

        return ResponseEndpoint(
            status='success',
            message='Bàn giao trên Sambala hoàn thành',
            data=result_data,
        )
    except HTTPException:
        raise
    except Exception as e:
        _logger.error(f"th_handover_apm: Lỗi không xác định: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": f"Lỗi xử lý bàn giao: {str(e)}", "error_code": "500"},
        )
