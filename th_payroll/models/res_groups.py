from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class GroupsView(models.Model):
    _inherit = 'res.groups'

    @api.model
    def get_application_groups(self, domain):
        group_payroll_admin = self.env.ref('hr_payroll.group_hr_payroll_manager', raise_if_not_found=False)
        group_payroll_user = self.env.ref('hr_payroll.group_hr_payroll_user', raise_if_not_found=False)
        if group_payroll_admin and group_payroll_user:
            domain += [('id', 'not in', [group_payroll_admin.id, group_payroll_user.id])]
        return super().get_application_groups(domain)

    @api.constrains('users')
    def _constraint_payroll_admin_group(self):
        for rec in self:
            if rec.get_external_id().get(rec.id) in ['hr_payroll.group_hr_payroll_manager', 'hr_payroll.group_hr_payroll_user'] and not self.env.is_system():
                raise ValidationError(_("Bạn không có quyền thêm người vào nhóm quyền này!"))
