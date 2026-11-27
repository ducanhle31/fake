import re

DEFAULT_VA_PREFIX = "IEDU"
DEFAULT_VA_CODE = "A01"
VA_CODE_SIZE = 3
VCB_REFERENCE_SIZE = 12
VCB_VA_NUMBER_SIZE = 19
VCB_REFERENCE_PATTERN = re.compile(r"^I\d{11}$")


def create_va_number(reference, va_code=None, va_prefix=None):
    """Tạo mã định danh VCB từ thành phần mã tham chiếu."""
    return f"{va_prefix or DEFAULT_VA_PREFIX}{va_code or DEFAULT_VA_CODE}{reference}"


def get_va_code(va_number, va_prefix=None, va_code_size=VA_CODE_SIZE):
    """Tách mã trường từ mã định danh VCB."""
    va_prefix = va_prefix or DEFAULT_VA_PREFIX

    return va_number[len(va_prefix):len(va_prefix) + va_code_size]


def get_va_reference(va_number, va_prefix=None, va_code_size=VA_CODE_SIZE):
    """Tách thành phần mã tham chiếu từ mã định danh VCB."""
    va_prefix = va_prefix or DEFAULT_VA_PREFIX

    return va_number[len(va_prefix) + va_code_size:]


def is_vcb_reference(reference):
    return bool(VCB_REFERENCE_PATTERN.fullmatch(reference or ""))
