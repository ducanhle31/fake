import json
import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import re
import base64
from io import BytesIO
import qrcode
from unidecode import unidecode

import requests
from requests import Session
from requests.adapters import HTTPAdapter
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError
from urllib3.util.retry import Retry

from odoo import _
from odoo.exceptions import UserError

from ..utils.logging import log_api_result
from .signature import sha256_sign, sha256_verify

from odoo import api, SUPERUSER_ID, registry

from ..utils.sanitize import sanitize_for_log

_logger = logging.getLogger(__name__)


class ThVietcombankAPIClient:
    """
    Dịch vụ tương tác với API Vietcombank: Request lấy Token, tạo QR Code
    """

    @staticmethod
    def sanitize_name(name):
        return re.sub(r'[^A-Za-z0-9 ]+', '', unidecode(name or '')).strip() or "Unknown"

    CONNECT_TIMEOUT = 3
    READ_TIMEOUT = 15

    def __init__(self, env):
        self.env = env

        # Load config gateway từ Odoo
        gateway = (
            env["th.payment.gateway"]
            .sudo()
            .search([("th_payment_gateway", "=", "vcb")], limit=1)
        )
        if not gateway:
            raise UserError(
                _(
                    "Không tìm thấy cấu hình cổng Vietcombank trong hệ thống.\n"
                    "Vui lòng cấu hình đầy đủ thông tin cổng kết nối!"
                )
            )

        self.gateway = gateway
        self.base_api_url = (gateway.th_payment_gateway_url or "").rstrip("/")
        self.th_client_id = gateway.th_secret_id or ""
        self.th_client_secret = gateway.th_secret_key or ""
        self.th_grant_type = gateway.th_grant_type or ""

        # Key xác minh chữ ký từ VCB và ký request từ AUM
        self.th_public_key_vcb = gateway.th_public_key_vcb or ""
        self.th_private_key = (gateway.th_private_key or "").strip()
        self.th_secret_key_vcb = gateway.th_secret_key_vcb or ""

        # Metadata dùng cho QR API
        self.th_app_id = gateway.th_app_id or ""
        self.th_service_code = gateway.th_service_code or ""
        self.th_master_code = gateway.th_master_code or ""
        
        # Session dùng chung để reuse connection + retry
        self._session: Optional[Session] = None

    # =========================
    # SESSION + LOG HELPERS
    # =========================
    def _get_session(self) -> Session:
        """
        Tạo requests.Session có gắn Retry adapter.
        Lưu ý: Retry ở đây chỉ áp dụng khi HTTP status nằm trong status_forcelist.
        """
        if self._session:
            return self._session

        s = Session()

        # Retry nhẹ để chống chập chờn hạ tầng (502/503/504)
        retry = Retry(
            total=2,                # tổng retry
            connect=2,              # retry khi lỗi connect
            read=2,                 # retry khi lỗi read
            backoff_factor=0.5,
            status_forcelist=(500, 502, 503, 504),
            allowed_methods=frozenset(["POST"]),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=20)
        s.mount("https://", adapter)
        s.mount("http://", adapter)

        self._session = s
        return s

    # Hàm parse datetime VCB
    @staticmethod
    def parse_vcb_datetime(value: str) -> datetime:
        raw = (value or "").strip()
        if not raw:
            raise ValueError("Empty datetime")

        # Z/z cuối chuỗi nghĩa là UTC
        normalized = re.sub(r"[Zz]$", "+00:00", raw)

        # Hỗ trợ timezone dạng +0700 nếu VCB trả không có dấu :
        normalized = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", normalized)

        # Chuẩn hóa fraction second về đúng 6 chữ số microsecond
        # .25412     -> .254120
        # .254123999 -> .254123
        normalized = re.sub(
            r"\.(\d+)(?=(?:[+-]\d{2}:\d{2})$|$)",
            lambda m: "." + (m.group(1) + "000000")[:6],
            normalized,
        )

        return datetime.fromisoformat(normalized).replace(tzinfo=None)

    # Hàm chuyển chuỗi QR Code sang Base64 image
    @staticmethod
    def qr_string_to_base64_image(qr_data: str) -> str:
        img = qrcode.make(qr_data)
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    # Hàm log dùng chung
    def _log_api(
        self,
        *,
        function_call: str,
        input_data: Any,
        success: bool,
        message: str,
        response_time: float = 0.0,
    ):
        """
        Wrapper ghi log an toàn.
        Không để log fail làm hỏng luồng chính.
        """
        try:
            log_api_result(
                db_name=self.env.cr.dbname,
                fastapi_id=None,
                fastapi_name=self.gateway._name,
                input_data=sanitize_for_log(input_data),
                success=success,
                message=message,
                function_call=function_call,
                response_time=response_time,
            )
        except Exception as e:
            _logger.error(f"Log API failed: {e}")

    # Parse JSON an toàn
    def _safe_json(self, resp: requests.Response) -> dict:
        try:
            return resp.json()
        except ValueError:
            ref = f"VCB_QR_{uuid.uuid4().hex[:10].upper()}"
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

    def _raise_user_friendly(self, *, user_msg: str, ref: str):
        # popup chỉ show ngắn + ref
        raise UserError(_(f"{user_msg}\nMã check lỗi: {ref}"))

    def _request(
        self,
        *,
        function_call: str,
        method: str,
        url: str,
        headers: dict,
        data: Any = None,
        json_body: Any = None,
        form_body: Any = None,
    ) -> requests.Response:
        """
        Helper HTTP call dùng chung:
        - timeout(connect/read)
        - retry adapter (status_forcelist)
        - optional refresh token 1 lần nếu 401/403
        - log success/fail chuẩn
        """
        ref = f"VCB_QR_{uuid.uuid4().hex[:10].upper()}"
        s = self._get_session()
        t0 = time.perf_counter()

        try:
            # Call API
            resp = s.request(
                method=method,
                url=url,
                headers=headers,
                data=form_body if form_body is not None else data,
                json=json_body,
                timeout=(self.CONNECT_TIMEOUT, self.READ_TIMEOUT),
            )

            # 4xx/5xx => raise HTTPError
            resp.raise_for_status()
            return resp

        except Timeout as e:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": (json_body or form_body or data)},
                success=False,
                message=f"Mã check lỗi: {ref} | Timeout: {e}",
                response_time=time.perf_counter() - t0,
            )
            self._raise_user_friendly(
                user_msg="Kết nối tới Vietcombank bị quá thời gian chờ khi tạo QR. Vui lòng thử lại sau hoặc liên hệ Admin.",
                ref=ref
            )

        except ConnectionError as e:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": (json_body or form_body or data)},
                success=False,
                message=f"Mã check lỗi: {ref} | ConnectionError: {e}",
                response_time=time.perf_counter() - t0,
            )
            self._raise_user_friendly(
                user_msg="Không thể kết nối tới Vietcombank để tạo QR. Vui lòng thử lại sau hoặc liên hệ Admin.",
                ref=ref
            )

        except HTTPError as e:
            r = e.response
            status = getattr(r, "status_code", None)
            text = (getattr(r, "text", "") or "")
            j = None
            try:
                j = r.json() if r is not None else None
            except Exception:
                j = None

            if isinstance(j, dict):
                msg = j.get("error_description") or j.get("error") or json.dumps(j, ensure_ascii=False)
            elif j is not None:
                msg = json.dumps(j, ensure_ascii=False)  # list/str/number...
            else:
                msg = f"HTTP {status}: {text[:200]}"

            self._log_api(
                function_call=function_call,
                input_data={
                    "url": url,
                    "headers": headers,
                    "body": (json_body or form_body or data),
                    "status": status,
                    "resp": (j if j is not None else text[:800]),
                },
                success=False,
                message=f"Mã check lỗi: {ref} | {msg}",
                response_time=time.perf_counter() - t0,
            )

            self._raise_user_friendly(
                user_msg="Đã xảy ra lỗi khi gọi Vietcombank. Vui lòng liên hệ Admin.",
                ref=ref
            )


        except RequestException as e:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": (json_body or form_body or data)},
                success=False,
                message=f"Mã check lỗi: {ref} | RequestException: {e}",
                response_time=time.perf_counter() - t0,
            )
            self._raise_user_friendly(
                user_msg="Không thể gửi yêu cầu tới Vietcombank để tạo QR. Vui lòng thử lại sau hoặc liên hệ Admin.",
                ref=ref
            )

        except Exception as e:
            # Lỗi ngoài dự kiến (bug code / parse / type...)
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": (json_body or form_body or data)},
                success=False,
                message=f"Mã check lỗi: {ref} | UnexpectedError: {type(e).__name__}: {e}",
                response_time=time.perf_counter() - t0,
            )
            self._raise_user_friendly(
                user_msg="Đã xảy ra lỗi khi tạo QR. Vui lòng liên hệ Admin.",
                ref=ref
            )

    def _ensure_token(self):
        """
        Đảm bảo token có và chưa hết hạn; nếu thiếu/hết hạn thì gọi get_token
        """
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        exp = self.gateway.th_expires_at
        if not self.gateway.th_access_token or not exp or exp < now + timedelta(seconds=30):
            return self._request_get_vcb_token()
        # Lấy Token cũ vẫn còn hạn
        return self.gateway.th_access_token



    # =================================
    # Request lấy Token kết nối
    # =================================
    def _request_get_vcb_token(self) -> str:
        ref = f"VCB_QR_{uuid.uuid4().hex[:10].upper()}"
        start = time.perf_counter()
        """
        Lấy token từ VCB và lưu vào gateway
        """
        function_call = "_request_get_vcb_token"
        url = f"{self.base_api_url}/oauth2/token"

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        form = {
            "client_id": self.th_client_id,
            "client_secret": self.th_client_secret,
            "grant_type": self.th_grant_type,
        }

        resp = self._request(
            function_call=function_call,
            method="POST",
            url=url,
            headers=headers,
            form_body=form,
        )

        # Thử Parse dữ liệu Json VCB gửi về
        try:
            res_json = resp.json()
        except ValueError:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": form, "resp": resp.text},
                success=False,
                message=f"Mã check lỗi: {ref} | Data body VCB gửi không phải là Json chuẩn",
                response_time=time.perf_counter()-start
            )
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        # Validate response token
        expires_in = int(res_json.get("expires_in") or 0)
        access_token = res_json.get("access_token")
        token_type = res_json.get("token_type")
        if not access_token or not token_type or token_type != "Bearer" or expires_in <= 0:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": form, "resp": res_json},
                success=False,
                message=f"Mã check lỗi: {ref} | Phản hồi Token/ thời gian hết hạn không hợp lệ",
                response_time=time.perf_counter()-start
            )
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        # Lưu token và thời gian hết hạn vào DB
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=expires_in)
        try:
            # Mở cursor mới + env mới + commit riêng
            with registry(self.env.cr.dbname).cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                env["th.payment.gateway"].sudo().browse(self.gateway.id).write(
                    {
                        "th_access_token": access_token,
                        "th_token_type": token_type,
                        "th_expires_in": expires_in,
                        "th_expires_at": expires_at,
                    }
                )
                cr.commit()
        except Exception as e:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": form, "resp": res_json},
                success=False,
                message=f"Mã check lỗi: {ref} | Lỗi khi cập nhật acess token và thời hạn của nó vào cổng thanh toán VCB: {e}",
                response_time=time.perf_counter()-start
            )
            raise
        
        # Log thành công và trả về token
        self._log_api(
            function_call=function_call,
            input_data={"url": url, "headers": headers, "body": form, "resp": res_json},
            success=True,
            message="Lấy Access Token thành công",
            response_time=time.perf_counter()-start
        )
        return access_token

    # =========================
    # Signature utils
    # =========================
    @staticmethod
    def build_data_signature_request(app_id: str, message_id: str, message_time: datetime, secret_key: str) -> str:
        """Chuẩn chuỗi ký AUM -> VCB: appId + messageId + yyyyMMddHHmmss | secret"""
        time_str = message_time.strftime("%Y%m%d%H%M%S")
        return f"{app_id}{message_id}{time_str}|{secret_key}"

    @staticmethod
    def build_data_signature_response(
        app_id: str, message_id: str, ref_messageId: str, message_time: datetime, secret_key: str
    ) -> str:
        """Chuẩn chuỗi verify VCB -> AUM: appId + messageId + refMessageId + yyyyMMddHHmmss | secret"""
        time_str = message_time.strftime("%Y%m%d%H%M%S")
        return f"{app_id}{message_id}{ref_messageId}{time_str}|{secret_key}"

    # =========================
    # Request tạo QR Code
    # =========================
    def _request_get_vcb_qrcode(self, invoice) -> str:
        ref = f"VCB_QR_{uuid.uuid4().hex[:10].upper()}"
        start = time.perf_counter()
        
        invoice.ensure_one()

        # Không cho tạo mã QR nếu hóa đơn đã thanh toán đủ
        remaining_amount = invoice.currency_id.round(invoice.amount_residual)

        if (
            invoice.payment_state == 'paid'
            or getattr(invoice, 'th_payment_status', False) in ('paid', 'over_payment')
            or invoice.currency_id.is_zero(remaining_amount)
        ):
            raise UserError(_(
                "Hóa đơn đã thanh toán đủ, không thể tạo mã QR thanh toán."
            ))
            
        """
        Gọi API tạo QR, verify signature response, lưu QR vào invoice
        """
        function_call = "_request_get_vcb_qrcode"
        url = f"{self.base_api_url}/obbeapi/v1/payments/qrcode-init"

        # Đảm bảo token hợp lệ trước khi call
        token = self._ensure_token()

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        # messageTime (string) phục vụ VCB; signature dùng datetime object
        now_utc = datetime.now(timezone.utc)
        message_time_sign = now_utc.replace(tzinfo=None)
        message_time_str = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        app_id = self.th_app_id
        message_id = uuid.uuid4().hex

        partner = invoice.partner_id
        partner_name = self.sanitize_name(partner.name or "")

        context = {
            "appId": app_id,
            "messageId": message_id,
            "messageTime": message_time_str,
            "routing": {"serviceCode": self.th_service_code},
        }
        
        remaining_amount = invoice.currency_id.round(invoice.amount_residual)
        amount_str = str(remaining_amount)

        mid = self.env['th.vcb.va.config'].sudo().create_va_number_for_invoice(invoice)

        payload = {
            # "merchName": "",
            # "merchType": "8062",
            "MID": mid,
            # "TID": "VietQR",
            "qrType": "06",
            "country": "VN",
            # "productId": "",
            # "transId": "",
            # "billNumber": "",
            "amount": {
                "amount": amount_str,
                "currency": "704"
            },
            "masterCode": self.th_master_code,
            "purpose": f"{invoice.th_reference_invoice} {partner_name} {partner.th_birthday and partner.th_birthday.strftime('%d%m%Y') or ''}".strip(),
        }
        
        # Ký request bằng private_key AUM
        data_signature = self.build_data_signature_request(
            app_id, message_id, message_time_sign, self.th_secret_key_vcb
        )

        try:
            signature = sha256_sign(data_signature)
        except Exception as e:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "data_signature": data_signature},
                success=False,
                message=f"Mã check lỗi: {ref} | Không thể ký SHA256 request: {e}",
                response_time=time.perf_counter() - start,
            )
            self._raise_user_friendly(
                user_msg="Không thể ký dữ liệu gửi Vietcombank. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        body = {"context": context, "payload": payload, "signature": signature}
        
        resp = self._request(
            function_call=function_call,
            method="POST",
            url=url,
            headers=headers,
            json_body=body,
        )
        
        # Thử Parse dữ liệu Json VCB gửi về
        try:
            res_json = resp.json()
        except ValueError:
            self._log_api(
                function_call=function_call,
                input_data={"url": url, "headers": headers, "body": body, "resp": resp.text},
                success=False,
                message=f"Mã check lỗi: {ref} | Data body VCB gửi không phải là Json chuẩn",
                response_time=time.perf_counter() - start
            )
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        # ---- Verify signature response ----
        context_rs = res_json.get("context") or {}
        signature_rs = res_json.get("signature") or ""
        raw_message_time = (context_rs.get("messageTime") or "").strip()

        try:
            rs_time = self.parse_vcb_datetime(raw_message_time)
        except Exception as e:
            self._log_api(
                function_call=function_call,
                input_data={
                    "req": body,
                    "resp": res_json,
                    "raw_message_time": raw_message_time,
                    "parse_error": str(e),
                    "parse_error_type": type(e).__name__,
                },
                success=False,
                message=f"Mã check lỗi: {ref} | Parse messageTime lỗi: {raw_message_time} | {type(e).__name__}: {e}",
                response_time=time.perf_counter() - start,
            )
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        data_signature_rs = self.build_data_signature_response(
            context_rs.get("appId", ""),
            context_rs.get("messageId", ""),
            context_rs.get("refMessageId", ""),
            rs_time,
            self.th_secret_key_vcb,
        )

        # Kiểm tra chữ ký VCB phản hồi
        try:
            if not sha256_verify(data_signature_rs, signature_rs):
                self._log_api(
                    function_call=function_call,
                    input_data={"req": body},
                    success=False,
                    message=f"Mã check lỗi: {ref} | Chữ ký phản hồi từ VCB không đúng.",
                    response_time=time.perf_counter() - start,
                )
                self._raise_user_friendly(
                    user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                    ref=ref
                )
        except Exception as e:
            self._log_api(
                function_call=function_call,
                input_data={"req": body},
                success=False,
                message=f"Mã check lỗi: {ref} | Chữ ký phản hồi từ VCB không hợp lệ: {e}",
                response_time=time.perf_counter() - start,
            )
            self._raise_user_friendly(
                user_msg="Vietcombank phản hồi không hợp lệ. Vui lòng thử lại hoặc liên hệ Admin.",
                ref=ref
            )

        # ---- Business status ----
        response_status = (context_rs.get("responseStatus") or {})
        status_str = response_status.get("status")
        error_code = str(response_status.get("errorCode"))
    
        if status_str == "SUCCESS" and error_code == "0":
            qr_code = (res_json.get("payload") or {}).get("data")
            if not qr_code:
                self._log_api(
                    function_call=function_call,
                    input_data={"req": body, "resp": {"status": status_str, "errorCode": error_code}},
                    success=False,
                    message=f"Mã check lỗi: {ref} | VCB trả về QR trống.",
                    response_time=time.perf_counter()-start
                )
                self._raise_user_friendly(
                    user_msg="Không tạo được mã QR. Vui lòng thử lại hoặc liên hệ Admin.",
                    ref=ref
                )

            # log: không log full QR nếu dài
            self._log_api(
                function_call=function_call,
                input_data={"req": body, "resp": {"status": status_str, "errorCode": error_code}},
                success=True,
                message=f"Mã check lỗi: {ref} | Lấy mã QR thành công. QR(len)={len(qr_code)}",
                response_time=time.perf_counter()-start
            )

            qr_img_b64 = self.qr_string_to_base64_image(qr_code)
            # sudo(): hóa đơn đã posted, user thường không có ACL write; ghi ảnh QR và chuỗi QR thô.
            invoice.sudo().write({
                "th_qr_code_raw": qr_code,
                "th_qr_code_invoice": qr_img_b64
            })

            return qr_code

        err_msg = response_status.get("errorMessage") or "Lỗi không xác định"
        self._log_api(
            function_call=function_call,
            input_data={"req": body, "resp": res_json},
            success=False,
            message=f"Mã check lỗi: {ref} | Lấy QR thất bại. Code={error_code}, Msg={err_msg}",
            response_time=time.perf_counter()-start
        )
        self._raise_user_friendly(
            user_msg="Không tạo được mã QR. Vui lòng thử lại hoặc liên hệ Admin.",
            ref=ref
        )
