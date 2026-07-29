import base64
import hashlib

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa


def generate_rsa_keypair(key_size: int = 2048) -> tuple[str, str]:
    """Sinh cặp RSA key mới: private + public."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()

    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()

    return private_pem, public_pem

# HÀM KÝ RSA-SHA256 (PRIVATE KEY – AUM)
def rsa_sign(private_key_pem: str, data: str) -> str:
    """
    Ký dữ liệu bằng RSA-SHA256 theo chuẩn PKCS#1 v1.5 (đúng chuẩn VCB yêu cầu).
    - private_key_pem: nội dung private key dạng chuỗi PEM (không phải file path)
    - data: chuỗi cần ký, VD: "DIG|refNumber|SECRET_KEY"
    Trả về chữ ký dạng Base64.
    """

    # 1) Load private key từ chuỗi PEM
    # serialization.load_pem_private_key yêu cầu input là bytes → phải .encode()
    private_key = serialization.load_pem_private_key(
        private_key_pem.encode(),     # chuyển string PEM → bytes
        password=None,                # private key không đặt password
    )

    # 2) Tiến hành ký dữ liệu
    # private_key.sign sẽ:
    #   - Băm dữ liệu bằng SHA256
    #   - Ký hash bằng RSA (private key)
    #   - Dùng chuẩn padding PKCS#1 v1.5 (VCB bắt buộc)
    signature = private_key.sign(
        data.encode("utf-8"),         # dữ liệu cần ký phải là bytes
        padding.PKCS1v15(),           # chuẩn padding ngân hàng sử dụng
        hashes.SHA256()               # thuật toán băm SHA-256
    )

    # 3) Encode chữ ký thành Base64 để gắn vào JSON gửi sang VCB
    return base64.b64encode(signature).decode()

# HÀM VERIFY RSA-SHA256 (PUBLIC KEY – AUM hoặc VCB)
def rsa_verify(public_key_pem: str, data: str, signature_b64: str) -> bool:
    """
    Xác thực chữ ký RSA-SHA256.
    - public_key_pem: public key tương ứng (public key của AUM hoặc VCB)
    - data: dữ liệu gốc dùng để xác thực
    - signature_b64: chữ ký Base64 nhận được
    Trả về True nếu hợp lệ, False nếu sai.
    """

    # 1) Load public key từ chuỗi PEM (không phải file path)
    public_key = serialization.load_pem_public_key(
        public_key_pem.encode()
    )

    # 2) Decode chữ ký từ Base64 → bytes thật
    signature = base64.b64decode(signature_b64)

    try:
        # 3) Verify chữ ký
        # public_key.verify sẽ:
        #   - Băm dữ liệu bằng SHA256
        #   - Giải mã chữ ký RSA
        #   - So sánh hash → nếu trùng thì chữ ký hợp lệ
        public_key.verify(
            signature,
            data.encode("utf-8"),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        return True   # Chữ ký đúng
    except Exception:
        # Nếu verify lỗi (chữ ký không khớp / dữ liệu bị sửa / key sai)
        return False

def sha256_sign(data: str) -> str:
    """
    Ký SHA256: trả về chuỗi hex.
    """
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def sha256_verify(data: str, signature: str) -> bool:
    if not signature:
        return False
    return sha256_sign(data) == signature.strip()
