# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class ThBiometricAttendanceLog(models.Model):
    """
    Bảng tạm lưu trữ dữ liệu chấm công thô từ máy sinh trắc học.
    """
    _name = 'th.biometric.attendance.log'
    _description = 'Bảng tạm dữ liệu chấm công từ máy sinh trắc học'
    _order = 'th_attendance_date desc, th_employee_pin asc'

    _sql_constraints = [
        (
            'unique_device_pin_timestamp',
            'UNIQUE(th_device_id, th_employee_pin, th_timestamp_raw)',
            'Bản ghi chấm công này đã tồn tại trong bảng tạm (trùng thiết bị, mã PIN và thời gian).'
        ),
    ]

    th_device_id = fields.Many2one('th.biometric.device',string='Máy chấm công',required=True,ondelete='cascade',index=True,)
    th_area = fields.Char(string='Khu vực',help='Khu vực của máy chấm công (hn/hcm)',)
    th_employee_pin = fields.Char(string='Mã PIN nhân viên',required=True,index=True,help='Mã PIN lấy từ máy chấm công (đã được định dạng theo khu vực)',)
    th_timestamp_raw = fields.Datetime(string='Thời gian thô (giờ máy)',required=True,help='Thời gian chấm công lấy thẳng từ máy, chưa quy đổi múi giờ',)
    th_timestamp_utc = fields.Datetime(string='Thời gian UTC',help='Thời gian chấm công đã quy đổi sang UTC để lưu vào Odoo',)
    th_attendance_date = fields.Date(string='Ngày chấm công',index=True,help='Ngày chấm công theo giờ địa phương (dùng để nhóm và lọc)',)
    th_state = fields.Selection(selection=[('pending', 'Chờ xử lý'),
                                           ('processing', 'Đang xử lý'),
                                           ('done', 'Đã xử lý'),
                                           ('error', 'Lỗi'),
                                           ('skipped', 'Bỏ qua (đã điều chỉnh)'),],
                                string='Trạng thái',default='pending',required=True,index=True,)
    th_error_msg = fields.Text(string='Thông báo lỗi',help='Mô tả lỗi nếu quá trình xử lý thất bại',)

    def action_reprocess(self):
        """
        Chuyển các bản ghi được chọn về trạng thái pending để xử lý lại.
        """
        if not self:
            return True

        self.write({
            'th_state': 'pending',
            'th_error_msg': False,
        })
        device_ids = self.mapped('th_device_id')
        if not device_ids:
            device_ids = self.env['th.biometric.device'].search([], limit=1)
        if device_ids:
            device_ids.action_process_staging_to_attendance(
                states=['pending'],
                log_ids=self.ids,
                force_bypass=True,
            )
        return True
