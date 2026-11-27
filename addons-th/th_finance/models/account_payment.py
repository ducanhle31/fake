from odoo import models, fields, api, _


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    th_account_payment_id = fields.Many2one('th.account.payment',
                                            string='Thu chi theo hoá đơn')

    @api.depends('partner_id', 'journal_id', 'destination_journal_id')
    def _compute_is_internal_transfer(self):
        for payment in self:
            payment.is_internal_transfer = payment.partner_id \
                                           and payment.partner_id == payment.journal_id.company_id.partner_id \
                                           and payment.destination_journal_id
            if self._context.get('is_internal_transfer'):
                payment.is_internal_transfer = True
