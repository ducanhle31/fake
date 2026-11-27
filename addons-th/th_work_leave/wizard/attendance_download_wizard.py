from odoo import models, fields, api
from datetime import date


class AttendanceDownloadWizard(models.TransientModel):
    _name = 'th.attendance.download.wizard'
    _description = 'Wizard tải dữ liệu chấm công từ máy chấm công'

    employee_ids = fields.Many2many('hr.employee',
                                    domain=[('pin', '!=', False), ('active', '=', True)],
                                    string='Nhân viên')
    date_from = fields.Date(string='Từ ngày',
                            required=True,
                            default=date.today())
    date_to = fields.Date(string='Đến ngày',
                          required=True,
                          default=date.today())

    def action_download_attendance(self):
        devices = self.env['th.biometric.device'].search([])
        if not devices:
            return
        for info in devices:
            info.action_download_attendance(employee_ids=self.employee_ids,
                                            date_from=self.date_from,
                                            date_to=self.date_to)
        return {'type': 'ir.actions.client', 'tag': 'reload'}
