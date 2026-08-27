from odoo import api, fields, models


class HrWorkEntryRegenerationWizard(models.TransientModel):
    _inherit = "hr.work.entry.regeneration.wizard"

    def default_employee_id(self):
        return self.sudo().env['hr.employee'].search([])

    employee_ids = fields.Many2many('hr.employee', string='Employees', required=True, default=default_employee_id)

    def get_work_entry_type_id(self):
        work_entry_type = self.sudo().env['hr.work.entry.type']
        WORK100 = work_entry_type.search([('code', '=', 'WORK100')])
        WFH = work_entry_type.search([('code', '=', 'WFH')])
        return [WORK100.id, WFH.id]

    def regenerate_work_entries(self):
        super(HrWorkEntryRegenerationWizard, self).regenerate_work_entries()
        work100, wfh = self.get_work_entry_type_id()
        date_from = max(self.date_from, self.earliest_available_date) if self.earliest_available_date else self.date_from
        date_to = min(self.date_to, self.latest_available_date) if self.latest_available_date else self.date_to
        work_entries = self.env['hr.work.entry'].search([
            ('employee_id', 'in', self.employee_ids.ids),
            ('date_stop', '>=', date_from),
            ('date_start', '<=', date_to),
            ('state', '!=', 'validated'),
            ('work_entry_type_id', '=', work100)])
        for we in work_entries:
            attendance = self.sudo().env['hr.attendance'].search([('employee_id', '=', we.employee_id.id), ('check_in', '=', we.date_start)])
            if attendance.state != "approved":
                we.write({'active': False})
                continue
            if attendance.th_att_code == "WFH":
                we.write({'work_entry_type_id': wfh})
