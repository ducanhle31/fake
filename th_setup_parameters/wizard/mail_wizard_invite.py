# -*- coding: utf-8 -*-
from odoo import fields, models, api

class Invite(models.TransientModel):
    _inherit = 'mail.wizard.invite'

    def _get_partner_ids_domain(self):
        Employee = self.env['hr.employee'].sudo()
        if 'th_partner_id' in Employee._fields:
            employee_partner_ids = Employee.search([
                ('th_partner_id', '!=', False)
            ]).mapped('th_partner_id').ids
        elif 'user_partner_id' in Employee._fields:
            employee_partner_ids = Employee.search([
                ('user_partner_id', '!=', False)
            ]).mapped('user_partner_id').ids
        elif 'user_id' in Employee._fields:
            employee_partner_ids = Employee.search([
                ('user_id.partner_id', '!=', False)
            ]).mapped('user_id.partner_id').ids
        else:
            employee_partner_ids = []
        return [('id', 'in', employee_partner_ids)]

    partner_ids = fields.Many2many(
        comodel_name='res.partner',
        string='Recipients',
        domain=_get_partner_ids_domain,
        help="List of partners that will be added as follower of the current document."
    )
