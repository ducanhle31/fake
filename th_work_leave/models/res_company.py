from odoo import api, fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    th_hr_manager_id = fields.Many2one('hr.employee')