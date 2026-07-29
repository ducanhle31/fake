from odoo import fields, models, api


class ThPaymentMethod(models.Model):
    _name = 'th.payment.method'
    _description = 'Hình thức thanh toán'

    name = fields.Char(string='Tên hình thức', required=True)
    th_journal_id = fields.Many2one(
        'account.journal',
        string='Sổ nhật ký',
        required=True,
    )

