DEFAULT_VA_PREFIX = "IEDU"
DEFAULT_VA_CODE = "A01"
VA_CODE_SIZE = 3


def create_va_number(th_reference_invoice, va_code=None, va_prefix=None):
    """Create VCB virtual account number: prefix + school code + invoice reference."""
    return f"{va_prefix or DEFAULT_VA_PREFIX}{va_code or DEFAULT_VA_CODE}{th_reference_invoice}"


def get_va_code(va_number, va_prefix=None, va_code_size=VA_CODE_SIZE):
    """Extract school code from VCB virtual account number."""
    va_prefix = va_prefix or DEFAULT_VA_PREFIX

    return va_number[len(va_prefix):len(va_prefix) + va_code_size]


def get_th_reference_invoice(va_number, va_prefix=None, va_code_size=VA_CODE_SIZE):
    """Extract invoice reference from VCB virtual account number."""
    va_prefix = va_prefix or DEFAULT_VA_PREFIX

    return va_number[len(va_prefix) + va_code_size:]
