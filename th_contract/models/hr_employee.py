from odoo import models, fields, api


class THContractEmployee(models.Model):
    _inherit = 'hr.employee'

    th_human_resource_management = fields.Many2one(
        'hr.employee', 'Human resource management', compute='th_compute_human_resource_management', store=True, readonly=False,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        help='Select the "Employee" who is the human resource management of this employee.'
    )
    # @api.onchange('contract_id')
    # def onchange_th_contract_id(self):
    #     if self.contract_id:
    #         self.th_state = 'official_staff' if self.contract_id and self.contract_id.contract_type_id and self.contract_id.contract_type_id.code == 'OC' else 'probationary'

    @api.depends('contract_id.hr_responsible_id')
    def th_compute_human_resource_management(self):
        for employee in self:
            employee.th_human_resource_management = employee.contract_id.hr_responsible_id.employee_id if employee.contract_id.hr_responsible_id.employee_id else False
