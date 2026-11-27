# -*- coding: utf-8 -*-
from typing import Annotated, List, Optional
from pytz import timezone, UTC
from odoo.exceptions import UserError
from fastapi import APIRouter, Depends, HTTPException, Path

from ..dependencies import authenticated_fastapi_endpoint
from ..schemas import ResponseEndpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.addons.th_fastapi.routers.th_sync_router_mixin import ThSyncRouterMixin

import time
import logging

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["CareHistory CRM"])
_th_sync_mixin = ThSyncRouterMixin()


def _th_build_response_data(env, lead):
    preview = ''
    name = ''
    user_id = False
    th_uuid_user = ''

    if not lead:
        return False
    crm_id = env['crm.lead'].search([('partner_id', '=', lead.partner_id.id), ('th_origin_id', '=', lead.th_origin_id.id),
                                 ('id', '!=', lead.id), ('th_is_a_duplicate_opportunity', '=', False),
                                 ('type', '=', 'opportunity')], order='id asc')
    if len(crm_id) > 1:
        crm_id = env['crm.lead'].sudo().search(
            [('id', '!=', env.id), ('th_origin_id', '=', lead.th_origin_id.id),
             ('partner_id', '=', lead.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False),
             ('th_is_close_lead', '=', False)])
        if not crm_id:
            crm_id = env['crm.lead'].sudo().search(
                [('id', '!=', lead.id), ('th_origin_id', '=', lead.th_origin_id.id),
                 ('partner_id', '=', lead.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)], limit=1)

    lead = lead.sudo()
    name = crm_id.name or ''
    th_uuid_user = crm_id.user_id.th_uuid if crm_id.user_id else ''

# dùng sudo tránh lỗi thiếu quyền
    messages = env['mail.message'].sudo().search(
        [('res_id', '=', crm_id.id), ('model', '=', 'crm.lead')],
        order='id asc'
    )

    for mes in messages:
        mes_date = UTC.localize(mes.date).astimezone(
            timezone(env.user.tz or 'Asia/Ho_Chi_Minh')
        ).replace(tzinfo=None)

        if mes.subtype_id and mes.subtype_id.id == env.ref('crm.mt_lead_create').id:
            preview = f"<b>{mes.author_id.name}</b>: tạo cơ hội vào <i>{mes_date}</i><br/>{preview}"

        elif mes.subtype_id and mes.subtype_id.id in [
            env.ref('mail.mt_note').id,
            env.ref('crm.mt_lead_stage').id
        ]:
            if not mes.body and mes.tracking_value_ids:
                add_mes = ""
                add_mes += f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã cập nhật<br/>"

                for track in mes.tracking_value_ids:
                    if track.field_type in ["many2one", "many2many", "char", "selection"]:
                        add_mes += f"{track.field_desc}: {track.old_value_char or 'Không'} --> {track.new_value_char or 'Không'}<br/>"
                    elif track.field_type in ["date", "datetime"]:
                        old_val = (
                            track.old_value_datetime.astimezone(timezone(env.user.tz or 'Asia/Ho_Chi_Minh')).strftime("%Y-%m-%d %H:%M:%S")
                            if track.old_value_datetime else "Không"
                        )
                        new_val = (
                            track.new_value_datetime.astimezone(timezone(env.user.tz or 'Asia/Ho_Chi_Minh')).strftime("%Y-%m-%d %H:%M:%S")
                            if track.new_value_datetime else "Không"
                        )
                        add_mes += f"{track.field_desc}: {old_val} --> {new_val}<br/>"
                    elif track.field_type == "float":
                        add_mes += f"{track.field_desc}: {track.old_value_float or 'Không'} --> {track.new_value_float or 'Không'}<br/>"
                    elif track.field_type == "integer":
                        add_mes += f"{track.field_desc}: {track.old_value_integer or 'Không'} --> {track.new_value_integer or 'Không'}<br/>"
                    elif track.field_type == "text":
                        add_mes += f"{track.field_desc}: {track.old_value_text or 'Không'} --> {track.new_value_text or 'Không'}<br/>"

                if add_mes:
                    preview = f"{add_mes}<br/>{preview}"
            else:
                preview = f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã ghi chú {mes.body or ''} <br/>{preview}"

        elif mes.subtype_id and mes.subtype_id.id == env.ref("mail.mt_comment").id:
            preview = f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã gửi thư {mes.body or ''} <br/>{preview}"

    return {
        "name": name,
        "preview": preview,
        # "user_id": user_id,
        "th_uuid_user": th_uuid_user,
    }


@router.put("/api/th_care_history/{th_uuid}", response_model=ResponseEndpoint)
def th_get_care_history(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của lead crm cần lấy"),
):

    _th_sync_mixin._th_check_auth(fastapi)
    try:
        # dùng sudo tránh lỗi thiếu quyền
        lead_crm = fastapi.env['crm.lead'].sudo().search([('th_uuid', '=', th_uuid)], limit=1)

        if not lead_crm:
            return {
                "status": "error",
                "message": "Không tìm thấy lead CRM",
                "data": None,
                "error_code": "404"
            }
        data = _th_build_response_data(fastapi.env, lead_crm)
        return {
            "status": "success",
            "message": "Lấy lịch sử chăm sóc thành công",
            "data": data,
            "error_code": None
        }
    except Exception as e:
        _logger.error(f"Lỗi khi lấy lịch sử chăm sóc: {str(e)}")
        return {
            "status": "error",
            "message": f"Lỗi khi lấy lịch sử chăm sóc: {str(e)}",
            "data": None,
            "error_code": "500"
        }