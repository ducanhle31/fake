from odoo import fields, models, api


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    # Đã ngừng sử dụng và ẩn button (chuyển qua dùng STC)
    # def action_create_payments(self):
    #     res = super(AccountPaymentRegister, self).action_create_payments()
    #     account_move = self.env['account.move'].browse(self._context.get('active_id'))
    #     sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', account_move.ids)], limit=1)
    #     if account_move.th_account_move == 'srm' or account_move.th_srm_lead_id:
    #         if account_move.payment_state == 'in_payment':
    #             account_move.payment_state = 'paid'
    #         if account_move.tuition_period_id:
    #             if account_move.payment_state == 'paid':
    #                 account_move.tuition_period_id.th_student_ids.th_fee_status = 'done'
    #         if account_move.reversed_entry_id and sale_order_id.tuition_ticket_id:
    #             sale_order_id.th_refunded_invoice_srm = True
    #             for rec in sale_order_id.invoice_ids:
    #                 if not rec.reversed_entry_id:
    #                     rec.is_refund_invoice = True
    #                 else:
    #                     continue
    #             sale_order_id.th_refund_invoice_srm = False
    #     return res
