from odoo import models, fields, api


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    th_payment_date = fields.Date(string="Ngày hoàn tất thanh toán", readonly=True, compute="_compute_payment_date", store=True)
    th_last_payment_date = fields.Date(
        string='Ngày thanh toán mới nhất',
        compute='_compute_th_last_payment_date', store=True)

    @api.depends('invoice_ids.th_receipt_expenditure_book_ids.th_accounting_date')
    def _compute_th_last_payment_date(self):
        for order in self:
            # Lấy tất cả sổ thu chi từ các hóa đơn của đơn hàng
            all_books = order.invoice_ids.mapped('th_receipt_expenditure_book_ids')
            if all_books:
                # Lấy ngày lớn nhất
                order.th_last_payment_date = max(all_books.mapped('th_accounting_date'))
            else:
                order.th_last_payment_date = False

    @api.depends('invoice_ids.payment_state', 'invoice_ids.invoice_date_due')
    def _compute_payment_date(self):
        for order in self:
            if order.invoice_ids and len(order.invoice_ids) == 1:
                if order.invoice_ids.move_type == 'out_invoice' and order.invoice_ids.invoice_date_due:
                    order.th_payment_date = order.invoice_ids.invoice_date_due
                else:
                    order.th_payment_date = False
            else:
                order.th_payment_date = False

    def action_view_invoice_b2b(self):
        invoices = self.mapped('invoice_ids')
        action = self.env["ir.actions.actions"]._for_xml_id("th_srm_b2b.action_move_out_invoice_type_srm_b2b")
        action['domain'] = [('id', 'in', invoices.ids)]
        action['context'] = {
            'create': 0,
            'edit': 0,
            'delete': 0,
            'th_is_srm_b2b': True,
        }
        return action

    @api.model
    def search(self, args, **kwargs):
        if self.env.user.has_group('th_srm_b2b.th_srm_b2b_partner_group') and \
                not self.env.user.has_group('th_srm.group_srm_user') and self._context.get('th_is_srm_b2b'):
            args = args + [
                ('th_srm_lead_id.th_owner_id.th_user_partner_srm_b2b_ids', 'in', [self.env.uid])
            ]
        return super().search(args, **kwargs)
