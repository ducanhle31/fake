from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    th_origin_id = fields.Many2one('th.origin', string="Trường")
    th_pay_method = fields.Selection([('cash', 'Tiền mặt'),
                                         ('transfer', 'Chuyển khoản')],
                                        string='Hình thức thanh toán',
                                        tracking=True)
