from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    th_payment_gateway_id = fields.Many2one('th.payment.gateway', string="Tài khoản cổng thanh toán")

    # def write(self, vals):
    #     res = super().write(vals)
    #     if 'th_origin_id' in vals or 'th_payment_gateway_id' in vals:
    #         for journal in self:
    #             moves = self.env['account.move'].search([
    #                 ('th_account_move', '=', 'srm'),
    #                 ('th_srm_major', '=', journal.th_origin_id.id)
    #             ])
    #             for move in moves:
    #                 if move.th_account_move == 'srm' and move.th_srm_major:
    #                     linked_journal = self.env['account.journal'].search([
    #                         ('th_origin_id', '=', move.th_srm_major.id),
    #                         ('th_payment_gateway_id', '!=', False)
    #                     ], limit=1)
    #                     move.th_journal_id = linked_journal.id if linked_journal else False
    #     return res
