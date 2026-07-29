# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta

class ThAttendanceConfirmWizard(models.TransientModel):
    _name = 'th.attendance.confirm.wizard'
    _description = 'Xác nhận chấm công trong thời gian ngắn'

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', required=True)
    last_check_time = fields.Datetime('Lần chấm công trước', readonly=True)
    time_difference = fields.Float('Khoảng cách thời gian (phút)', readonly=True)
    message = fields.Text('Thông báo', readonly=True, default='')
    action_type = fields.Selection([
        ('check_in', 'Check In'),
        ('check_out', 'Check Out')
    ], string='Loại thao tác', required=True)
    next_action = fields.Char('Next Action')

    def action_confirm_attendance(self):
        """Xác nhận và tiếp tục chấm công"""
        self.ensure_one()
        
        # Gọi lại action với flag force_attendance để bỏ qua kiểm tra
        employee = self.employee_id.with_context(force_attendance=True)
        
        # Thực hiện chấm công (check in hoặc check out)
        employee._attendance_action_change()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_cancel(self):
        """Hủy bỏ chấm công"""
        return {'type': 'ir.actions.act_window_close'}
