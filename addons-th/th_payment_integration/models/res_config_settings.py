from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_qr_code_batch_size = fields.Integer(
        string="Kích thước batch tạo QR",
        config_parameter='th_payment_integration.qr_code_batch_size',
        default=100,
        help="Số hóa đơn được xử lý trong mỗi queue job tạo mã QR.",
    )

    th_transaction_processing_url = fields.Char(
        string="URL xử lý giao dịch thanh toán",
        config_parameter='th_payment_integration.transaction_processing_url',
        help=(
            "URL dùng chung để các cổng thanh toán gửi kết quả về Odoo, "
            "ví dụ https://samdev.aumpilot.com/transaction/processing."
        ),
    )

    @api.constrains('th_qr_code_batch_size')
    def _check_th_qr_code_batch_size(self):
        for record in self:
            if record.th_qr_code_batch_size < 1:
                raise ValidationError(_("Kích thước batch tạo QR phải lớn hơn 0."))
