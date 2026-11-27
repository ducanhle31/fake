# -*- coding: utf-8 -*-
from odoo import models, fields, api, Command, _, exceptions
from dateutil.relativedelta import relativedelta
from datetime import date, timedelta


class HolidaysAllocation(models.Model):
    _inherit = 'hr.leave.allocation'

    def th_auto_check_and_create_allocation(self):
        # Tự động time_off sinh Kế hoạch Accrual chuẩn cho các nhân sự mới được cập nhật
        this_year_first_day = fields.Datetime.now().replace(month=1, day=1, hour=0, minute=0, second=0)
        if hasattr(self, '_action_validate_create_children_to_year'):
            self._action_validate_create_children_to_year(this_year_first_day)

        employees = self.env['hr.employee'].search([
            ('th_state', 'in', ('official_staff', 'on_maternity')),
            ('th_employee_official_promotion_date', '!=', False)
        ])
        for employee in employees:
            # Kiểm tra số ngày phép đã được cấp phát cho nhân viên chính thức và nhân viên đang nghỉ thai sản
            allocated_leave = self.search([
                ('employee_id', '=', employee.id),
                ('state', '=', 'validate'),
                ('holiday_status_id.th_check_type', '=', 'is_paid_leave'),
                ('holiday_status_id.requires_allocation', '=', 'yes'),
                ('date_from', '>=', fields.Date.today().replace(day=1, month=1)),
                ('date_to', '<=', fields.Date.today().replace(day=31, month=12))
            ])
            total_allocated_days = sum(allocated_leave.mapped('number_of_days'))

            # Kiểm tra số ngày phép thực tế cần được cấp phát từ ngày lên chính thức đến thời điểm hiện tại
            if fields.Date.today().year == employee.th_employee_official_promotion_date.year:
                actual_allocation_days = fields.Date.today().month - employee.th_employee_official_promotion_date.month + 1
                if total_allocated_days < actual_allocation_days:
                    days_to_allocate = actual_allocation_days - total_allocated_days
                    self.th_automatically_reallocate_missing_leave(employee.id, days_to_allocate)

    def th_automatically_reallocate_missing_leave(self, employee_id, days_to_allocate):
        holiday_status_id = self.env['hr.leave.type'].search([
            ('th_check_type', '=', 'is_paid_leave'),
            ('requires_allocation', '=', 'yes')
        ], limit=1)

        return self.create({
            'name': f'Cấp phát nghỉ phép bổ sung cho nhân sự {self.env["hr.employee"].browse(employee_id).name}',
            'holiday_type': 'employee',
            'employee_id': employee_id,
            'allocation_type': 'regular',
            'holiday_status_id': holiday_status_id.id,
            'number_of_days': days_to_allocate,
            'state': 'validate',
            'date_from': fields.Date.today().replace(day=1, month=1),
            'date_to': fields.Date.today().replace(day=31, month=12)
        })
