# -*- coding: utf-8 -*-
import json
import uuid
import logging
from datetime import datetime
from fastapi.exceptions import RequestValidationError
from odoo.addons.fastapi.fastapi_dispatcher import FastApiDispatcher
from .services.signature import rsa_sign
from .utils.logging import log_api_result
from .utils.sanitize import sanitize_for_log

_logger = logging.getLogger(__name__)
_orig_handle_error = FastApiDispatcher.handle_error


def _vcb_handle_error(self, exc):
    path = getattr(self.request.httprequest, "path", "")
    if isinstance(exc, RequestValidationError) and ("/VCBPayment/Inquiry" in path or "/VCBPayment/Payment" in path):
        _logger.info("VCB RequestValidationError intercepted for path: %s", path)
        errors = exc.errors()
        has_missing = any(e.get("type", "").startswith("missing") for e in errors)
        first_err = errors[0] if errors else {}
        loc = " -> ".join(str(x) for x in first_err.get("loc", [])[1:]) if len(first_err.get("loc", [])) > 1 else str(first_err.get("loc", []))
        err_msg_detail = first_err.get("msg", "Dữ liệu không hợp lệ")

        if has_missing:
            error_code = 10
            partner_msg = f"MISSING_FIELD (Sai cấu trúc Message truyền/nhận. Thiếu trường: {loc})"
        else:
            error_code = 20
            partner_msg = f"FIELD_FORMAT_ERROR (Định dạng trường thông tin không hợp lệ: {loc} - {err_msg_detail})"

        body = {}
        try:
            raw_data = self.request.httprequest.data
            if raw_data:
                body = json.loads(raw_data.decode("utf-8"))
        except Exception:
            body = {}

        context_rq = body.get("context", {}) if isinstance(body, dict) else {}
        payload_rq = body.get("payload", {}) if isinstance(body, dict) else {}

        channelId = context_rq.get("channelId") or "VCB"
        channelRefNumber = context_rq.get("channelRefNumber") or "UNKNOWN"
        requestDateTime = context_rq.get("requestDateTime") or datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        responseMsgId = uuid.uuid4().hex

        signature_rs = ""
        try:
            env = self.request.env
            pgw_vcb = env["th.payment.gateway"].sudo().search([("th_payment_gateway", "=", "vcb")], limit=1)
            if pgw_vcb:
                secret_key = pgw_vcb.th_secret_key_vcb or ""
                data_to_sign = f"{channelId}|{channelRefNumber}|{responseMsgId}|{secret_key}"
                signature_rs = rsa_sign(pgw_vcb.th_private_key or "", data_to_sign)
        except Exception as e:
            _logger.exception("Error signing validation error response: %s", e)

        if "/VCBPayment/Payment" in path:
            bills = payload_rq.get("bills") if isinstance(payload_rq, dict) else []
            bill_id = bills[0].get("billId", "UNKNOWN") if isinstance(bills, list) and bills and isinstance(bills[0], dict) else "UNKNOWN"
            amount = str(bills[0].get("amount", "0")) if isinstance(bills, list) and bills and isinstance(bills[0], dict) else "0"
            res_content = {
                "context": {
                    "channelId": channelId,
                    "channelRefNumber": channelRefNumber,
                    "requestDateTime": requestDateTime,
                    "responseMsgId": responseMsgId,
                    "status": "FAILURE",
                    "errorCode": error_code,
                    "errorMessage": partner_msg,
                },
                "payload": {
                    "bills": [
                        {
                            "billId": bill_id,
                            "amount": amount,
                            "billErrCode": "1",
                            "billErrDesc": partner_msg,
                        }
                    ]
                },
                "signature": signature_rs,
            }
        else:  # Inquiry
            customer_code = payload_rq.get("customerCode") if isinstance(payload_rq, dict) else None
            res_content = {
                "context": {
                    "channelId": channelId,
                    "channelRefNumber": channelRefNumber,
                    "requestDateTime": requestDateTime,
                    "responseMsgId": responseMsgId,
                    "status": "FAILURE",
                    "errorCode": error_code,
                    "errorMessage": partner_msg,
                },
                "payload": {
                    "customerCode": customer_code
                },
                "signature": signature_rs,
            }

        try:
            dbname = self.request.cr.dbname
            log_api_result(
                db_name=dbname,
                fastapi_id=False,
                fastapi_name="Payment VCB",
                input_data={
                    "request": sanitize_for_log(body or {"raw_validation_error": str(exc)}),
                    "response": sanitize_for_log(res_content),
                },
                success=False,
                message=partner_msg,
                function_call="vcb_request_validation_exception_handler",
            )
        except Exception as e:
            _logger.exception("Error logging validation exception: %s", e)

        return self.request.make_json_response(res_content, status=200)

    return _orig_handle_error(self, exc)


FastApiDispatcher.handle_error = _vcb_handle_error
