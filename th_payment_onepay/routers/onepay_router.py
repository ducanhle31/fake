import requests
import time
import json
from fastapi import Depends, HTTPException, APIRouter, Request
from ...th_fastapi.dependencies import basic_auth_user
from ..services.th_onepay_client import ThOnePayAPIClient
from ..schemas import OnePayIPN
from odoo.addons.th_payment_integration.utils import get_transaction_processing_url
import re
import logging

router = APIRouter(tags=["Payment"])
_logger = logging.getLogger(__name__)


@router.put("/onepay/ipn")
async def onepay_ipn(
        request: Request,
        data: OnePayIPN,
        fastapi=Depends(basic_auth_user)
):
    start_time = time.time()
    response_data = None
    state = "success"

    try:
        path = request.url

        # Nhận raw body từ requests
        data_body = await request.body()  # Dùng await để đọc body
        headers = {k: v for k, v in request.headers.items()}
        _logger.info(
            "OnePay proxy headers: url=%s host=%s x-forwarded-host=%s x-forwarded-proto=%s x-forwarded-port=%s x-forwarded-path=%s",
            request.url,
            headers.get("host"),
            headers.get("x-forwarded-host"),
            headers.get("x-forwarded-proto"),
            headers.get("x-forwarded-port"),
            headers.get("x-forwarded-path"),
        )
        payload = json.loads(data_body)

        # Convert thành chuỗi JSON
        payload_str = json.dumps(payload, separators=(',', ':'))

        # Tạo đối tượng client để verify signature
        client = ThOnePayAPIClient(fastapi.env)

        # Tạo một chuỗi để xác thực theo chuẩn OWS (OnePay Web Services)
        valid = client._verify_request(
            method="PUT",
            endpoint=path,
            payload=payload_str,
            headers=headers
        )

        if not valid:
            state = "error"
            raise HTTPException(status_code=401, detail="Sai chữ ký xác thực từ OnePay.")

        # Tạo result payload để gửi tới Odoo
        result_payload = {
            "payment_gateway": "Onepay",
            "th_order_ecm_id": "",
            "ecm_type": "invoice",
            "stage": (payload.get("state", "") or "").lower(),
            "amount": payload.get("amount", ""),
            "bank_txn_ref": payload.get("bank_txn_ref", ""),
            "payment_date": payload.get("create_time", ""),
            "reference_id": (payload.get("user", {}).get("reference", "") if payload.get("user") else ""),
            "message": payload.get("remark", ""),
            "raw_data": payload,
        }

        # URL để xử lý giao dịch.
        api_url = get_transaction_processing_url(fastapi.env)

        # Gửi dữ liệu đến Odoo
        resp = requests.post(api_url, json=result_payload, timeout=60)
        resp.raise_for_status()
        response_data = {
            "status": "ok",
            "forward_status": resp.status_code
        }
        # Trả về kết quả
        return response_data

    except Exception as e:
        state = "error"
        response_data = {"error": str(e)}
        _logger.exception("Lỗi xử lý OnePay IPN")
        raise

    finally:
        duration = round(time.time() - start_time, 2)

        fastapi.env['th.log.api'].sudo().create({
            'th_model': 'th.payment.gateway',
            'state': state,
            'th_function_call': 'onepay_ipn',
            'th_input_data': json.dumps(
                payload,
                ensure_ascii=False
            ) if 'payload' in locals() else False,
            'th_time_response': duration,
            'th_description': json.dumps(
                response_data,
                ensure_ascii=False
            ) if response_data else False,
        })
