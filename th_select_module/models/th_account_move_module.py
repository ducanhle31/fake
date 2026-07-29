from odoo import fields,models, api, _
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = "account.move"

    th_account_move = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],string="Module", default= False)
    is_refund_invoice_date = fields.Date("Ngày hoàn trả")
    is_refund_invoice = fields.Boolean("Hóa đơn đã trả",copy=False)
    th_is_refunded_tuition = fields.Boolean(string="Là hóa đơn đã hoàn tiền", copy=False)
    th_real_revenue = fields.Monetary(string="Số tiền thực thu", copy=False, compute="_compute_th_real_revenue", store=True)
    th_receive_amount = fields.Monetary(string="Số tiền đã nhận", copy=False)
    th_refund_amount = fields.Monetary(string="Số tiền đã hoàn", copy=False)
    th_customer_code_aum = fields.Char(string='Mã khách hàng')
    th_invoice_phone = fields.Char(string="Số điện thoại", related="partner_id.phone")
    th_invoice_phone2 = fields.Char(string="Số điện thoại 2", related="partner_id.th_phone2")
    th_invoice_email = fields.Char(string="Email nhận hóa đơn")
    th_customer_code = fields.Char(string="Mã khách hàng", related="partner_id.th_customer_code")
    th_invoice_birthday = fields.Date(string="Ngày sinh", related="partner_id.th_birthday")
    th_place_of_birth_id = fields.Many2one(string="Nơi sinh", related="partner_id.th_place_of_birth_id")
    th_invoice_type = fields.Selection(
        selection=[
            ("personal_invoice", "Hóa đơn thuộc cá nhân"),
            ("company_invoice", "Hóa đơn thuộc công ty"),
        ],
        string="Loại hóa đơn",
        store=True
    )
    th_personal_cccd = fields.Char(string="Căn cước công dân", help="Trường căn cước công dân của yêu cầu hóa đơn VAT nếu học viên muốn xuất hóa đơn cá nhân")
    th_personal_address = fields.Char(string="Địa chỉ của khách", help="Trường địa chỉ của yêu cầu hóa đơn VAT nếu học viên muốn xuất hóa đơn cá nhân")
    th_company_name = fields.Char(string="Tên công ty", help="Trường tên công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_company_address = fields.Char(string="Địa chỉ công ty", help="Trường tên công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_company_tax = fields.Char(string="Mã thuế công ty", help="Trường mã thuế công ty của yêu cầu hóa đơn VAT nếu khách muốn xuất hóa đơn về công ty/đơn vị công tác")
    th_is_invoice_exported = fields.Boolean(string="Đã xuất hóa đơn", default=False, store=True)

    def th_action_register_receipt_expenditure(self):
        self.ensure_one()
        sale_order_id = self.env['sale.order'].search([('invoice_ids', 'in', self.ids)], limit=1)
        if sale_order_id.th_sale_order == "apm" and sale_order_id.state == "cancel":
            raise UserError(
                _("Đơn hàng đã bị huỷ, bạn vui không lòng không ghi nhận thanh toán cho hoá đơn này."))
        rec =  super().th_action_register_receipt_expenditure()
        # Giữ nguyên hành vi/hộp thoại gốc
        return rec
    # Override hàm compute trạng thái thu chi
    def _compute_th_payment_status(self):
        res = super(AccountMove, self)._compute_th_payment_status()
        for move in self:
            if move.state == 'posted':
                if move.th_receipt_expenditure_book_ids:
                    # Update loại module của hóa đơn vào sổ thu chi đã liên kết
                    move.th_receipt_expenditure_book_ids.update({'th_module': move.th_account_move})
                    # Tính tổng tiền phiếu thu chi đã liên kết và gán giá trị số tiền đã nhận và số tiền đã hoàn
                    total_linked_amount = sum(move.th_receipt_expenditure_book_ids.filtered(
                        lambda line: line.th_link_state == True).mapped('th_amount'))
                    if move.move_type == 'out_invoice':
                        move.th_receive_amount = total_linked_amount
                    elif move.move_type == 'out_refund':
                        move.th_refund_amount = total_linked_amount
        return res

    def _compute_payment_state(self):
        """
        Đánh dấu đơn hàng đã thanh toán
        """
        res = super(AccountMove, self)._compute_payment_state()
        for account_move in self:
            if not isinstance(account_move.id, int):
                continue
            order = self.env['sale.order'].search([('invoice_ids', '=', account_move.id)])
            if order:
                if account_move.th_payment_status in ('paid', 'over_payment'):
                    order.th_complete_payment = True
                else:
                    order.th_complete_payment = False

    @api.depends("amount_residual", "tax_totals")
    def _compute_th_real_revenue(self):
        for rec in self:
            if rec.amount_residual and rec.tax_totals:
                rec.th_real_revenue = rec.tax_totals['amount_total'] - rec.amount_residual
                if rec.reversed_entry_id:
                    rec.th_real_revenue = rec.th_real_revenue * (-1)
            else:
                rec.th_real_revenue = False

    @api.model_create_multi
    def create(self, vals_list):
        # for vals in vals_list:
        #     if not vals.get('th_customer_code_aum'):
        #         vals['th_customer_code_aum'] = self.env['res.partner'].browse(vals.get('partner_id')).th_customer_code
        return super(AccountMove, self).create(vals_list)


class AccountPayment(models.Model):
    _inherit = "account.payment"

    th_account_pay = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],string="Module", default= False)
    th_customer_code_aum = fields.Char(string='Mã khách hàng')
    th_receipt_number = fields.Char(string="Số phiếu thu/chi")

    @api.model
    def create(self, vals):
        if not vals.get('th_customer_code_aum'):
            vals['th_customer_code_aum'] = self.env['res.partner'].search([('id', '=', vals.get('partner_id'))]).th_customer_code
        return super(AccountPayment, self).create(vals)
