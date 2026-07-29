from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThReceiptMatrix(models.Model):
    _name = 'th.receipt.matrix'
    _description = 'Ma trận hạch toán'

    _sql_constraints = [
        # Độ ưu tiên không được trùng
        (
            'uniq_priority',
            'unique(th_priority)',
            'Độ ưu tiên không được trùng nhau!'
        ),
    ]
    th_product_id = fields.Many2one('product.product', string="Sản phẩm",index=True, required=True)
    th_pay_method = fields.Selection([('cash', 'Tiền mặt'),
                                      ('transfer', 'Chuyển khoản')],
                                     string='Hình thức thanh toán',
                                     tracking=True)
    th_receipt_location = fields.Selection([('aum', 'AUM'), ('school', 'Trường')], string="Thu tại")
    th_origin_id = fields.Many2one('th.origin', string="Trường")
    th_priority = fields.Integer(string="Thứ tự ưu tiên", required=True)
    th_outstanding_balance = fields.Boolean(string="Tiền dư", required=True)
    th_undetermined = fields.Boolean(string="Không xác định")
    th_account_debit_id = fields.Many2one('account.account', string="Tài khoản nợ", required=True,index=True, help="Tài khoản nợ liên quan")
    th_account_credit_id = fields.Many2one('account.account', string="Tài khoản có", required=True,index=True, help="Tài khoản có liên quan")
    th_module = fields.Selection(selection=[('crm', 'CRM'),
                                            ('apm', 'APM'),
                                            ('srm', 'SRM')],
                                 string="Module",index=True,
                                 tracking=True)
    th_percentage_school = fields.Float(string="% Trường", default=0.0, help="Tỷ lệ phần trăm của trường")
    th_percentage_aum = fields.Float(string="% AUM", default=0.0, help="Tỷ lệ phần trăm của AUM")

    @api.constrains('th_percentage_school', 'th_percentage_aum')
    def _constrains_percentage(self):
        if self.th_percentage_school or self.th_percentage_aum:
            if self.th_percentage_school + self.th_percentage_aum != 100:
                raise ValidationError("Tổng tỷ lệ % Trường và % AUM phải bằng 100.")

    @api.constrains('th_product_id', 'th_pay_method', 'th_receipt_location', 'th_origin_id', 'th_outstanding_balance', 'th_module')
    def _constrains_dup_condition(self):
        for rec in self:
            domain = [
                ('id', '!=', rec.id),
                ('th_product_id', '=', rec.th_product_id.id),
                ('th_pay_method', '=', rec.th_pay_method),
                ('th_receipt_location', '=', rec.th_receipt_location),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_outstanding_balance', '=', rec.th_outstanding_balance),
                ('th_module', '=', rec.th_module),
            ]
            if self.search_count(domain):
                raise ValidationError(_(
                    "Đã tồn tại bản ghi trùng với tổ hợp: "
                    "Sản phẩm + Hình thức thanh toán + Thu tại + Trường + Tiền dư + Module."
                ))

# chỉ chọn ma trận bút toán ko xác định duy nhất
    @api.constrains('th_undetermined')
    def _constrains_unique_undetermined(self):
        for rec in self:
            if rec.th_undetermined:
                count = self.search_count([
                    ('id', '!=', rec.id),
                    ('th_undetermined', '=', True),
                ])
                if count:
                    raise ValidationError(_("Chỉ được phép có 1 ma trận hạch toán Không xác định."))

# nợ có ko đc giống nhau
    @api.constrains('th_account_debit_id', 'th_account_credit_id')
    def _constrains_account_debit_credit(self):
        for rec in self:
            if (
                    rec.th_account_debit_id
                    and rec.th_account_credit_id
                    and rec.th_account_debit_id.id == rec.th_account_credit_id.id
            ):
                raise ValidationError(_("Tài khoản nợ và tài khoản có không được giống nhau."))
