from odoo import api, fields, models, _
from odoo.osv import expression


class HrPayslipEmployees(models.TransientModel):
    _inherit = 'hr.payslip.employees'

    th_type = fields.Selection(selection=[('company', 'Toàn công ty'), ('department', 'Phòng ban'), ('person', 'Cá nhân')], string="Chế độ", default='company')
    th_employee_ids = fields.Many2many('hr.employee', 'th_hr_employee_group_rel', 'th_payslip_id', 'th_employee_id', 'Nhân viên',
                                       domain=lambda self: self._get_available_contracts_domain())

    @api.onchange('department_id')
    def onchange_department_id(self):
        if self.department_id:
            self.th_employee_ids = False

    @api.onchange('th_employee_ids')
    def onchange_th_employee_ids(self):
        if self.th_employee_ids:
            self.department_id = False

    @api.depends('department_id', 'th_employee_ids')
    def _compute_employee_ids(self):
        res = super(HrPayslipEmployees, self)._compute_employee_ids()
        for wizard in self:
            domain = wizard._get_available_contracts_domain()
            if wizard.department_id:
                return res
            if wizard.th_employee_ids:
                domain = expression.AND([
                    domain,
                    [('id', 'in', self.th_employee_ids.ids)]
                ])
                wizard.employee_ids = self.env['hr.employee'].search(domain)
