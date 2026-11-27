# utils/sanitize.py
from __future__ import annotations

import json
import re
from typing import Any, Iterable, Optional, Set


_DEFAULT_SENSITIVE_KEYS = {
    # oauth/auth
    "authorization", "cookie", "set-cookie",
    "access_token", "refresh_token", "id_token", "token",
    # client creds
    # "client_id", 
    "client_secret", "secret", "password",
    # crypto/signature
    "private_key", "signature", "api_key", "apikey",
}

# Bearer/Basic tokens in strings
_RE_BEARER = re.compile(r"(?i)\b(bearer)\s+([^\s,;]+)")
_RE_BASIC  = re.compile(r"(?i)\b(basic)\s+([^\s,;]+)")

# JWT-ish tokens
_RE_JWT = re.compile(r"\beyJ[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{8,}\b")

# querystring-ish secrets
_RE_QS = re.compile(
    r"(?i)\b(access_token|refresh_token|client_secret|api_key|apikey|password|signature)=([^&\s]+)"
)

# PEM Private Keys
_RE_PEM_PRIVATE = re.compile(
    r"-----BEGIN [A-Z0-9_\s-]+ PRIVATE KEY-----[\s\S]+?-----END [A-Z0-9_\s-]+ PRIVATE KEY-----",
    re.IGNORECASE,
)


def sanitize_for_log(
    payload: Any,
    *,
    extra_sensitive_keys: Optional[Iterable[str]] = None,
    mask: str = "***",
    max_str: int = 1000,
) -> Any:
    """
    Sanitize payload trước khi log:
    - Mask key nhạy cảm ở mọi cấp (dict/list).
    - Mask token trong string: Bearer/Basic/JWT/querystring.
    - Giới hạn độ dài string để log gọn.
    """
    # cố gắng deep-copy để tránh mutate input + đảm bảo JSON-safe
    try:
        obj = json.loads(json.dumps(payload, default=str))
    except Exception:
        obj = payload

    sensitive = set(_DEFAULT_SENSITIVE_KEYS)
    if extra_sensitive_keys:
        sensitive |= {str(k).lower() for k in extra_sensitive_keys}

    seen: Set[int] = set()

    def _mask_string(s: str) -> str:
        if not s:
            return s
        s = _RE_PEM_PRIVATE.sub(mask, s)
        # giảm rủi ro log quá dài
        if len(s) > max_str:
            s = s[:max_str] + "…"

        s = _RE_BEARER.sub(lambda m: f"{m.group(1)} {mask}", s)
        s = _RE_BASIC.sub(lambda m: f"{m.group(1)} {mask}", s)
        s = _RE_JWT.sub(mask, s)
        s = _RE_QS.sub(lambda m: f"{m.group(1)}={mask}", s)
        return s

    def _is_sensitive_key(k: str) -> bool:
        lk = k.lower()
        if lk in sensitive:
            return True
        # bắt thêm các biến thể phổ biến
        return (
            "secret" in lk
            or "password" in lk
            or "signature" in lk
            or lk.endswith("_token")
            or lk.endswith("token")
            or lk.endswith("_key")
            or lk.endswith("key")
        )

    def _walk(x: Any) -> Any:
        # chống vòng tham chiếu nếu payload có object lạ
        xid = id(x)
        if xid in seen:
            return mask
        seen.add(xid)

        if isinstance(x, dict):
            out = {}
            for k, v in x.items():
                ks = str(k)
                if _is_sensitive_key(ks):
                    out[k] = mask
                else:
                    out[k] = _walk(v)
            return out

        if isinstance(x, list):
            return [_walk(i) for i in x]

        if isinstance(x, tuple):
            return tuple(_walk(i) for i in x)

        if isinstance(x, str):
            return _mask_string(x)

        return x

    return _walk(obj)
