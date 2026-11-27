from odoo import models, fields, api


class ThEmployee(models.Model):
    _inherit = 'hr.employee'

    th_contract_count = fields.Integer(string='Số hợp đồng', compute='_compute_th_contract_count')
    
    def _compute_th_contract_count(self):
        for rec in self:
            rec.th_contract_count = self.env['hr.contract'].search_count([('employee_id', '=', rec.id)])