from odoo import api, fields, models


class HrDepartment(models.Model):
    _inherit = "hr.department"

    parent_id = fields.Many2one(tracking=True)