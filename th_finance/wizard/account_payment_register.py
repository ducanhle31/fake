from odoo import fields, models, api, _
from odoo.exceptions import UserError


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    writeoff_account_id = fields.Many2one(domain="[('deprecated', '=', False),"
                                                 "('company_id', '=', company_id),"
                                                 "('th_is_exchange_difference', '=', True)]")
