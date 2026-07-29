from odoo import api, fields, models


class EmployeeCategory(models.Model):
    _inherit = "hr.employee.category"

    th_management_code = fields.Char(string='Mã quản lý')
