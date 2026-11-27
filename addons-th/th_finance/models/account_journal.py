from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    # Trường đơn vị sử dụng cho sổ nhật ký - dùng để tách sao kê theo đơn vị trưởng
    # (Nếu th_select_module đã cài thì field này sẽ được ghi đè bởi th_select_module, không conflict)
    th_origin_id = fields.Many2one('th.origin', string="Trường")
    th_vnpay_auto = fields.Boolean("Thanh toán tự động VNPay")
    th_payment_auto = fields.Selection([
        ('vnpay', 'VNPay'),
        ('momo', 'Momo'),
        ('onepay', 'OnePay'),
        ('bank', 'Chuyển khoản (Bank)'),
        ('cod', 'COD'),
    ], string="Thanh toán tự động", help="Chọn phương thức thanh toán tự động cho sổ này.")
    th_receipt_location = fields.Selection([('aum', 'AUM'), ('school', 'Trường')], string="Thu tại")

    @api.constrains('th_payment_auto')
    def _check_unique_payment_auto(self):
        if self.th_payment_auto:
            exists = self.search([
                ('id', '!=', self.id),
                ('th_payment_auto', '=', self.th_payment_auto)
            ], limit=1)
            if exists:
                raise ValidationError("Chỉ được phép có một sổ được đánh dấu là thanh toán tự động cho phương thức này.")

