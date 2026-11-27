from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Form
from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.fastapi.models import FastapiEndpoint as ThFastAPI
from fastapi.responses import JSONResponse
import time, secrets
import json
from datetime import datetime, timedelta, timezone
from ..utils.logging import log_api_result
from ..utils.sanitize import sanitize_for_log

router = APIRouter(tags=["vcb_payment_oauth02"])


@router.post("/api/VCBPayment/GetToken")
async def vcb_payment_get_token(
        fastapi: Annotated[ThFastAPI, Depends(authenticated_fastapi_endpoint)],
        client_id: Annotated[str, Form(...)],
        client_secret: Annotated[str, Form(...)],
        grant_type: Annotated[str, Form(...)],
):

    input_data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": grant_type,
    }
    start = time.perf_counter()

    dbname = fastapi.env.cr.dbname
    function_name = "vcb_payment_get_token"

    def _log(fastapi_rec, payload, ok: bool, message: str):
        log_api_result(
            dbname,
            fastapi_rec.id if fastapi_rec else False,
            fastapi_rec.name if fastapi_rec else False,
            sanitize_for_log(payload or {}),
            ok,
            message,
            function_name,
            time.perf_counter() - start,
        )
    
    try:
        # Tìm kiếm cấu hình Oauth 2.0
        access_oauth = fastapi.env["th.access.auth"].search(
            [
                ("th_fastapi_ids", "=", fastapi.id),
            ],
            limit=1,
        )
        # Nếu không tìm thấy
        if not access_oauth:
            message = "Internal server error: missing OAuth 2.0 configuration for this endpoint."
            _log(fastapi_rec=fastapi, payload=input_data, ok=False, message=message)
            raise HTTPException(status_code=500, detail={
                "error": "server_error",
                "error_description": message,
            },)
        # Kiểm tra dữ liệu người dùng truyền
        if access_oauth.th_client_id != client_id or access_oauth.th_client_secret != client_secret or access_oauth.th_grant_type != grant_type:
            message = "Client credentials are invalid."
            _log(fastapi_rec=fastapi, payload=input_data, ok=False, message=message)
            raise HTTPException(
                401,
                detail={
                    "error": "invalid_client",
                    "error_description": message,
                },
            )
        # Chống invalid token khi có nhiều server gọi vào cache token:
        # - Không sinh token mới nếu token hiện tại vẫn còn hạn.
        # - Các server gọi GetToken trong cùng vòng đời token sẽ nhận lại cùng 1 token.
        # - Dùng row lock để tránh 2 request GetToken đồng thời cùng rotate token.
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        configured_expires_in = access_oauth.th_expires_in or 3600

        fastapi.env.cr.execute(
            'SELECT id FROM "%s" WHERE id = %%s FOR UPDATE' % access_oauth._table,
            [access_oauth.id],
        )
        access_oauth.invalidate_recordset(["th_token", "th_token_type", "th_expires_in", "th_expires_at"])

        if access_oauth.th_token and access_oauth.th_expires_at and access_oauth.th_expires_at > now:
            access_token = access_oauth.th_token
            token_type = access_oauth.th_token_type or "Bearer"
            expires_in = max(1, int((access_oauth.th_expires_at - now).total_seconds()))
            message = "Trả lại access token còn hiệu lực, không rotate token mới"
        else:
            access_token = secrets.token_urlsafe(1000)
            token_type = "Bearer"
            expires_in = configured_expires_in
            access_oauth.write(
                {
                    "th_token": access_token,
                    "th_token_type": token_type,
                    "th_expires_in": configured_expires_in,
                    "th_expires_at": now + timedelta(seconds=configured_expires_in),
                }
            )
            message = "Sinh access token mới thành công"

        # Nội dung trả về cho đối tác
        content = {
            "access_token": access_token,
            "scope": "default",
            "token_type": token_type,
            "expires_in": expires_in,
        }
        _log(fastapi_rec=fastapi, payload={"request": input_data, "response": content}, ok=True, message=message)
        # Phản hồi Endpoint
        return JSONResponse(
            status_code=200,
            content=content
        )

    except HTTPException:
        # Cho phép các lỗi 4xx đã raise được truyền đi
        raise
    except Exception as e:
        message = f"Internal server error: {str(e)}"
        log_api_result(fastapi.env.cr.dbname, fastapi.id, fastapi.name, input_data, False, message, "vcb_payment_get_token", time.perf_counter()-start)
        raise HTTPException(
            500,
            detail={
                "error": "server_error",
                "error_description": message,
            },
        )
