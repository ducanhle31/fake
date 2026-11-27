from odoo import fields, models, api


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    # Đã ngừng sử dụng và ẩn button (chuyển qua dùng STC)
    # def action_create_payments(self):
    #     res = super(AccountPaymentRegister, self).action_create_payments()
    #     if self._context.get('active_id'):
    #         move_id = self.env['account.move'].browse(self._context.get('active_id'))
    #         if move_id.th_account_move == 'crm' or move_id.th_crm_lead_id:
    #             if move_id.payment_state == 'in_payment':
    #                 move_id.payment_state = 'paid'
    #             if move_id.th_crm_lead_id.th_auto_next_level():
    #                 move_id.th_crm_lead_id.stage_id = move_id.th_crm_lead_id.th_auto_next_level().th_crm_level.id
    #             if move_id.reversed_entry_id and move_id.th_crm_lead_id:
    #                 sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', move_id.ids)], limit=1)
    #                 for rec in sale_order_id.invoice_ids:
    #                     if not rec.reversed_entry_id:
    #                         rec.is_refund_invoice = True
    #                     else:
    #                         rec.is_refund_invoice_date = fields.Date.today()
    #                 sale_order_id.opportunity_id.th_is_refunded_tuition = True
    #                 sale_order_id.th_is_refund_tuition = False
    #                 if sale_order_id.opportunity_id and sale_order_id.opportunity_id.th_auto_next_level():
    #                     sale_order_id.opportunity_id.stage_id = sale_order_id.opportunity_id.th_auto_next_level().th_crm_level.id
    #                 move_id.th_is_refunded_tuition = True
    #                 move_id.th_crm_lead_id.th_is_refunded_tuition = True
    #                 msg = ("Đơn hàng cơ hội đã được hoàn học phí")
    #                 move_id.th_crm_lead_id.message_post(body=msg)
    #     return res
