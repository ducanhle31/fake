from typing import Annotated, List
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from fastapi.responses import JSONResponse
from ..schemas import Auth02
import time, secrets
TOKENS = {}
router = APIRouter(tags=["auth-02"])
from datetime import datetime, timedelta


def write_log(self, data: object, state: str, duration: str, function_name: str = None, description: str = None):
    self.env['th.log.api'].create({
        'state': state,
        'th_model': str(self._name),
        'th_description': description,
        'th_input_data': str(data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
        'th_fastapi_endpoint_id': self.id,
        'th_time_response': duration,
    })


@router.post("/token")
async def token(env: Annotated[Environment, Depends(odoo_env)],
                background_tasks: BackgroundTasks,
                th_auth: Auth02):
    start = time.time()
    data = dict(th_auth)
    # đánh dấu và check thông tin của server gửi tới
    if not data.get("client_id"):
        return {
            "status_code": 401,
            "error_description": "A valid OAuth client id could not be found for client_id: " + data.get('client_id'),
            "error": "invalid_client"
        }
    elif not data.get("client_secret"):
        return {
            "status_code": 401,
            "error_description": "A valid OAuth client secret could not be found for client_secret: " + data.get('client_secret'),
            "error": "invalid_client"
        }
    check_auth = env['th.access.auth'].search([('th_client_id', '=', data.get("client_id")),
                                               ('th_client_secret', '=', data.get("client_secret")),
                                               ('th_grant_type', '=', data.get("grant_type"))], limit=1)
    try:
        if check_auth:
            # render mã token với 1000 ký tự
            access_token = secrets.token_urlsafe(1000)
            # thời gian tồn tại của token
            th_expires_in = check_auth.th_expires_in if check_auth.th_expires_in else 1700
            # lưu token và đánh dấu thời gian hết hạn của token
            check_auth.write({
                'th_token': access_token,
                'th_expires_at': datetime.now() + timedelta(seconds=th_expires_in)
            })
            # lưu log
            # background_tasks.add_task(write_log, fastapi, data, 'success', str(round(time.time() - start, 4)), '/token', '')
            # trả thông tin cho client
            return JSONResponse({
                "access_token": access_token,
                "scope": "default",
                "token_type": "Bearer",
                "expires_in": th_expires_in
            })
        else:
            #lưu log
            # background_tasks.add_task(write_log, fastapi, data, 'error',
            #                           str(round(time.time() - start, 4)), 'token', 'Không có quyền truy cập!')
            # trả thông tin khi bị lỗi
            return {
                "status_code": 401,
                "error_description": "Không tìm thấy thông tin",
                "error": "invalid_client"
            }

    except Exception as e:
        # write_log(fastapi, data, 'error', str(round(time.time() - start, 4)), '/token', str(e))
        env.cr.commit()
        # trả thông tin khi server có vấn đề
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Có lỗi xảy ra vui lòng thử lại sau!"
        )
