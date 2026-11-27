from psycopg2 import errors as pg_errors
from odoo.api import Environment


def set_vcb_db_timeout(env: Environment, timeout_ms: int):
    """
    Áp dụng statement_timeout cho transaction hiện tại.
    Chỉ ảnh hưởng request VCB đang xử lý.
    """
    env.cr.execute("SET LOCAL statement_timeout = %s", (timeout_ms,))


def reset_db_after_timeout(env):
    """
    BẮT BUỘC gọi khi bị QueryCanceled
    để reset transaction & cursor
    """
    try:
        env.cr.rollback()
    except Exception:
        pass

def is_vcb_db_timeout(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(k in text for k in [
        "statement timeout",
        "canceling statement",
        "query canceled",
        "timeout",
        "psycopg",
    ])
