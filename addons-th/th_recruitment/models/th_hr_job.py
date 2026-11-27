from odoo import models, fields


class ThHrJob(models.Model):
    _inherit = 'hr.job'

    department_id = fields.Many2one('hr.department', string='Trung tâm ứng tuyển', domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
