from urllib.parse import urlparse

from odoo import _
from odoo.exceptions import UserError


TRANSACTION_PROCESSING_URL_PARAM = (
    "th_payment_integration.transaction_processing_url"
)
TRANSACTION_PROCESSING_PATH = "/transaction/processing"


def get_transaction_processing_url(env):
    """Lấy URL xử lý giao dịch dùng chung cho các cổng thanh toán."""
    api_url = (
        env["ir.config_parameter"]
        .sudo()
        .get_param(TRANSACTION_PROCESSING_URL_PARAM)
        or ""
    ).strip().rstrip("/")

    if not api_url:
        raise UserError(_(
            "Chưa cấu hình URL xử lý giao dịch thanh toán. Vui lòng thiết lập "
            "tham số th_payment_integration.transaction_processing_url."
        ))

    parsed_url = urlparse(api_url)
    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        raise UserError(_(
            "URL xử lý giao dịch thanh toán không hợp lệ. URL phải bắt đầu "
            "bằng http:// hoặc https://."
        ))

    url_path = parsed_url.path.rstrip("/")
    if not url_path.endswith(TRANSACTION_PROCESSING_PATH):
        url_path = f"{url_path}{TRANSACTION_PROCESSING_PATH}"

    return parsed_url._replace(path=url_path).geturl()
