/** @odoo-module **/
import { registerPatch } from '@mail/model/model_core';

registerPatch({
    name: 'Attachment',
    fields: {
        /**
         * Override isImage để thêm 'image/webp' vào danh sách các MIME type ảnh.
         */
        isImage: {
            compute() {
                return this._super() || this.mimetype === 'image/webp';
            },
        },
    },
});
