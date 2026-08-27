from odoo import api, fields, models

class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    th_type = fields.Selection([('lcb', 'Lương cơ bản'), ('tc', 'Trợ cấp'), ('kpi', 'KPI'), ('gt', 'Giảm trừ')], string='Loại')