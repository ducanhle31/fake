# -*- coding: utf-8 -*-
from typing import Annotated, List, Optional

from odoo.exceptions import UserError
from fastapi import APIRouter, Depends, HTTPException, Path

from ..dependencies import authenticated_fastapi_endpoint
from ..schemas import MailMessageData, ResponseEndpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time
import logging

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["Lognote CRM"])


# log đồng bộ
def _th_write_mail_message_log(fastapi, data: object, state: str, duration: str,
                         function_name: str = None, description: str = None):
    fastapi.env['th.log.api'].sudo().create({
        'state': state,
        'th_model': 'mail.message',
        'th_description': description,
        'th_input_data': str(data),
        'th_function_call': function_name
    })


def _th_build_mail_message_vals(values, env):
    vals = {}

    if values.get("date"):
        vals["date"] = values["date"]

    if values.get("author_id"):
        author = env["res.partner"].sudo().sudo().search([('th_uuid', '=', values["author_id"])])
        # if not author.exists():
        #     raise UserError(f"Không tìm thấy author_id={values['author_id']}")
        vals["author_id"] = author.id if author.exists() else False

    if values.get("message_type"):
        vals["message_type"] = values["message_type"]
    else:
        vals["message_type"] = "comment"

    if values.get("model"):
        vals["model"] = values["model"]

    if values.get("res_id"):
        crm_lead_id = env['crm.lead'].sudo().search([('th_uuid', '=', values["res_id"])])
        vals["res_id"] = int(crm_lead_id.id) if crm_lead_id else False

    if values.get("body"):
        vals["body"] = values["body"]

    if values.get("subject"):
        vals["subject"] = values["subject"]

    if values.get("th_uuid"):
        vals["th_uuid"] = values["th_uuid"]

    return vals

@router.post("/api/mail_messages", response_model=List[ResponseEndpoint])
def th_sync_mail_messages(
    messages: List[MailMessageData],
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    start_time = time.perf_counter()
    results: List[ResponseEndpoint] = []

    if not fastapi:
        raise HTTPException(
            status_code=401,
            detail={
                "status": "error",
                "message": "Xác thực không thành công",
                "error_code": "401",
            },
        )

    if not messages:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Danh sách mail.message trống",
                "error_code": "400",
            },
        )

    for message in messages:
        values = message.model_dump(exclude_none=True, exclude_unset=True)

        try:
            vals = _th_build_mail_message_vals(values, fastapi.env)

            new_message = (
                fastapi.env["mail.message"]
                .sudo()
                .create(vals)
            )

            duration = str(round(time.perf_counter() - start_time, 4))
            _th_write_mail_message_log(
                fastapi,
                values,
                "success",
                duration,
                "th_sync_mail_messages",
                f"Tạo mới mail.message id={new_message.id} thành công",
            )

            results.append(
                ResponseEndpoint(
                    status="success",
                    message="Tạo mới mail.message thành công",
                    data={
                        "id": new_message.id,
                        "processing_time": duration,
                    },
                )
            )

        except UserError as e:
            duration = str(round(time.perf_counter() - start_time, 4))
            _th_write_mail_message_log(
                fastapi,
                values,
                "error",
                duration,
                "th_sync_mail_messages",
                str(e),
            )
            fastapi.env.cr.rollback()

            results.append(
                ResponseEndpoint(
                    status="error",
                    message=str(e),
                    error_code="400",
                )
            )

        except Exception as e:
            duration = str(round(time.perf_counter() - start_time, 4))
            _logger.error("Lỗi đồng bộ mail.message: %s", str(e))
            _th_write_mail_message_log(
                fastapi,
                values,
                "error",
                duration,
                "th_sync_mail_messages",
                f"Lỗi hệ thống: {str(e)}",
            )
            fastapi.env.cr.rollback()

            results.append(
                ResponseEndpoint(
                    status="error",
                    message=f"Lỗi hệ thống khi đồng bộ mail.message: {str(e)}",
                    error_code="500",
                )
            )

    return results