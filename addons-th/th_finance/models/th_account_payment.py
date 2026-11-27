# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import date, datetime, timedelta
from odoo.exceptions import UserError, ValidationError, except_orm


class ThAccountPayment(models.Model):
    _name = 'th.account.payment'
    _description = 'Thu chi theo hoá đơn'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'th_payment_date desc, id desc'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên phiếu vừa tạo đã bị trùng, vui lòng đổi tên khác!')
    ]

    name = fields.Char(string='Tên phiếu',
                       default='Mới',
                       copy=False,
                       required=True)
    th_payment_type = fields.Selection([('customer_payment', 'Hóa đơn khách hàng'),
                                        ('vendor_payment', 'Hóa đơn nhà cung cấp')],
                                       string='Loại phiếu thu/chi',
                                       required=True)
    th_payment_date = fields.Date(string='Ngày hạch toán',
                                  required=True,
                                  default=date.today())
    th_bill_date = fields.Date(string='Ngày chứng từ',
                               required=True,
                               default=date.today())
    th_partner_id = fields.Many2one('res.partner',
                                    string='Khách hàng')
    th_journal_id = fields.Many2one('account.journal',
                                    required=True,
                                    string='Sổ nhật ký')
    th_description = fields.Text(string='Diễn giải',
                                 required=True)
    th_receiver = fields.Char(string='Người nhận')
    th_payer = fields.Char(string='Người nộp')
    th_rec_partner_bank_id = fields.Many2one('res.partner.bank',
                                             string='Tài khoản nhận',
                                             domain="[('partner_id', '=', th_partner_id)]")
    th_pay_partner_bank_id = fields.Many2one('res.partner.bank',
                                             string='Tài khoản chi',
                                             domain="[('partner_id', '=', th_company_id)]")
    th_currency_id = fields.Many2one('res.currency',
                                     required=True,
                                     string='Tiền tệ',
                                     default=lambda self: self.env.company.currency_id)
    th_rate = fields.Float(string='Tỷ giá',
                           required=True)
    th_state = fields.Selection([('draft', 'Dự thảo'),
                                 ('posted', 'Đã vào sổ')],
                                string='Trạng thái',
                                default='draft',
                                required=True,
                                tracking=True)
    th_company_id = fields.Many2one('res.company',
                                    required=True,
                                    default=lambda self: self.env.company.id,
                                    string='Công ty')
    th_move_ids = fields.One2many('account.move',
                                  'th_account_payment_id',
                                  string='Bút toán')
    th_payment_ids = fields.One2many('account.payment',
                                     'th_account_payment_id',
                                     string='Thanh toán')
    th_payment_count = fields.Integer(string='Bộ đếm thanh toán',
                                      compute='th_get_payment_ids')
    th_payment_line_ids = fields.One2many('th.account.payment.line',
                                          'th_account_payment_id',
                                          string='Chi tiết thanh toán')
    th_payment_method_line_id = fields.Many2one('account.payment.method.line',
                                                default=lambda self: self.env['account.payment.method.line'].search(
                                                    [('code', '=', 'manual')], limit=1))
    th_currency_company_id = fields.Many2one('res.currency',
                                             default=23,
                                             readonly=True)
    th_check_company_currency = fields.Boolean(string='Kiểm tra loại tiền tệ',
                                               compute='_compute_invisible_rate')
    th_total_amount_received = fields.Float(string='Tổng thu')
    th_unreconcile_amount = fields.Float(string='Tổng chưa đối soát',
                                         compute='_cost_total',
                                         store=True)
    th_allocation_type = fields.Selection([('auto', 'Tự động'),
                                           ('manual', 'Thủ công')],
                                          string='Loại phân bổ',
                                          default='auto',
                                          required=True)
    th_check_is_bank = fields.Boolean(string='Check là ngân hàng')
    th_analytic_account_id = fields.Many2one('account.analytic.account',
                                             string='Bộ phận chịu chi phí')
    active = fields.Boolean('Active', default=True, tracking=True)

    @api.depends('th_payment_ids')
    def th_get_payment_ids(self):
        for record in self:
            record.th_payment_count = len(record.th_payment_ids)

    @api.onchange('th_currency_id')
    def _onchange_rate(self):
        for record in self:
            if record.th_currency_id:
                record.th_rate = record.th_currency_id.rate
            if record.th_partner_id.property_purchase_currency_id:
                if record.th_currency_id.id != record.th_partner_id.property_purchase_currency_id.id and record.th_currency_id.id != False:
                    raise UserError('Tiền tệ được chọn không đúng với tiền tệ mặc định của nhà cung cấp.')

    @api.onchange('th_partner_id')
    def _onchange_currency(self):
        for record in self:
            if record.th_partner_id.property_purchase_currency_id:
                record.th_currency_id = record.th_partner_id.property_purchase_currency_id.id
                record.th_rate = record.th_currency_id.rate

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('thaps') or ('Mới')
            if vals['th_payment_type'] == 'customer_payment':
                type = 'TTTHD'
            elif vals['th_payment_type'] == 'vendor_payment':
                type = 'CTTHD'
            vals['name'] = f'{type}{vals["name"]}'
            res = super(ThAccountPayment, self).create(vals)
        return res

    def action_post(self):
        self.ensure_one()
        if self.th_state != 'draft':
            return
        if self.th_payment_type == 'vendor_payment':
            for record in self:
                # Check khóa kỳ kế toán
                if record.th_company_id.fiscalyear_lock_date:
                    if record.th_payment_date <= record.th_company_id.fiscalyear_lock_date:
                        raise UserError(
                            f'Đã khoá kỳ kế toán từ ngày {record.th_company_id.fiscalyear_lock_date.strftime("%d/%m/%Y")}, bạn không thể vào sổ bút toán trước ngày khoá.')
                if not record.th_pay_partner_bank_id and record.th_journal_id.type == 'bank':
                    raise UserError('Bạn chưa chọn tài khoản ngân hàng, vui lòng kiểm tra lại.')
                if not record.th_payment_line_ids:
                    raise UserError('Không có hoá đơn nào để thanh toán cho đối tác này, vui lòng không vào sổ.')
                flag = True
                am_id = []
                for line in record.th_payment_line_ids:
                    if line.th_is_pay:
                        am_id.append(line.th_account_move_id.id)
                        flag = False
                if flag:
                    raise UserError('Chưa có hóa đơn nào được chọn để thanh toán.')
                lines = record.env['account.move'].search([('id', 'in', am_id)]).line_ids
                available_lines = record.env['account.move.line']
                for line in lines:
                    if line.account_type not in ('asset_receivable', 'liability_payable'):
                        continue
                    if line.currency_id:
                        if line.currency_id.is_zero(line.amount_residual_currency):
                            continue
                    else:
                        if line.company_currency_id.is_zero(line.amount_residual):
                            continue
                    available_lines |= line
                payment_vals = {
                    'date': record.th_payment_date,
                    'amount': record.th_total_amount_received,
                    'payment_type': 'outbound',
                    'partner_type': 'supplier',
                    'ref': record.name,
                    'journal_id': record.th_journal_id.id,
                    'currency_id': record.th_currency_id.id,
                    'partner_id': record.th_partner_id.id,
                    'partner_bank_id': record.th_pay_partner_bank_id.id,
                    'payment_method_line_id': record.th_payment_method_line_id.id,
                    'destination_account_id': available_lines[0].account_id.id,
                    'write_off_line_vals': [],
                    'invoice_date': record.th_bill_date,
                }
                first_batch_result = []
                first_batch_result.append(available_lines)
                vals = {
                    'partner_id': record.th_partner_id.id,
                    'account_id': available_lines[0].account_id.id,
                    'currency_id': record.th_currency_id.id,
                    'partner_bank_id': record.th_pay_partner_bank_id.id,
                    'partner_type': 'supplier',
                    'payment_type': 'outbound',
                }
                first_batch_result.append({
                    'payment_vals': vals,
                })
                to_process = []
                to_process.append({
                    'create_vals': payment_vals,
                    'to_reconcile': first_batch_result[0],
                    'batch': first_batch_result,
                })
                edit_mode = False
                account_payment_register = record.env['account.payment.register']
                payments = account_payment_register._init_payments(to_process, edit_mode=edit_mode)
                payments.write({'th_account_payment_id': record.id,
                                'partner_bank_id': record.th_pay_partner_bank_id.id})
                payments.line_ids[0].write({'account_id': record.th_journal_id.default_account_id.id})
                account_payment_register._post_payments(to_process, edit_mode=edit_mode)
                domain = [
                    ('parent_state', '=', 'posted'),
                    ('account_type', 'in', ('asset_receivable', 'liability_payable')),
                    ('reconciled', '=', False),
                ]
                for vals in to_process:
                    payment_lines = vals['payment'].line_ids.filtered_domain(domain)
                    lines = vals['to_reconcile']
                    for account in payment_lines.account_id:
                        (payment_lines + lines).filtered_domain(
                            [('account_id', '=', account.id), ('reconciled', '=', False)]).reconcile()
                payments.line_ids[0].write({'th_contra_account_id': payments.line_ids[1].account_id.id})
                payments.line_ids[1].write({'th_contra_account_id': payments.line_ids[0].account_id.id})
                record.write({'th_state': 'posted'})
            return True
        elif self.th_payment_type == 'customer_payment':
            for record in self:
                # Check khóa kỳ kế toán
                if record.th_company_id.fiscalyear_lock_date:
                    if record.th_payment_date <= record.th_company_id.fiscalyear_lock_date:
                        raise UserError(
                            f'Đã khoá kỳ kế toán từ ngày {record.th_company_id.fiscalyear_lock_date.strftime("%d/%m/%Y")}, bạn không thể vào sổ bút toán trước ngày khoá.')
                if not record.th_rec_partner_bank_id and record.th_journal_id.type == 'bank':
                    raise UserError('Bạn chưa chọn tài khoản ngân hàng, vui lòng kiểm tra lại.')
                if not record.th_payment_line_ids:
                    raise UserError('Không có hoá đơn nào để thanh toán cho đối tác này, vui lòng không vào sổ.')
                flag = True
                am_id = []
                for line in record.th_payment_line_ids:
                    if line.th_is_pay:
                        am_id.append(line.th_account_move_id.id)
                        flag = False
                if flag:
                    raise UserError('Chưa có hóa đơn nào được chọn để thanh toán.')
                lines = record.env['account.move'].search([('id', 'in', am_id)]).line_ids
                available_lines = record.env['account.move.line']
                for line in lines:
                    if line.account_type not in ('asset_receivable', 'liability_payable'):
                        continue
                    if line.currency_id:
                        if line.currency_id.is_zero(line.amount_residual_currency):
                            continue
                    else:
                        if line.company_currency_id.is_zero(line.amount_residual):
                            continue
                    available_lines |= line
                payment_vals = {
                    'date': record.th_payment_date,
                    'amount': record.th_total_amount_received,
                    'payment_type': 'inbound',
                    'partner_type': 'customer',
                    'ref': record.name,
                    'journal_id': record.th_journal_id.id,
                    'currency_id': record.th_currency_id.id,
                    'partner_id': record.th_partner_id.id,
                    'partner_bank_id': record.th_pay_partner_bank_id.id,
                    'payment_method_line_id': record.th_payment_method_line_id.id,
                    'destination_account_id': available_lines[0].account_id.id,
                    'write_off_line_vals': [],
                    'invoice_date': record.th_bill_date,
                }
                first_batch_result = []
                first_batch_result.append(available_lines)
                vals = {
                    'partner_id': record.th_partner_id.id,
                    'account_id': available_lines[0].account_id.id,
                    'currency_id': record.th_currency_id.id,
                    'partner_bank_id': record.th_pay_partner_bank_id.id,
                    'partner_type': 'customer',
                    'payment_type': 'inbound',
                }
                first_batch_result.append({
                    'payment_vals': vals,
                })
                to_process = []
                to_process.append({
                    'create_vals': payment_vals,
                    'to_reconcile': first_batch_result[0],
                    'batch': first_batch_result,
                })
                edit_mode = False
                account_payment_register = record.env['account.payment.register']
                payments = account_payment_register._init_payments(to_process, edit_mode=edit_mode)
                payments.write({'th_account_payment_id': record.id,
                                'partner_bank_id': record.th_rec_partner_bank_id.id})
                payments.line_ids[0].write({'account_id': record.th_journal_id.default_account_id.id})
                account_payment_register._post_payments(to_process, edit_mode=edit_mode)
                domain = [
                    ('parent_state', '=', 'posted'),
                    ('account_type', 'in', ('asset_receivable', 'liability_payable')),
                    ('reconciled', '=', False),
                ]
                for vals in to_process:
                    payment_lines = vals['payment'].line_ids.filtered_domain(domain)
                    lines = vals['to_reconcile']
                    for account in payment_lines.account_id:
                        (payment_lines + lines).filtered_domain(
                            [('account_id', '=', account.id), ('reconciled', '=', False)]).reconcile()
                payments.line_ids[0].write({'th_contra_account_id': payments.line_ids[1].account_id.id,
                                            'th_analytic_account_id': record.th_analytic_account_id.id})
                payments.line_ids[1].write({'th_contra_account_id': payments.line_ids[0].account_id.id,
                                            'th_analytic_account_id': record.th_analytic_account_id.id})
                record.write({'th_state': 'posted'})
            return True
        else:
            raise UserError('Không tìm thấy loại phiếu.')

    def action_draft(self):
        self.ensure_one()
        if self.th_state != 'posted':
            return
        else:
            if self.th_company_id.fiscalyear_lock_date:
                if self.th_payment_type in ('vendor_payment',
                                            'customer_payment') and self.th_payment_date <= self.th_company_id.fiscalyear_lock_date:
                    raise UserError(
                        f'Đã khoá kỳ kế toán từ ngày {self.th_company_id.fiscalyear_lock_date.strftime("%d/%m/%Y")}, bạn không thể đưa về dự thảo bút toán trước ngày khoá')
            self.write({'th_state': 'draft'})
            self.th_payment_ids.action_draft()
            self.th_payment_ids.unlink()
            return True

    def action_view_account_payment(self):
        view_form_id = self.env.ref('account.view_account_payment_form').id
        if self.th_payment_count == 1:
            return {
                'name': 'Thanh toán',
                'type': 'ir.actions.act_window',
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'account.payment',
                'view_id': view_form_id,
                'res_id': self.th_payment_ids.id,
                'target': 'self',
            }

    @api.onchange('th_journal_id')
    def _onchange_invisible_rec_partner_bank_id(self):
        for record in self:
            if record.th_journal_id.type == "cash":
                record.th_check_is_bank = False
            else:
                record.th_check_is_bank = True
            if record.th_payment_type == 'customer_payment' and record.th_journal_id.bank_account_id:
                record.th_rec_partner_bank_id = record.th_journal_id.bank_account_id.id
            elif record.th_payment_type == 'vendor_payment' and record.th_journal_id.bank_account_id:
                record.th_pay_partner_bank_id = record.th_journal_id.bank_account_id.id

    # Phân bổ chi phí thu/chi theo hóa đơn
    @api.onchange('th_allocation_type', 'th_partner_id', 'th_total_amount_received', 'th_currency_id', 'th_rate')
    def _onchange_allocation(self):
        for record in self:
            if record.th_payment_type == "vendor_payment" and record.th_allocation_type and record.th_partner_id:
                if record.th_total_amount_received > 0:
                    account_move = self.env['account.move'].search(
                        [('partner_id', '=', record.th_partner_id.id),
                         ('state', '=', 'posted'),
                         ('amount_residual', '>', 0),
                         ('move_type', '=', 'in_invoice'),
                         ('company_id', '=', self.env.company.id)],
                        order='invoice_date asc, id asc')
                    if account_move:
                        lines = []
                        total_amount_received = record.th_total_amount_received
                        if record.th_allocation_type == 'auto':
                            for am in account_move:
                                if record.th_currency_id.id == record.th_partner_id.property_purchase_currency_id.id and not record.th_currency_id.id == am.currency_id.id:
                                    raise UserError(
                                        f'Loại tiền tệ mặc định của nhà cung cấp là {record.th_currency_id.name}, trên một số hóa đơn công nợ chờ trả của nhà cung cấp này loại tiền tệ đang là {am.currency_id.name}.')
                                if total_amount_received > 0:
                                    total_amount_received = total_amount_received - am.amount_residual
                                    if total_amount_received <= 0:
                                        lag = False
                                    else:
                                        lag = True
                                    lines.append((0, 0, {
                                        'th_date': am.invoice_date,
                                        'th_account_move_id': am.id,
                                        'th_name': am.name,
                                        'th_allocation_type': record.th_allocation_type,
                                        'th_amount_total': am.amount_total,
                                        'th_amount_residual': am.amount_residual,
                                        'th_is_pay': True,
                                        'th_amount_currency': (am.amount_residual) if lag else ((am.amount_residual) + total_amount_received),
                                        'th_amount': am.amount_residual if lag else (am.amount_residual) + total_amount_received,
                                        'th_payment_term_id': am.invoice_payment_term_id.id,
                                        'th_date_due': am.invoice_date_due,
                                        'th_account_id': am.partner_id.property_account_payable_id.id,
                                    }))
                        elif record.th_allocation_type == 'manual':
                            for am in account_move:
                                if record.th_currency_id.id == record.th_partner_id.property_purchase_currency_id.id and not record.th_currency_id.id == am.currency_id.id:
                                    raise UserError(
                                        f'Loại tiền tệ mặc định của nhà cung cấp là {record.th_currency_id.name}, trên một số hóa đơn công nợ chờ trả của nhà cung cấp này loại tiền tệ đang là {am.currency_id.name}.')
                                lines.append((0, 0, {
                                    'th_date': am.invoice_date,
                                    'th_account_move_id': am.id,
                                    'th_name': am.name,
                                    'th_allocation_type': record.th_allocation_type,
                                    'th_amount_total': am.amount_total,
                                    'th_amount_residual': am.amount_residual,
                                    'th_is_pay': False,
                                    'th_payment_term_id': am.invoice_payment_term_id.id,
                                    'th_date_due': am.invoice_date_due,
                                    'th_account_id': am.partner_id.property_account_payable_id.id,
                                }))
                        record.th_payment_line_ids = False
                        record.th_payment_line_ids = lines
                    else:
                        record.th_payment_line_ids = False
                else:
                    record.th_payment_line_ids = False
            elif record.th_payment_type == "customer_payment" and record.th_allocation_type and record.th_partner_id:
                if record.th_total_amount_received > 0:
                    account_move = self.env['account.move'].search(
                        [('partner_id', '=', record.th_partner_id.id),
                         ('state', '=', 'posted'),
                         ('amount_residual', '>', 0),
                         ('move_type', '=', 'out_invoice'),
                         ('company_id', '=', self.env.company.id)],
                        order='invoice_date asc, id asc')
                    if account_move:
                        lines = []
                        total_amount_received = record.th_total_amount_received
                        if record.th_allocation_type == 'auto':
                            for am in account_move:
                                if not record.th_currency_id.id == am.currency_id.id:
                                    raise UserError(
                                        f'Loại tiền tệ mặc định của khách hàng là {record.th_currency_id.name}, trên một số hóa đơn công nợ chưa thu của khách hàng này loại tiền tệ đang là {am.currency_id.name}.')
                                if total_amount_received > 0:
                                    total_amount_received = total_amount_received - am.amount_residual
                                    if total_amount_received <= 0:
                                        lag = False
                                    else:
                                        lag = True
                                    lines.append((0, 0, {
                                        'th_date': am.invoice_date,
                                        'th_account_move_id': am.id,
                                        'th_name': am.name,
                                        'th_allocation_type': record.th_allocation_type,
                                        'th_amount_total': am.amount_total,
                                        'th_amount_residual': am.amount_residual,
                                        'th_is_pay': True,
                                        'th_amount_currency': (am.amount_residual) if lag else ((am.amount_residual) + total_amount_received),
                                        'th_amount': am.amount_residual if lag else (am.amount_residual) + total_amount_received,
                                        'th_payment_term_id': am.invoice_payment_term_id.id,
                                        'th_date_due': am.invoice_date_due,
                                        'th_account_id': am.partner_id.property_account_receivable_id.id,
                                    }))
                        elif record.th_allocation_type == 'manual':
                            for am in account_move:
                                if not record.th_currency_id.id == am.currency_id.id:
                                    raise UserError(
                                        f'Loại tiền mặc định của khách hàng là {record.th_currency_id.name}, trên một số hóa đơn công nợ chưa thu của khách hàng này loại tiền tệ đang là {am.currency_id.name}.')
                                lines.append((0, 0, {
                                    'th_date': am.invoice_date,
                                    'th_account_move_id': am.id,
                                    'th_name': am.name,
                                    'th_allocation_type': record.th_allocation_type,
                                    'th_amount_total': am.amount_total,
                                    'th_amount_residual': am.amount_residual,
                                    'th_is_pay': False,
                                    'th_payment_term_id': am.invoice_payment_term_id.id,
                                    'th_date_due': am.invoice_date_due,
                                    'th_account_id': am.partner_id.property_account_receivable_id.id,
                                }))
                        record.th_payment_line_ids = False
                        record.th_payment_line_ids = lines
                    else:
                        record.th_payment_line_ids = False
                else:
                    record.th_payment_line_ids = False

    # Tính tổng chưa đối soát
    @api.depends('th_payment_line_ids')
    def _cost_total(self):
        for record in self:
            total = 0
            save_rate = record.th_rate
            record.th_rate = 1
            total_amount_received = record.th_total_amount_received * record.th_rate
            unreconcile_amount = record.th_unreconcile_amount * record.th_rate
            for line in record.th_payment_line_ids:
                if line.th_is_pay:
                    if line.th_amount_currency > 0:
                        total_amount_received = total_amount_received - (line.th_amount_currency * record.th_rate)
                        if total_amount_received >= 0:
                            line.write({'th_amount': line.th_amount_currency * record.th_rate})
                            total += line.th_amount_currency * record.th_rate
                        elif total_amount_received < 0:
                            line.write({'th_amount': line.th_amount_currency + total_amount_received})
                            total += line.th_amount_currency + total_amount_received
                            line.write({'th_amount_currency': (
                                                                      line.th_amount_currency + total_amount_received) / record.th_rate})
                            total_amount_received = 0
                    else:
                        unreconcile_amount = unreconcile_amount - line.th_amount_residual
                        if unreconcile_amount > 0:
                            line.write({'th_amount_currency': line.th_amount_residual / record.th_rate})
                            line.write({'th_amount': line.th_amount_residual})
                            total += line.th_amount_residual
                        elif unreconcile_amount < 0:
                            line.write(
                                {'th_amount_currency': (line.th_amount_residual + unreconcile_amount) / record.th_rate})
                            line.write({'th_amount': line.th_amount_residual + unreconcile_amount})
                            total += line.th_amount_residual + unreconcile_amount
                            unreconcile_amount = 0
                        elif unreconcile_amount == 0:
                            line.write(
                                {'th_amount_currency': (line.th_amount_residual + unreconcile_amount) / record.th_rate})
                            line.write({'th_amount': line.th_amount_residual + unreconcile_amount})
                            total += line.th_amount_residual + unreconcile_amount
                            unreconcile_amount = 0
                # else:
                #     line.write({'th_amount_currency': 0})
                #     line.write({'th_amount': 0})
            record.th_unreconcile_amount = record.th_total_amount_received - (total / record.th_rate)
            record.th_rate = save_rate

    # Chặn xoá phiếu khi đã vào sổ
    def unlink(self):
        for record in self:
            if record.th_state == 'posted':
                raise UserError(
                    'Không thế xóa phiếu ở trạng thái Đã vào sổ. Vui lòng ấn Quay lại để về trạng thái Dự thảo để thực hiện xóa phiếu.')
            return super().unlink()

    @api.depends('th_currency_id')
    def _compute_invisible_rate(self):
        for record in self:
            if not record.th_currency_id:
                record.th_rate = 0
            if record.th_currency_id == record.th_company_id.currency_id:
                record.th_check_company_currency = True
            else:
                record.th_check_company_currency = False
