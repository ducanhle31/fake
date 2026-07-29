# -*- coding: utf-8 -*-

from odoo import models, fields, api


class AccountJournalGroup(models.Model):
    _inherit = 'account.journal.group'

    th_user_ids = fields.Many2many('res.users',
                                   domain=lambda self: [
                                       ('groups_id', 'in', self.env.ref('account.group_account_user').id)],
                                   string='Nhân viên')
