# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class SalaryAdvanceLine(models.Model):
    _name = "th.salary.advance.line"
    _description = "Salary advance line"

    salary_advance_id = fields.Many2one("th.salary.advance.request", ondelete="cascade")
    employee_id = fields.Many2one("hr.employee", string="Employee", required=True)
    department = fields.Char("Department", related="employee_id.department_id.name")
    email = fields.Char("Email", related="employee_id.work_email")
    wage = fields.Monetary("Wage", related="employee_id.contract_id.wage")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    request_date = fields.Datetime("Request date")
    amount = fields.Float("Amount", compute="_compute_amount")
    state = fields.Selection([("0", "Pending"), ("1", "Paid")], string="State")

    @api.depends('salary_advance_id.money_type', 'wage')
    def _compute_amount(self):
        percentage = self.salary_advance_id.percentage
        for rec in self:
            if rec.salary_advance_id.money_type == "fixed":
                rec.amount = rec.salary_advance_id.requested_value
            elif rec.salary_advance_id.money_type == "percentage":
                rec.amount = rec.wage * percentage
            else:
                rec.amount = 0