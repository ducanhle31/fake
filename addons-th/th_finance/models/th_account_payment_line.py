# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class ThAccountPaymentLine(models.Model):
    _name = 'th.account.payment.line'
    _description = 'Chi tiết thu chi theo hóa đơn'

    th_account_payment_id = fields.Many2one('th.account.payment',
                                            required=True,
                                            string='Quản lý thu/chi',
                                            ondelete='cascade')
    th_date = fields.Date(string='Ngày hóa đơn')
    th_name = fields.Char(string='Số chứng từ')
    th_number_invoice = fields.Char(string='Số hóa đơn')
    th_amount_total = fields.Float(string='Số phải thu')
    th_amount_residual = fields.Float(string='Số chưa thu')
    th_amount_currency = fields.Float(string='Số thu')
    th_amount = fields.Float(string='Giá trị quy đổi')
    th_payment_term_id = fields.Many2one('account.payment.term',
                                         string='Điều khoản thanh toán')
    th_date_due = fields.Date(string='Hạn thanh toán')
    th_account_id = fields.Many2one('account.account',
                                    string='Tài khoản')
    th_is_pay = fields.Boolean(string='Thanh toán')
    th_company_id = fields.Many2one('res.company',
                                    required=True,
                                    default=lambda self: self.env.company.id,
                                    string='Công ty')
    th_account_move_id = fields.Many2one('account.move', string='Bút toán')
    th_allocation_type = fields.Selection(string='Loại phân bổ',
                                          related='th_account_payment_id.th_allocation_type')

    # Reset th_amount_currency and th_amount to zero
    @api.onchange('th_is_pay')
    def _onchange_reset_th_amount(self):
        for record in self:
            if record.th_is_pay == False:
                record.th_amount_currency = None
                record.th_amount = None

    # Tính toán giá trị quy đổi ở loại phân bổ thủ công
    @api.onchange('th_amount_currency', 'th_amount')
    def _onchange_calculate_th_amount(self):
        for record in self:
            if record.th_amount_currency >= 0:
                record.th_amount = record.th_amount_currency * record.th_account_payment_id.th_rate
            else:
                record.th_amount_currency = None
                record.th_amount = None
            if record.th_amount_currency > record.th_amount_residual:
                record.th_amount_currency = None
                record.th_amount = None
            elif record.th_amount_currency == record.th_amount_residual:
                record.th_is_pay = True

    # Thông báo lỗi khi nhập vào số thu/số trả lớn hơn tổng thu/tổng chi
    @api.constrains('th_amount_currency')
    def _check_th_amount_currency(self):
        for record in self:
            if record.th_amount_currency > record.th_account_payment_id.th_total_amount_received:
                raise ValidationError("Vui lòng không nhập giá trị lớn hơn tổng thu hoặc tổng chi!")
