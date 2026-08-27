from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class KpiType(models.Model):
    _name = 'th.kpi.type'
    _description = 'Kpi Type'

    name = fields.Char('Kpi Type', required=1)
    th_rule_id = fields.Many2one('hr.salary.rule', string='Rule in Payslip', required=1)

    @api.constrains('th_rule_id')
    def _constraint_th_rule_id(self):
        if any(self.search([('th_rule_id', '=', rec.th_rule_id.id), ('id', '!=', rec.id)]) for rec in self):
            raise ValidationError(_('Error! The rule in payslip must be unique!'))
