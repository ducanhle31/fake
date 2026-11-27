from odoo import api, SUPERUSER_ID, registry
import logging
import json
from typing import Any
from .sanitize import sanitize_for_log

_logger = logging.getLogger(__name__)


def _safe_json(obj: Any) -> str:
    try:
        s = json.dumps(obj, ensure_ascii=False, default=str)
    except Exception:
        s = json.dumps({"_raw_str": str(obj)}, ensure_ascii=False)
    return s

# Hàm ghi log API dùng chung
def log_api_result(
    db_name: str,
    fastapi_id: int | bool | None,
    fastapi_name: str | bool | None,
    input_data: Any,
    success: bool,
    message: str,
    function_call: str = "",
    response_time: float = 0.0,
):
    state = "success" if success else "error"

    try:
        sanitized_input = sanitize_for_log(input_data)
        # Tạo cursor mới thay vì sử dụng cursor cũ
        with registry(db_name).cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            env["th.log.api"].sudo().create({
                "state": state,
                "th_model": fastapi_name or False,
                "th_description": message or "",
                "th_function_call": function_call or "",
                "th_time_response": response_time or 0.0,
                "is_log_fast_api": True,
                "th_input_data": _safe_json(sanitized_input),
                "th_fastapi_endpoint_id": fastapi_id or False,
            })
            cr.commit()
    except Exception:
        _logger.exception("Lỗi ghi log API")
