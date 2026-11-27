/** @odoo-module **/


import { patch } from "@web/core/utils/patch";
import { ImageField, fileTypeMagicWordMap } from "@web/views/fields/image/image_field";
import { isBinarySize } from "@web/core/utils/binary";
import { url } from "@web/core/utils/urls";

// WebP file bắt đầu bằng bytes: 52 49 46 46 (RIFF)
// Base64 encode: 3 bytes đầu = 'RIF' → 'UklG' → ký tự đầu là 'U'
if (!fileTypeMagicWordMap['U']) {
    fileTypeMagicWordMap['U'] = 'webp';
}

patch(ImageField.prototype, "th_webp_support.ImageField", {
    /**
     * Override getUrl để xử lý WebP base64 data URI đúng cách.
     *
     * Odoo gốc dùng ký tự đầu của base64 string để detect image type.
     * WebP base64 bắt đầu bằng 'U' (từ 'UklG...' = base64 của 'RIFF').
     * Sau khi thêm vào fileTypeMagicWordMap, getUrl() gốc sẽ tự hoạt động.
     * Tuy nhiên, override này đảm bảo không có edge case.
     *
     * @param {string} previewFieldName
     * @returns {string} URL của ảnh
     */
    getUrl(previewFieldName) {
        if (this.state.isValid && this.props.value) {
            if (isBinarySize(this.props.value)) {
                // Binary size: dùng /web/image URL (server side)
                // Server đã được patch Python để serve WebP đúng
                if (!this.rawCacheKey) {
                    this.rawCacheKey = this.props.record.data.__last_update;
                }
                return url("/web/image", {
                    model: this.props.record.resModel,
                    id: this.props.record.resId,
                    field: previewFieldName,
                    unique: this._getCacheKey(),
                });
            } else {
                // Base64 data: detect MIME type từ magic word
                const firstChar = this.props.value[0];
                const imageType = fileTypeMagicWordMap[firstChar] || "png";
                return `data:image/${imageType};base64,${this.props.value}`;
            }
        }
        return "/web/static/img/placeholder.png";
    },

    /**
     * Helper: lấy cache key từ rawCacheKey (DateTime hoặc empty string).
     * @returns {string|number}
     */
    _getCacheKey() {
        const { rawCacheKey } = this;
        if (rawCacheKey && typeof rawCacheKey.ts !== 'undefined') {
            return rawCacheKey.ts;
        }
        return "";
    },
});

