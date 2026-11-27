# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import date, timedelta


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    th_contra_account_id = fields.Many2one('account.account',
                                           string='Tài khoản đối ứng')
    th_analytic_account_id = fields.Many2one('account.analytic.account',
                                             string='Bộ phận chịu chi phí')

    # Đối soát thu/chi theo hóa đơn
    def _create_reconciliation_partials(self):
        # OVERRIDE
        linepayment_id = []
        lineBills = []
        for record in self:
            if record.move_id.payment_id.th_account_payment_id.th_payment_type in (
                    'vendor_payment', 'customer_payment'):
                linepayment_id = record
            else:
                lineBills.append(record)
        if linepayment_id:
            if linepayment_id.move_id[-1].payment_id.th_account_payment_id.th_payment_type == 'vendor_payment' and \
                    self.env[
                        'account.partial.reconcile'].search_count(
                        [('credit_move_id', 'in', self.ids), ('debit_move_id', '=', linepayment_id.id)]) == 0:
                exchange_data = {}
                partials_vals_list = []
                for record in lineBills:
                    line = self.env['th.account.payment.line'].search(
                        [('th_account_payment_id', '=', linepayment_id.payment_id.th_account_payment_id.id),
                         ('th_account_move_id', '=', record.move_id.id)])
                    if line:
                        partials_vals_list.append({
                            'amount': line.th_amount,
                            'debit_amount_currency': line.th_amount,
                            'credit_amount_currency': line.th_amount,
                            'debit_move_id': linepayment_id.id,
                            'credit_move_id': record.id,
                        })
            elif linepayment_id.move_id[-1].payment_id.th_account_payment_id.th_payment_type == 'customer_payment' and \
                    self.env[
                        'account.partial.reconcile'].search_count(
                        [('credit_move_id', '=', linepayment_id.id), ('debit_move_id', '=', self.ids)]) == 0:
                exchange_data = {}
                partials_vals_list = []
                for record in lineBills:
                    line = self.env['th.account.payment.line'].search(
                        [('th_account_payment_id', '=', linepayment_id.payment_id.th_account_payment_id.id),
                         ('th_account_move_id', '=', record.move_id.id)])
                    if line:
                        partials_vals_list.append({
                            'amount': line.th_amount,
                            'debit_amount_currency': line.th_amount,
                            'credit_amount_currency': line.th_amount,
                            'debit_move_id': record.id,
                            'credit_move_id': linepayment_id.id,
                        })
        else:
            partials_vals_list, exchange_data = self._prepare_reconciliation_partials([
                {
                    'record': line,
                    'balance': line.balance,
                    'amount_currency': line.amount_currency,
                    'amount_residual': line.amount_residual,
                    'amount_residual_currency': line.amount_residual_currency,
                    'company': line.company_id,
                    'currency': line.currency_id,
                    'date': line.date,
                    'reconciled': line.reconciled,
                }
                for line in self
            ])

        partials = self.env['account.partial.reconcile'].create(partials_vals_list)

        # ==== Create exchange difference moves ====
        for index, exchange_vals in exchange_data.items():
            partials[index].exchange_move_id = self._create_exchange_difference_move(exchange_vals)

        return partials
