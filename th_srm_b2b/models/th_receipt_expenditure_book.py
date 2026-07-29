from odoo import fields, models, api


class ThReceiptExpenditureBook(models.Model):
    _inherit = 'th.receipt.expenditure.book'

    th_student_code = fields.Char(string="Mã sinh viên",related='th_account_move_id.th_student_code',readonly=True)


    @api.model
    def search(self, args, **kwargs):
        # Kiểm tra điều kiện áp dụng domain SRM-B2B
        if self.env.user.has_group('th_srm_b2b.th_srm_b2b_partner_group') and \
                not self.env.user.has_group('th_srm.group_srm_user') and \
                self._context.get('th_is_srm_b2b'):
            # Ép domain chỉ các phiếu thu SRM thuộc đơn hàng mà user được phép
            b2b_domain = [
                ('th_payment_type', '=', 'inbound'),  # Thu nhập SRM
                ('th_account_move_id', '!=', False),
                ('th_account_move_id.invoice_line_ids.sale_line_ids.order_id', '!=', False),
                ('th_account_move_id.invoice_line_ids.sale_line_ids.order_id.th_srm_lead_id', '!=', False),
                ('th_account_move_id.invoice_line_ids.sale_line_ids.order_id.th_srm_lead_id.th_owner_id', '!=', False),
                (
                'th_account_move_id.invoice_line_ids.sale_line_ids.order_id.th_srm_lead_id.th_owner_id.th_user_partner_srm_b2b_ids',
                'in', [self.env.uid]),
            ]
            args = args + b2b_domain

        return super(ThReceiptExpenditureBook, self).search(args, **kwargs)

