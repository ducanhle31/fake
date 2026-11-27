# -*- coding: utf-8 -*-
from typing import Annotated, List, Optional
from pytz import timezone, UTC
from odoo.exceptions import UserError
from fastapi import APIRouter, Depends, HTTPException, Path
from markupsafe import Markup
from odoo import fields

from ..dependencies import authenticated_fastapi_endpoint
from ..schemas import ResponseEndpoint,DataNotify
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.addons.th_fastapi.routers.th_sync_router_mixin import ThSyncRouterMixin

import time
import logging

_logger = logging.getLogger(__name__)
today = fields.Date.today()

router = APIRouter(tags=["CareHistory CRM"])
_th_sync_mixin = ThSyncRouterMixin()


# gửi nội dung khiếu nại sang Sam
def _th_send_notify_data(env, lead, datanotify):
    lead_id = env['crm.lead'].sudo().search(
        [('id', '!=', lead.id), ('th_origin_id', '=', lead.th_origin_id.id),
         ('partner_id', '=', lead.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)])
    if len(lead_id) > 1:
        lead_id = lead_id.filtered(lambda l: not l.th_is_close_lead)[:1]
        if not lead_id:
            lead_id = lead_id[:1]
    new_lead_id = lead.with_context(th_sync=True)
    # lead.with_context(crm_create=True).sudo().th_user_complaints = self.env.uid
    des = lead_id.th_duplicate_description
    if des:
        des = Markup(
            lead_id.th_duplicate_description + "\n" + " Cơ hội " + lead.name + " của " + datanotify['name'] + " Yêu cầu check trùng với mô tả:\n" + datanotify['th_description'])
    else:
        des = Markup(
            "Cơ hội" + lead_id.name + " của " + lead_id.create_uid.name + " Yêu cầu check trùng với mô tả:\n" + datanotify['th_description'])
    lead_id.sudo().with_context(crm_create=True).write({'th_duplicate_description': Markup(des),
                                                        'th_duplicate_date': today,
                                                        'th_duplicate_type': 'need_handle'})
    # new_lead_id.sudo().write({'th_duplicate_date': fields.Date.today(),
    #                           'th_duplicate_type': 'need_handle'
    #                           })
    env['th.duplicate.check.history'].search(
        [('th_lead_samp_id_old', '=', new_lead_id.id), ('th_lead_samp_id_new', '=', lead_id.id)], limit=1).write(
        {'th_duplicate_type': 'need_handle'})

    msg = ("Đã gửi yêu cầu khiếu nại thành công!")
    env['bus.bus']._sendone(
        env.user.partner_id,
        "simple_notification",
        {
            "title": "Thành công",
            "message": msg,
            'sticky': True,
            "warning": False
        }
    )
    new_lead_id.sudo().with_context(crm_create=True).message_post(body=msg)


@router.put("/api/th_send_noti/{th_uuid}", response_model=ResponseEndpoint)
def th_get_care_history(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của lead crm cần lấy"),
    datanotify: DataNotify = None,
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
        _th_send_notify_data(fastapi.env, lead_crm, dict(datanotify))
        return {
            "status": "success",
            "message": "Lấy lịch sử chăm sóc thành công",
            "data": {},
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