# -*- coding: utf-8 -*-
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Path

from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.th_fastapi.routers.th_mail_message_mixin import ThSyncMailMessageMixin
from ..schemas import MailMessageData, ResponseEndpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time

router = APIRouter(tags=["Mail Message"])
_th_sync_mixin = ThSyncMailMessageMixin()


def _th_build_mail_message_vals(values: dict, env) -> dict:
    """
    Chuẩn bị dữ liệu trước khi tạo/cập nhật mail.message.
    Map relation_th_uuid -> res_id
    Map author_th_uuid -> author_id
    Map subtype_xmlid -> subtype_id
    Chỉ cho phép lognote nội bộ.
    """
    model_name = values.get("model")
    relation_th_uuid = values.get("relation_th_uuid")
    author_th_uuid = values.get("author_th_uuid")
    author_email = values.get("author_email")
    subtype_xmlid = values.get("subtype_xmlid") or "mail.mt_note"
    message_type = values.get("message_type") or "comment"

    if not model_name:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Thiếu model", "error_code": "400"},
        )

    if not relation_th_uuid:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Thiếu relation_th_uuid", "error_code": "400"},
        )

    target_record = env[model_name].search([("th_uuid", "=", relation_th_uuid)], limit=1)
    if not target_record:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": f"Không tìm thấy bản ghi cha model={model_name}, th_uuid={relation_th_uuid}",
                "error_code": "400",
            },
        )

    subtype = env.ref(subtype_xmlid, raise_if_not_found=False)
    if not subtype:
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": f"Không tìm thấy subtype_xmlid={subtype_xmlid}",
                "error_code": "400",
            },
        )

    if subtype_xmlid != "mail.mt_note":
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Chỉ cho phép đồng bộ lognote nội bộ (mail.mt_note)",
                "error_code": "400",
            },
        )

    if message_type != "comment":
        raise HTTPException(
            status_code=400,
            detail={
                "status": "error",
                "message": "Chỉ cho phép đồng bộ message_type='comment'",
                "error_code": "400",
            },
        )

    author_partner = False
    if author_th_uuid:
        author_partner = env["res.partner"].search(['|', ("th_uuid", "=", author_th_uuid), ("email", "=", author_email)], limit=1)
        if not author_partner:
            values["th_warning_message"] = f"Không tìm thấy author với th_uuid={author_th_uuid}"

    values["res_id"] = target_record.id
    values["author_id"] = author_partner.id if author_partner else False
    values["subtype_id"] = subtype.id
    values["message_type"] = "comment"

    values.pop("relation_th_uuid", None)
    values.pop("author_th_uuid", None)
    values.pop("subtype_xmlid", None)
    values.pop("author_email", None)

    return values


@router.post("/api/mail_messages_all", response_model=List[ResponseEndpoint])
def th_sync_mail_messages(
    messages: List[MailMessageData],
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """POST: Đồng bộ (tạo mới hoặc cập nhật) danh sách lognote mail.message theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)

    if not messages:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Danh sách mail.message trống", "error_code": "400"},
        )

    results = []
    start_time = time.perf_counter()

    for message in messages:
        values = message.model_dump(exclude_none=True, exclude_unset=True)
        result = _th_sync_mixin._th_create_or_update_mail_message(
            fastapi=fastapi,
            values=values,
            start_time=start_time,
            endpoint_path="/api/mail_messages_all",
        )
        results.append(result)

    return results


@router.put("/api/mail_messages/{th_uuid}", response_model=ResponseEndpoint)
def th_update_mail_message(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của mail.message cần cập nhật"),
    message_data: MailMessageData = None,
):
    """PUT: Cập nhật lognote mail.message theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)

    if not message_data:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Dữ liệu mail.message trống", "error_code": "400"},
        )

    values = message_data.model_dump(exclude_none=True, exclude_unset=True)
    values["th_uuid"] = th_uuid

    return _th_sync_mixin._th_create_or_update_mail_message(
        fastapi=fastapi,
        values=values,
        start_time=time.perf_counter(),
        endpoint_path="/api/mail_messages/{th_uuid}",
    )


@router.delete("/api/mail_messages/{th_uuid}", response_model=ResponseEndpoint)
def th_delete_mail_message(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của mail.message cần xóa"),
):
    """DELETE: Xóa lognote mail.message theo th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)

    try:
        rec = fastapi.env["mail.message"].sudo().search([("th_uuid", "=", th_uuid)], limit=1)
        if not rec:
            raise HTTPException(
                status_code=404,
                detail={
                    "status": "error",
                    "message": f"Không tìm thấy lognote mail.message với th_uuid: {th_uuid}",
                    "error_code": "404",
                },
            )

        rec.with_context(th_sync=True).unlink()

        return ResponseEndpoint(
            status="success",
            message="Xóa lognote thành công",
            data={"th_uuid": th_uuid},
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"status": "error", "message": f"Lỗi hệ thống: {str(e)}", "error_code": "500"},
        )