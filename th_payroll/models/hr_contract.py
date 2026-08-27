from odoo import models, fields, api


class HrContract(models.Model):
    _inherit = 'hr.contract'

    # contract_type_id = fields.Many2one(required=True)
    th_responsible_unit = fields.Selection([('aum', 'AUM'), ('vmc', 'VMC'), ('th', 'TH')], string='Responsible unit', related="employee_id.th_responsible_unit")
    th_code = fields.Many2one('th.salary.range.code', string='Salary range code', related="employee_id.th_code", domain="[('th_responsible_unit', '=', th_responsible_unit), ('th_responsible_unit', '!=', False), ('th_date_from', '<=', th_today), '|', ('th_date_to','>=', th_today), ('th_date_to', '=', False)]")
    th_level = fields.Selection(related='th_code.th_level')
    th_insurance_paid = fields.Float(related='th_code.th_insurance_paid')
    insurance_is_deducted = fields.Integer('Insurance amount is deducted', compute='_compute_insurance_is_deducted', store=True)
    th_today = fields.Date(string=" ", compute="_compute_th_today")
    wage = fields.Monetary(related="employee_id.th_wage")

    @api.depends('employee_id')
    def _compute_th_today(self):
        for rec in self:
            rec.th_today = fields.Date.today()

    @api.depends('th_insurance_paid')
    def _compute_insurance_is_deducted(self):
        ss_percentage_deducted = 10.5/100
        for rec in self:
            rec.insurance_is_deducted = rec.th_insurance_paid * ss_percentage_deducted if rec.th_insurance_paid else 0
