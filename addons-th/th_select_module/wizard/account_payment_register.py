from odoo import fields, models, api


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    # Đã ngừng sử dụng và ẩn button (chuyển qua dùng STC)
    # def action_create_payments(self):
    #     res = super(AccountPaymentRegister, self).action_create_payments()
    #     if self._context.get('active_id'):
    #         move_id = self.env['account.move'].browse(self._context.get('active_id'))
    #         account_payment_id = self.env['account.payment'].search([], limit=1) if move_id else False
    #         if move_id and account_payment_id:
    #             account_payment_id.th_account_pay = move_id.th_account_move
    #         if move_id.move_type == 'out_invoice':
    #             move_id.th_receive_amount += self.amount
    #         if move_id.move_type == 'out_refund':
    #             move_id.th_refund_amount += self.amount
    #         # if move_id.move_type == 'in_invoice':
    #         #     move_id.th_refund_amount += self.amount
    #         #     if move_id.th_crm_lead_id and move_id.th_crm_lead_id.th_auto_next_level():
    #         #         move_id.th_crm_lead_id.stage_id = move_id.th_crm_lead_id.th_auto_next_level().th_crm_level.id
    #     return res
