# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AccountAccount(models.Model):
    _inherit = 'account.account'

    th_is_exchange_difference = fields.Boolean(string="Là tài khoản ghi chênh",
                                               default=False)
    active = fields.Boolean(default=True,
                            string='Active')
