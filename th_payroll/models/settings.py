# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PayrollSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_limit_salary_advance = fields.Float('Limit salary advance')
    th_lunch_allowance = fields.Float('Lunch allowance')
    th_contract_reminder_delay = fields.Integer('Contract expired reminder delay')

    @api.model
    def get_values(self):
        res = super(PayrollSettings, self).get_values()

        params = self.env['ir.config_parameter'].sudo()
        th_limit_salary_advance = params.get_param('th_limit_salary_advance', default=False)
        th_lunch_allowance = params.get_param('th_lunch_allowance', default=False)
        th_contract_reminder_delay = params.get_param('th_contract_reminder_delay', default=False)
        res.update(
            th_limit_salary_advance= th_limit_salary_advance,
            th_lunch_allowance= th_lunch_allowance,
            th_contract_reminder_delay= th_contract_reminder_delay,
        )
        return res

    def set_values(self):
        super(PayrollSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('th_limit_salary_advance', self.th_limit_salary_advance)
        self.env['ir.config_parameter'].sudo().set_param('th_lunch_allowance', self.th_lunch_allowance)
        self.env['ir.config_parameter'].sudo().set_param('th_contract_reminder_delay', self.th_contract_reminder_delay)

    @api.constrains('th_limit_salary_advance', 'th_lunch_allowance')
    def _validate_config_payroll_value(self):
        for rec in self:
            if rec.th_limit_salary_advance < 0:
                raise ValidationError(_('Salary advance limit must be positive value!'))
            if rec.th_lunch_allowance < 0:
                raise ValidationError(_('Lunch allowance must be positive value!'))