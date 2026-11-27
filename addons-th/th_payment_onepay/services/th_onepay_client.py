import re
from urllib.parse import quote, urlparse, urlunparse
from requests import Session
import requests
import json
import logging
from odoo.exceptions import UserError
from odoo import _
from .th_onepay_auth import ThOnePayAuth

_logger = logging.getLogger(__name__)

def build_signed_url(original_url, username, password):
    parsed = urlparse(original_url)

    # Replace netloc to add username:password@
    netloc = f"{username}:{password}@{parsed.hostname}"
    if parsed.port:
        netloc += f":{parsed.port}"

    # Giữ nguyên query string
    return urlunparse((parsed.scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment))

def build_public_url(original_url, headers):
    parsed = urlparse(original_url)
    forwarded_proto = (headers.get('x-forwarded-proto') or '').split(',')[0].strip()
    forwarded_host = (headers.get('x-forwarded-host') or '').split(',')[0].strip()

    scheme = forwarded_proto or parsed.scheme
    netloc = forwarded_host or parsed.netloc
    return urlunparse((scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment))

def build_configured_sign_url(sign_url, original_url):
    parsed_sign_url = urlparse(sign_url.strip())
    parsed_original_url = urlparse(original_url)
    query = parsed_sign_url.query or parsed_original_url.query
    return urlunparse((
        parsed_sign_url.scheme,
        parsed_sign_url.netloc,
        parsed_sign_url.path,
        parsed_sign_url.params,
        query,
        parsed_sign_url.fragment,
    ))

class ThOnePayAPIClient:
    """
    Client để tương tác với OnePay API.
    Cung cấp các phương thức để tạo mã qr cho hóa đơn, xác thực chữ ký yêu cầu.
    """

    def __init__(self, env):
        """Khởi tạo client với cấu hình từ model th.payment.gateway."""
        self.env = env
        self.gateway = env['th.payment.gateway'].sudo().search([('th_payment_gateway', '=', 'onepay')], limit=1)

        if not self.gateway:
            raise ValueError("Không tìm thấy cấu hình cổng OnePay trong hệ thống.")

        self.base_api_url = self.gateway.th_payment_gateway_url
        self.region = self.gateway.th_payment_gateway_region or 'onepay'
        self.service = self.gateway.th_payment_gateway_service or 'paycollect'
        self.timeout = self.gateway.th_payment_gateway_timeout or 30
        self.expires_time = self.gateway.th_payment_gateway_expires_time or '3600'
        self.sign_url = self.gateway.th_payment_gateway_sign_url
        self.verify_account = self.gateway.th_payment_gateway_verify_account
        self.verify_password = self.gateway.th_payment_gateway_verify_password
        self.th_secret_id = self.gateway.th_secret_id

        # Tái sử dụng kết nối TCP
        self._session: Session = requests.Session()

    def _get_merchant_credentials(self, journal_id):
        """Lấy thông tin merchant_id và merchant_key từ journal."""
        if not journal_id:
            return None, None

        # sudo(): đọc sổ nhật ký với quyền hệ thống, tránh lỗi ACL read trên account.journal.
        journal = self.env['account.journal'].sudo().browse(journal_id)
        if not journal.th_payment_gateway_id:
            return None, None

        # sudo(): th_secret_key bị giới hạn groups='base.group_system', cần sudo() để đọc gateway.
        gateway = journal.sudo().th_payment_gateway_id
        return gateway.th_secret_id, gateway.th_secret_key

    def _send_request(self, method, endpoint, payload=None, journal_id=None):
        """Gửi yêu cầu đến OnePay API với chữ ký xác thực."""
        api_url = f"{self.base_api_url}{endpoint}"
        payload_str = json.dumps(payload, separators=(',', ':')).encode('utf-8') if payload else b""

        merchant_id, merchant_key = self._get_merchant_credentials(journal_id)
        if not merchant_id or not merchant_key:
            raise UserError(_("OnePay merchant credentials not found for this journal."))

        auth = ThOnePayAuth(
            merchant_id=merchant_id,
            merchant_key=merchant_key,
            region=self.region,
            service=self.service
        )

        # Tạo các header đã ký
        headers = auth.generate_signed_request(method, api_url, payload_str)

        try:
            response = self._session.request(
                method,
                api_url,
                headers=headers,
                data=payload_str,
                timeout=self.timeout,
            )
            response.raise_for_status()
            _logger.info("OnePay API response: %s", response.status_code)

            return response.json()

        except requests.exceptions.HTTPError as e:
            error_content = e.response.text if e.response is not None else e
            _logger.error("HTTPError from OnePay: %s - %s", e, error_content)
            return error_content

        except Exception as e:
            _logger.exception("Unexpected error calling OnePay: %s", e)
            return e

    def _verify_request(self, method, endpoint, payload, headers):
        """ Xác thực chữ ký của yêu cầu từ OnePay."""
        merchant_id = self.gateway.th_secret_id
        merchant_key = self.gateway.th_secret_key
        verify_username = self.verify_account.login
        verify_password = self.verify_password

        try:
            if self.sign_url:
                clean_url = build_configured_sign_url(self.sign_url, str(endpoint))
            else:
                raw_url = build_public_url(str(endpoint), headers)
                clean_url = re.sub(r'/v\d+/', '/', raw_url, count=1)
            api_url = build_signed_url(clean_url, verify_username, verify_password)
            encoded_url = quote(api_url, safe="/")
            _logger.info("Final OnePay API URL: %s", encoded_url)

            date_header = headers.get('x-op-date')
            expires_header = headers.get('x-op-expires')

            auth = ThOnePayAuth(
                merchant_id=merchant_id,
                merchant_key=merchant_key,
                region=self.region,
                service=self.service
            )

            # Sinh lại chữ ký dùng đúng date_header và payload gốc
            generated_headers = auth.generate_signed_verify(method, encoded_url, payload, date_header, expires_header)

            received_signature = headers.get('x-op-authorization')
            generated_signature = generated_headers.get('X-OP-Authorization')
            valid = received_signature == generated_signature
            _logger.info("OnePay IPN signature valid: %s", valid)

            if not valid:
                _logger.warning("OnePay IPN signature mismatch.\nExpected: %s\nGot: %s",
                                generated_signature, received_signature)
            return valid

        except Exception as e:
            _logger.error("Error verifying OnePay IPN: %s", e, exc_info=True)
            raise UserError(_("Error verifying OnePay signature: %s") % e)


    def create_user_and_invoice(self, user_reference, user_data, invoice_reference, amount, description, journal_id):
        """
        Tạo người dùng và hóa đơn trên OnePay.
        """
        gateway, _ = self._get_merchant_credentials(journal_id)
        if not gateway:
            raise UserError(_("OnePay merchant key not found for this journal."))

        endpoint = "/paycollect/api/v1/batchs"
        # Chuẩn bị dữ liệu người dùng
        user_body = {
            "name": user_data.get("name", ""),
            "gender": user_data.get("gender"),
            "address": user_data.get("address"),
        }
        # Loại bỏ các trường có giá trị None
        user_body = {k: v for k, v in user_body.items() if v is not None}

        content = [
            {
                "name": "user",
                "do_on": "always",
                "method": "PUT",
                "href": f"/partners/{gateway}/users/{user_reference}",
                "body": user_body
            },
            {
                "name": "invoice",
                "do_on": "$user.response.status == 201 or $user.response.status == 200",
                "method": "PUT",
                "href": f"/partners/{gateway}/users/{user_reference}/invoices/{invoice_reference}",
                "body": {
                    "amount": str(amount),
                    "description": description
                }
            }
        ]
        return self._send_request('POST', endpoint, payload=content, journal_id=journal_id)

    def update_user_state(self, user_reference, state, journal_id):
        """Cập nhật trạng thái user trên OnePay."""

        endpoint = (
            f"/paycollect/api/v1/partners/"
            f"{self.th_secret_id}/users/{user_reference}"
        )
        payload = {"state": state}

        return self._send_request(
            method='PATCH',
            endpoint=endpoint,
            payload=payload,
            journal_id=journal_id,
        )
