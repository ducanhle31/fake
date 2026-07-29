# -*- coding: utf-8 -*-
from lxml import etree
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta


class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    th_is_accountant = fields.Boolean(string="Là kế toán viên",
                                      default=True)


