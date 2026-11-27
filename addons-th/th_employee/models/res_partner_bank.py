from odoo import models, fields


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    th_branch_name = fields.Char(string="Chi nhánh")
    th_employee_id = fields.Many2one('hr.employee')
