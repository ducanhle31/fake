# -*- coding: utf-8 -*-

from odoo import models, fields, api


class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    @api.depends('slip_ids')
    def action_send_email_to_employee(self):
        for payslip in self.slip_ids:
            payslip.send_email_to_employee()