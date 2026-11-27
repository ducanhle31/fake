import hashlib
import hmac
import urllib.parse
from datetime import datetime
import logging

_logger = logging.getLogger(__name__)

SCHEME = "OWS1"
ALGORITHM = 'OWS1-HMAC-SHA256'
TERMINATOR = "ows1_request"

def _hmac_sha256(key, data):
    if isinstance(key, str):
        key = key.encode('utf-8')
    return hmac.new(key, data.encode('utf-8'), hashlib.sha256).digest()

def _hmac_sha256_hex(key_hex, data):
    key_bytes = bytes.fromhex(key_hex)
    return hmac.new(key_bytes, data.encode('utf-8'), hashlib.sha256).hexdigest()

def _sha256_hash(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()

def _uri_encode(data, encode_slash=True):
    return urllib.parse.quote(data, safe='' if encode_slash else '/')

class ThOnePayAuth:
    """ Tạo chữ ký và các header xác thực cho các request đến OnePay. """

    def __init__(self, merchant_id, merchant_key, region, service):
        self.merchant_id = merchant_id
        self.merchant_key = merchant_key
        self.region = region
        self.service = service

    def generate_signed_request(self, method, url, payload_str="", date_header=None):
        """
        Tạo ra một dictionary chứa đầy đủ các header cần thiết cho một request,
        bao gồm cả header X-OP-Authorization đã được ký.
        """
        if url.startswith('/'):
            canonical_uri = url
        else:
            parsed_url = urllib.parse.urlparse(url)
            canonical_uri = _uri_encode(parsed_url.path, encode_slash=False)

        if not date_header:
            now = datetime.utcnow()
            date_header = now.strftime("%Y%m%dT%H%M%SZ")
            date_stamp = now.strftime("%Y%m%d")
        else:
            date_stamp = date_header[:8]

        # Các header sẽ được ký
        headers_to_sign = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'x-op-date': date_header,
            'x-op-expires': '3600'
        }

        # 1. Tạo Canonical Request
        canonical_headers_str = ""
        signed_header_names = ";".join(sorted(headers_to_sign.keys()))
        for key in sorted(headers_to_sign.keys()):
            canonical_headers_str += f"{key.lower()}:{headers_to_sign[key].strip()}\n"

        hashed_payload = _sha256_hash(payload_str)
        canonical_request = "\n".join(
            [method, canonical_uri, "", canonical_headers_str, signed_header_names, hashed_payload])

        # 2. Tạo String to Sign
        # date_stamp = time_stamp.strftime('%Y%m%d')
        scope = f"{date_stamp}/{self.region}/{self.service}/{TERMINATOR}"
        string_to_sign = "\n".join([ALGORITHM, date_header, scope, _sha256_hash(canonical_request)])

        # 3. Tính toán chữ ký
        date_key = _hmac_sha256((SCHEME + self.merchant_key).encode('utf-8'), date_stamp).hex()
        date_region_key = _hmac_sha256_hex(date_key, self.region)
        date_region_service_key = _hmac_sha256_hex(date_region_key, self.service)
        signing_key = _hmac_sha256_hex(date_region_service_key, TERMINATOR)
        signature = _hmac_sha256_hex(signing_key, string_to_sign)

        # Tạo header Authorization
        credential = f"{self.merchant_id}/{scope}"
        auth_header_value = f"{ALGORITHM} Credential={credential},SignedHeaders={signed_header_names},Signature={signature}"

        # Trả về dict header hoàn chỉnh
        final_headers = headers_to_sign.copy()
        final_headers['X-OP-Authorization'] = auth_header_value
        final_headers['X-OP-Date'] = date_header

        return final_headers

    def generate_signed_verify(self, method, url, payload_str="", date_header=None, expires_time=None):
        """
        Tạo ra một dictionary chứa đầy đủ các header cần thiết cho một request,
        bao gồm cả header X-OP-Authorization đã được ký.
        """
        # Nếu không có date_header thì tự tạo mới (lấy thời gian hiện tại)
        if not date_header:
            time_stamp = datetime.utcnow()
            date_header = time_stamp.strftime("%Y%m%dT%H%M%SZ")
        else:
            # Nếu đã truyền từ ngoài (dùng khi verify)
            time_stamp = datetime.strptime(date_header, "%Y%m%dT%H%M%SZ")

        # Các header sẽ được ký
        headers_to_sign = {
            'x-op-date': date_header,
            'x-op-expires': expires_time
        }
        _logger.info("Headers to Sign: %s", headers_to_sign)

        # 1. Tạo Canonical Request
        canonical_headers_str = ""
        signed_header_names = ";".join(sorted(headers_to_sign.keys()))
        for key in sorted(headers_to_sign.keys()):
            canonical_headers_str += f"{key.lower()}:{headers_to_sign[key].strip()}\n"

        hashed_payload = _sha256_hash(payload_str)
        _logger.info("Hash Payload: %s", hashed_payload)
        canonical_request = "\n".join(
            [method, url, "", canonical_headers_str, signed_header_names, hashed_payload])
        _logger.info("Canonical Request: %s", canonical_request)

        # 2. Tạo String to Sign
        date_stamp = time_stamp.strftime('%Y%m%d')
        scope = f"{date_stamp}/{self.region}/{self.service}/{TERMINATOR}"
        string_to_sign = "\n".join([ALGORITHM, date_header, scope, _sha256_hash(canonical_request)])
        _logger.info("String to Sign: %s", string_to_sign)

        # 3. Tính toán chữ ký
        date_key = _hmac_sha256((SCHEME + self.merchant_key).encode('utf-8'), date_stamp).hex()
        date_region_key = _hmac_sha256_hex(date_key, self.region)
        date_region_service_key = _hmac_sha256_hex(date_region_key, self.service)
        signing_key = _hmac_sha256_hex(date_region_service_key, TERMINATOR)
        _logger.info("Signing Key: %s", signing_key)
        signature = _hmac_sha256_hex(signing_key, string_to_sign)
        _logger.info("Signature: %s", signature)

        # Tạo header Authorization
        credential = f"{self.merchant_id}/{scope}"
        auth_header_value = f"{ALGORITHM} Credential={credential},SignedHeaders={signed_header_names},Signature={signature}"

        # Trả về dict header hoàn chỉnh
        final_headers = headers_to_sign.copy()
        final_headers['X-OP-Authorization'] = auth_header_value
        final_headers['X-OP-Date'] = date_header

        return final_headers