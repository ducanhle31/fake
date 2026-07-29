# -*- coding: utf-8 -*-
from odoo import _, api, fields, models


class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    th_module = fields.Selection(selection=[('crm', 'CRM'),
                                            ('srm', 'SRM'),
                                            ('apm', 'APM')],
                                 string="Phân hệ")
    th_receipt_number = fields.Char(string="Số phiếu thu")
