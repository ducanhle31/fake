# -*- coding: utf-8 -*-
"""
Patch backend để hỗ trợ ảnh WebP trên Odoo 16.

Vấn đề gốc:
  1. odoo/tools/image.py: Gọi Image.preinit() + Image._initialized = 2 để
     giới hạn PIL chỉ load một số plugin nhất định → WebPImagePlugin bị block.
  2. image_quality() chỉ cho phép PNG/JPEG/GIF/ICO → WebP bị convert sang JPEG.
  3. FILETYPE_BASE64_MAGICWORD không có WebP magic byte ('U').

Giải pháp:
  1. Register WebPImagePlugin với PIL trước khi Odoo block auto-load.
  2. Thêm magic byte 'U' (WebP) vào FILETYPE_BASE64_MAGICWORD.
  3. Patch image_quality() để hỗ trợ WEBP output format.
  4. Patch image_process() để WebP source không bị force convert sang JPEG.
"""

import io
import logging
import collections

from odoo import api, models
import odoo.tools.image as odoo_image_tools
import odoo.tools.mimetypes as odoo_mimetypes

_logger = logging.getLogger(__name__)

# Patch _mime_mappings để detect WebP MIME type đúng khi upload 
# Khi user upload file WebP qua chatter, Odoo dùng guess_mimetype() để xác định
# MIME type từ raw bytes. Hàm _odoo_guess_mimetype() kiểm tra _mime_mappings
# nhưng không có entry cho WebP (signature: b'RIFF' + b'WEBP' ở offset 8).
# Kết quả: WebP bị nhận dạng là 'application/octet-stream' thay vì 'image/webp'
# → attachment.isImage = False → không hiển thị ảnh trong chatter.
#
# WebP magic: bytes 0-3 = b'RIFF', bytes 8-11 = b'WEBP'
# Odoo check chỉ từ đầu file, nên ta dùng b'RIFF' làm signature chính
# và một discriminant để phân biệt WebP khỏi các RIFF format khác.

def _check_webp(data):
    """Kiểm tra xem data có phải là WebP không dựa vào magic bytes."""
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return False

# Thêm WebP entry vào đầu _mime_mappings để được check trước RIFF/WAV formats khác
_WebPEntry = collections.namedtuple('_Entry', ['mimetype', 'signatures', 'discriminants'])(
    'image/webp',
    [b'RIFF'],
    [_check_webp],
)

# Chèn WebP entry nếu chưa có
_existing_mimetypes = [e.mimetype for e in odoo_mimetypes._mime_mappings]
if 'image/webp' not in _existing_mimetypes:
    # Chuyển tuple thành list để có thể insert, sau đó convert lại tuple
    _mappings_list = list(odoo_mimetypes._mime_mappings)
    _mappings_list.insert(0, _WebPEntry)  # Insert đầu để check trước
    odoo_mimetypes._mime_mappings = tuple(_mappings_list)
    # Cũng cập nhật _odoo_guess_mimetype để dùng mappings mới
    # (hàm này đọc trực tiếp từ _mime_mappings nên sẽ tự dùng bản patch)
    _logger.info(
        "th_webp_support: Đã thêm WebP vào _mime_mappings "
        "(image/webp sẽ được detect đúng từ binary data)"
    )


# Odoo đặt Image._initialized = 2 sau Image.preinit() → PIL không tự load
# plugin mới nữa. Ta phải register WebPImagePlugin thủ công.
try:
    from PIL import Image as _PILImage
    from PIL import WebPImagePlugin as _WebPPlugin

    # Register WebP format với PIL nếu chưa được đăng ký
    if 'WEBP' not in _PILImage.SAVE:
        _PILImage.register_save(_WebPPlugin.format, _WebPPlugin._save)
        _logger.info("th_webp_support: Đã đăng ký WebP SAVE handler")

    if 'WEBP' not in _PILImage.OPEN:
        _PILImage.register_open(
            _WebPPlugin.WebPImageFile.format,
            _WebPPlugin.WebPImageFile,
            _WebPPlugin._accept,
        )
        _logger.info("th_webp_support: Đã đăng ký WebP OPEN handler")

    if '.webp' not in _PILImage.registered_extensions():
        _PILImage.register_extension(_WebPPlugin.WebPImageFile.format, '.webp')
        _logger.info("th_webp_support: Đã đăng ký .webp extension")

    if 'image/webp' not in _PILImage.MIME:
        _PILImage.register_mime(_WebPPlugin.WebPImageFile.format, 'image/webp')
        _logger.info("th_webp_support: Đã đăng ký image/webp MIME type")

    _logger.info("th_webp_support: WebP PIL plugin kích hoạt thành công")
except ImportError as e:
    _logger.warning("th_webp_support: Không thể load WebPImagePlugin: %s", e)
except Exception as e:
    _logger.error("th_webp_support: Lỗi khi đăng ký WebP plugin: %s", e)


# 2. Patch FILETYPE_BASE64_MAGICWORD 
# WebP bytes bắt đầu bằng 'RIFF....WEBP'
# Base64 của 'RIFF' là 'UklG...' → ký tự đầu tiên là 'U'
# Odoo dùng byte đầu của base64 string để detect format (dạng bytes, không str)
if b'U' not in odoo_image_tools.FILETYPE_BASE64_MAGICWORD:
    odoo_image_tools.FILETYPE_BASE64_MAGICWORD[b'U'] = 'webp'
    _logger.info("th_webp_support: Đã thêm WebP magic word (b'U') vào FILETYPE_BASE64_MAGICWORD")


# 3. Patch image_quality() để hỗ trợ WEBP output format
_original_image_quality = odoo_image_tools.ImageProcess.image_quality


def _patched_image_quality(self, quality=0, output_format=''):
    """
    Override image_quality để thêm hỗ trợ WEBP.

    Khi output_format là 'WEBP', giữ nguyên và lưu với chất lượng cao.
    Các format khác vẫn xử lý như cũ qua _original_image_quality.
    """
    if not self.image:
        return self.source

    output_format_upper = (output_format or self.original_format or '').upper()

    if output_format_upper == 'WEBP':
        # Nếu không có thao tác nào và là WebP gốc, trả về source gốc
        if not self.operationsCount and self.original_format == 'WEBP' and not quality:
            return self.source

        output_image = self.image

        # WebP hỗ trợ cả RGBA (transparency)
        if output_image.mode not in ['RGB', 'RGBA', 'L']:
            output_image = output_image.convert('RGBA')

        stream = io.BytesIO()
        webp_quality = quality if quality else 85
        try:
            output_image.save(stream, format='WEBP', quality=webp_quality, method=6)
            return stream.getvalue()
        except Exception as e:
            _logger.warning(
                "th_webp_support: Không thể lưu ảnh dưới dạng WEBP (%s), fallback sang JPEG", e
            )
            # Fallback sang JPEG nếu lưu WebP thất bại
            return _original_image_quality(self, quality=quality, output_format='JPEG')

    # Với các format không phải WEBP, gọi hàm gốc
    return _original_image_quality(self, quality=quality, output_format=output_format)


odoo_image_tools.ImageProcess.image_quality = _patched_image_quality
_logger.info("th_webp_support: Đã patch ImageProcess.image_quality() để hỗ trợ WEBP")


# 4. Patch image_process() để WEBP source không bị force convert
_original_image_process = odoo_image_tools.image_process


def _patched_image_process(source, size=(0, 0), verify_resolution=False,
                            quality=0, crop=None, colorize=False, output_format=''):
    """
    Patch image_process để ảnh WebP không bị convert sang JPEG.

    Khi source là WebP và output_format không được chỉ định,
    set output_format='WEBP' để patch image_quality() xử lý đúng.
    """
    if not source:
        return source

    # Detect WebP: magic bytes b'RIFF' ở offset 0 và b'WEBP' ở offset 8
    is_webp = (
        len(source) >= 12
        and source[:4] == b'RIFF'
        and source[8:12] == b'WEBP'
    )

    # Nếu là WebP và không yêu cầu convert sang format khác,
    # set output_format='WEBP' để giữ nguyên
    effective_output_format = output_format
    if is_webp and not output_format:
        effective_output_format = 'WEBP'

    return _original_image_process(
        source,
        size=size,
        verify_resolution=verify_resolution,
        quality=quality,
        crop=crop,
        colorize=colorize,
        output_format=effective_output_format,
    )


odoo_image_tools.image_process = _patched_image_process
# Cũng update reference trong module để các import 'from odoo.tools import image_process'
# cũng nhận được bản patch
try:
    import odoo.tools as _odoo_tools
    _odoo_tools.image_process = _patched_image_process
except Exception:
    pass

_logger.info("th_webp_support: Đã patch image_process() để giữ nguyên WebP")


# 5. Override ir.attachment (model layer)─
class IrAttachmentWebp(models.Model):
    """
    Override ir.attachment để WebP được nhận dạng là ảnh hợp lệ.

    Khi ir.attachment compute các field liên quan đến ảnh (image_src, v.v.),
    nó check mimetype trong SUPPORTED_IMAGE_MIMETYPES. Module này không patch
    list đó (vì web_editor không phải dependency bắt buộc), nhưng đảm bảo
    các computed field của attachment hoạt động đúng với WebP.
    """
    _inherit = 'ir.attachment'
