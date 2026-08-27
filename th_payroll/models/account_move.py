from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"


    def action_post(self):
        if not self._context.get('account_move_from_srm', False):
            moves_with_payments = self.filtered('payment_id')
            other_moves = self - moves_with_payments
            if other_moves:
                self.env['hr.payslip'].search([('move_id', '=', other_moves.id)]).mapped('payslip_run_id').action_paid()
        res = super(AccountMove, self).action_post()
        return res