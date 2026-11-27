from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from uuid import uuid4

READONLY_FIELD_STATES = {
    state: [('readonly', True)]
    for state in {'sale', 'done', 'cancel'}
}
LOCKED_FIELD_STATES = {
    state: [('readonly', True)]
    for state in {'done', 'cancel'}
}


class SaleModule(models.Model):
    _inherit = "sale.order"

    th_sale_order = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')], default=False)
    th_apm_id = fields.Many2one()
    opportunity_id = fields.Many2one()
    th_srm_lead_id = fields.Many2one()
    th_paid_order = fields.Boolean('Đơn hàng đã thanh toán', compute="_compute_th_paid_order", store=True, compute_sudo=True)
    th_paid_order_compute = fields.Boolean(compute="_compute_th_paid_order", compute_sudo=True)
    th_no_cancel_order = fields.Boolean(compute="_compute_th_paid_order", compute_sudo=True)
    th_need_refund = fields.Boolean(compute="_compute_th_paid_order", string="Có thể hoàn tiền", store=True, compute_sudo=True)
    th_domain = fields.Char(default='[]')
    th_total_received = fields.Monetary(string='Số tiền thừa', compute='_compute_th_total_received')
    th_total_received_excessive = fields.Monetary(string='Số tiền thực thu', compute='_compute_th_total_received')
    th_total_refund_excessive = fields.Monetary(string='Số tiền đã hoàn', compute='_compute_th_total_received')
    th_total_missing = fields.Monetary(string='Số tiền thiếu', compute='_compute_th_total_received')
    th_compare_total = fields.Monetary(string='Tiền nhận vs tiền hoàn',compute='_compute_th_total_received')
    th_status_refund = fields.Selection(selection=[('ex_money', 'Hoàn tiền 1 phần'), ('all_money', 'Hoàn tiền toàn bộ'),
                                                   ('need_refund', 'Cần hoàn tiền')], default=False,
                                        compute='_compute_th_total_received')
    partner_id = fields.Many2one(comodel_name='res.partner',
                                 string="Customer",
                                 required=True, readonly=False, change_default=True, index=True,
                                 tracking=1,
                                 states=READONLY_FIELD_STATES,
                                 domain="[('type', '!=', 'private'), ('company_id', 'in', (False, company_id))]")
    pricelist_id = fields.Many2one(comodel_name='product.pricelist',
                                   string="Pricelist",
                                   compute='_compute_pricelist_id',
                                   store=True, readonly=False, precompute=True, check_company=True, required=True,
                                   # Unrequired company
                                   states=READONLY_FIELD_STATES,
                                   tracking=1,
                                   domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
                                   help="If you change the pricelist, only newly added lines will be affected.")
    state = fields.Selection(selection=[('draft', "Nháp"),
                                        ('sent', "Báo giá đã gửi"),
                                        ('sale', "Đơn bán hàng"),
                                        ('done', "Đã khóa"),
                                        ('cancel', "Đã hủy")],
                             string="Status",
                             readonly=True, copy=False, index=True,
                             tracking=3,
                             default='draft')
    order_line = fields.One2many(comodel_name='sale.order.line',
                                 inverse_name='order_id',
                                 string="Order Lines",
                                 states=LOCKED_FIELD_STATES,
                                 copy=True, auto_join=True)
    th_customer_phone = fields.Char(string="Số điện thoại", related="partner_id.phone")
    th_customer_email = fields.Char(string="Email", related="partner_id.email")
    th_customer_birthday = fields.Date(string="Ngày sinh", related="partner_id.th_birthday")
    th_customer_code = fields.Char(string="Mã khách hàng", related='partner_id.th_customer_code')
    th_customer_code_aum = fields.Char(string='Mã khách hàng')
    th_complete_payment = fields.Boolean('Hoàn thành thanh toán')
    th_tuition_completion_date_srm = fields.Date()
    th_payment_invoice_status = fields.Selection(string='Trạng thái thanh toán',
                                                 related="invoice_ids.th_payment_status",
                                                 store=True)
    th_final_payment_date = fields.Date(string='Ngày thanh toán hóa đơn',
                                        related='invoice_ids.th_final_payment_date',
                                        store=True)

    th_reference_invoice = fields.Char(string="Mã tham chiếu hóa đơn", copy=False, readonly=True,
                                       related='invoice_ids.th_reference_invoice')
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.model_create_multi
    def create(self, values_list):
        for values in values_list:
            if not values.get('th_uuid'):
                values['th_uuid'] = str(uuid4())
        return super().create(values_list)

    @api.depends('invoice_ids')
    def _compute_th_paid_order(self):
        for rec in self:
            rec.th_paid_order = False
            rec.th_paid_order_compute = False
            rec.th_no_cancel_order = False
            rec.th_need_refund = False
            if rec.invoice_ids and rec.invoice_status == 'invoiced' and not rec.invoice_ids.filtered(
                    lambda d: d.th_payment_status not in ('paid', 'over_payment')):
                rec.th_paid_order = True
                rec.th_paid_order_compute = True
            if rec.invoice_ids and rec.invoice_ids.filtered(lambda d: d.th_payment_status != 'not_paid'):
                rec.th_need_refund = True
            if any(rec.invoice_ids.filtered(lambda d: d.th_payment_status in ['partial', 'paid', 'over_payment'])):
                rec.th_no_cancel_order = True

    def write(self, values):
        if not values.get('th_customer_code_aum'):
            for record in self:
                if record.partner_id:
                    values['th_customer_code_aum'] = record.partner_id.th_customer_code
        res = super(SaleModule, self).write(values)
        return res

    def action_confirm(self):
        res = super().action_confirm()
        invoices_to_post = self.env['account.move']
        for rec in self:
            if rec.th_sale_order != 'crm':
                if rec.th_sale_order == 'srm':
                    invoice = rec.sudo().with_context(account_move_from_srm=True,
                                                      sale_order_id=rec.id)._create_invoices(rec)
                    invoices_to_post += invoice
                else:
                    invoice_other = rec.sudo()._create_invoices(rec)
        # Nếu là hóa đơn SRM thì gọi hàm action_post cho các hóa đơn trong 1 queue 1 lần thay vì 1 hóa đơn 1 lần
        if invoices_to_post:
            invoices_to_post.sudo().action_post()
        return res

    @api.depends('invoice_ids')
    def _compute_th_total_received(self):
        for rec in self:
            invoices = rec.sudo().invoice_ids
            if not invoices and rec.th_sale_order == 'srm':
                invoices = self.env['account.move'].sudo().search([('invoice_line_ids.sale_line_ids.order_id', '=', rec.id)], limit=1)
            rec.th_total_received = 0
            rec.th_total_missing = 0
            rec.th_total_received_excessive = 0
            rec.th_total_refund_excessive = 0
            rec.th_compare_total = 0
            rec.th_status_refund = False
            if invoices:
                rec.th_total_received = sum(invoices.mapped('th_receive_amount')) - sum(rec.mapped('amount_total'))
                rec.th_total_received = 0 if rec.th_total_received < 0 else rec.th_total_received
                rec.th_total_missing = sum(rec.mapped('amount_total')) - sum(invoices.mapped('th_receive_amount'))
                if rec.th_total_missing < 0:
                    rec.th_total_missing = 0
                rec.th_total_received_excessive = (sum(invoices.mapped('th_receive_amount')))
                rec.th_total_refund_excessive = (sum(invoices.mapped('th_refund_amount')))
                if rec.th_total_refund_excessive:
                    rec.th_compare_total = rec.th_total_received_excessive - rec.th_total_refund_excessive
                    if rec.th_compare_total > 0:
                        rec.th_status_refund = 'ex_money'
                    elif rec.th_compare_total == 0:
                        rec.th_status_refund = 'all_money'
                for res in invoices:
                    if res.move_type == 'out_refund' and res.th_payment_status in ['not_paid']:
                        rec.th_status_refund = 'need_refund'
                        break

    def th_create_a_invoice(self):
        if self.filtered(lambda d: not d.order_line):
            raise ValidationError(_("Tồn tại đơn hàng chưa có sản phẩm. Vui lòng kiểm tra lại"))
        for rec in self:
            rec.action_confirm()
            invoice = rec._create_invoices(rec)
            if rec.th_apm_id:
                invoice.th_account_move = 'apm'
            if rec.opportunity_id:
                invoice.th_account_move = 'crm'
            # if rec.tuition_ticket_id:
            #     invoice.th_account_move = 'srm'
            invoice.action_post()

    def action_view_invoice_new(self):
        action = super().action_view_invoice()
        return action

    def action_show_th_create_out_refund_invoice_popup(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_select_module.th_create_out_refund_invoice_action")
        action['context'] = {'default_order_id': self.id}
        return action
