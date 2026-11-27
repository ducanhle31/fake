from odoo import api, fields, models

class HrLeaveTypes(models.Model):
    _inherit = "hr.leave.type"

    th_pay_wage = fields.Boolean('Pay Wage', default=False)
    th_law_leave = fields.Boolean('Law Leave', default=False)