from odoo import fields, models, api

class HrWorkEntryType(models.Model):
    _inherit = "hr.work.entry.type"

    @api.model
    def delete_values_work_entry_type(self):
        for rec in self.env['hr.work.entry.type'].search([('code', 'in', ['LEAVE100', 'LEAVE105', 'WORK110', 'LEAVE90', 'LEAVE110', 'LEAVE120', 'OUT'])]):
            rec.sudo().write({'active': False})
        values = []
        if not self.env['hr.work.entry.type'].search([('code', '=', 'UPL')]):
            values.append({'name': 'Unpaid Leave', 'code': 'UPL', 'color': 1, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'WFH')]):
            values.append({'name': 'Work from home', 'code': 'WFH', 'color': 10, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'MTL')]):
            values.append({'name': 'Maternity leave', 'code': 'MTL', 'color': 3, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'PAL')]):
            values.append({'name': 'Paid Leave', 'code': 'PAL', 'color': 11, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'PUB')]):
            values.append({'name': 'Public Holidays', 'code': 'PUB', 'color': 4, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'WDL')]):
            values.append({'name': 'Wedding Leave', 'code': 'WDL', 'color': 7, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'FNL')]):
            values.append({'name': 'Funeral Leave', 'code': 'FNL', 'color': 5, 'is_leave': True})
        if not self.env['hr.work.entry.type'].search([('code', '=', 'MIS')]):
            values.append({'name': 'Missing Data', 'code': 'MIS', 'color': 9, 'is_leave': True})
        self.sudo().create(values)