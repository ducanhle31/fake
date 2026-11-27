# -*- coding: utf-8 -*-
from odoo import models, fields, api, Command, _, exceptions
import pytz, time
from dateutil.relativedelta import relativedelta
from datetime import date, timedelta
from odoo.tools.misc import format_date
from odoo.http import request

selection = [('two_times', 'Chấm công 2 lần'), ('four_times', 'Chấm công 4 lần')]


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    th_leave_ids = fields.One2many('hr.leave', 'employee_id')
    th_miss_att_line_ids = fields.One2many('th.miss.att.line', 'employee_id')
    th_miss_day_count = fields.Integer(compute='_compute_th_miss_day_count', store=True)
    th_spec_att_id = fields.Many2one('th.spec.att', "Làm tròn công", tracking=True)
    th_spec_att_type = fields.Selection(related='th_spec_att_id.th_type', string='Loại chế độ làm tròn công')
    th_attendance_type = fields.Selection(selection=selection, string="Số lần chấm công", required=1, default='four_times', tracking=True)
    th_date_accept = fields.Date('Ngày bắt đầu làm tròn', help="Ngày bắt đầu thực hiện làm tròn công")
    th_rounding_end_date = fields.Date('Ngày kết thúc làm tròn', help="Ngày kết thúc thực hiện làm tròn công")

    def clear_all_miss_att_line(self):
        """
        Xóa tât cả dữ liệu trong bảng th_miss_att_line để bắt đầu tính toán lại.
        """
        self.env.cr.execute("DELETE FROM th_miss_att_line")
        self.env.cr.commit()

    def get_set_of_working_date(self, start_date, end_date):
        """
        :param start_date: Hôm nay - số ngày cấu hình trong config
        :param end_date: Hôm nay
        :return: -checkin_morning_date: là một SET chứa tất cả những ngày làm việc buổi sáng (Tất cả những ngày trong khoảng start_date -> end_date trừ ngày chủ nhật)
                 -checkin_afternoon_date: là một SET chứa tất cả những ngày làm việc buổi chiều (Tất cả những ngày trong khoảng start_date -> end_date trừ ngày chủ nhật và thứ bảy)
        """
        checkin_morning_date = set({})
        checkin_afternoon_date = set({})
        # th_work_for_leave = self.env['th.work.for.leave'].search_read([('th_wfl_date', '>=', start_date), ('th_wfl_date', '<=' , end_date)], ['th_wfl_date', 'th_wfl_select_session'])
        # work_in_leave_dict = {_.get('th_wfl_date'): _.get('th_wfl_select_session') for _ in th_work_for_leave}
        while start_date < end_date:
            # if start_date.strftime("%w") == "0": #  Trường hợp chủ nhật nhưng đi làm bù -)).
            #     if work_in_leave_dict.get(start_date) == "am":
            #         checkin_morning_date.add(start_date)
            #     elif work_in_leave_dict.get(start_date) == "pm":
            #         checkin_afternoon_date.add(start_date)
            #     elif work_in_leave_dict.get(start_date) == "all":
            #         checkin_morning_date.add(start_date)
            #         checkin_afternoon_date.add(start_date)
            if start_date.strftime("%w") == "6":
                checkin_morning_date.add(start_date)
                # if work_in_leave_dict.get(start_date) in ("pm", "all"): #  Trường hợp làm bù chiều thứ 7.
                #     checkin_afternoon_date.add(start_date)
            else:
                checkin_morning_date.add(start_date)
                checkin_afternoon_date.add(start_date)
            start_date += timedelta(days=1)
        return checkin_morning_date, checkin_afternoon_date

    def send_email_miss_attendance(self):
        holiday_public = self.sudo().env['resource.calendar.leaves'].search([('resource_id', '=', False)])
        self.clear_all_miss_att_line()
        start_date = date.today()
        end_date = date.today()
        start_date = start_date - relativedelta(months=1) if end_date.day == 1 else start_date.replace(day=1)
        checkin_morning_date, checkin_afternoon_date = self.get_set_of_working_date(start_date, end_date)

        for employee in self.sudo().search([('pin', '!=', False)]):
            not_checkin_morning_date = checkin_morning_date.copy()
            not_checkin_afternoon_date = checkin_afternoon_date.copy()
            not_checkout_morning_date = checkin_morning_date.copy()
            not_checkout_afternoon_date = checkin_afternoon_date.copy()
            # Tất cả bản ghi điểm danh, điểm danh buổi sáng, điểm danh buổi chiều của nhân viên trong khoảng thời gian cần check
            attendance_ids = employee.attendance_ids.filtered(lambda l: l.state == 'approved').filtered(lambda l:start_date <=l.th_attendance_date <= end_date)
            morning_attendance_ids = attendance_ids.filtered(lambda l: l.th_is_morning_att)
            afternoon_attendance_ids = attendance_ids.filtered(lambda l: not l.th_is_morning_att)

            #  Kiểm tra từng ngày làm việc của nhân viên để tìm ra những ngày bị thiếu
            for day in list(not_checkin_morning_date):
                # Nếu nhân viên có phiếu nghỉ ĐÃ DUYỆT trong ngày này (Xóa ngày đó ra khỏi danh sách ngày bị thiếu)
                if employee.th_leave_ids.filtered(lambda l: l.state == "validate").filtered(lambda l: l.date_from.date() <= day <= l.date_to.date()):
                    not_checkin_morning_date.discard(day)
                    not_checkout_morning_date.discard(day)
                    not_checkin_afternoon_date.discard(day)
                    not_checkout_afternoon_date.discard(day)
                    continue
                # Nếu ngày đang kiểm tra là ngày NGHỈ LỄ CHUNG (Xóa ngày đó ra khỏi danh sách ngày bị thiếu)
                if holiday_public.filtered(lambda l: l.date_from.date() <= day <= l.date_to.date()):
                    not_checkin_morning_date.discard(day)
                    not_checkout_morning_date.discard(day)
                    not_checkin_afternoon_date.discard(day)
                    not_checkout_afternoon_date.discard(day)
                    continue
                current_day_morning_attendance = morning_attendance_ids.filtered(lambda l: l.th_attendance_date == day)
                current_day_afternoon_attendance = afternoon_attendance_ids.filtered(lambda l: l.th_attendance_date == day)

                # Nếu ngày đang kiểm tra nhân viên có bản ghi điểm danh BUỔI SÁNG:
                # - Nếu đầy đủ checkin, checkout: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkin,checkout BUỔI SÁNG
                # - Nếu chỉ có bản ghi có checkin: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkin BUỔI SÁNG
                # - Nếu chỉ có bản ghi có checkout: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkout BUỔI SÁNG
                if current_day_morning_attendance:
                    if current_day_morning_attendance.filtered(lambda l: l.check_in and l.check_out):
                        not_checkin_morning_date.discard(day)
                        not_checkout_morning_date.discard(day)
                    else:
                        if current_day_morning_attendance.filtered(lambda l: l.check_in):
                            not_checkin_morning_date.discard(day)
                        if current_day_morning_attendance.filtered(lambda l: l.check_out):
                            not_checkout_morning_date.discard(day)

                # Nếu ngày đang kiểm tra nhân viên có bản ghi điểm danh BUỔI CHIỀU:
                # - Nếu đầy đủ checkin, checkout: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkin,checkout BUỔI CHIỀU
                # - Nếu chỉ có bản ghi có checkin: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkin BUỔI CHIỀU
                # - Nếu chỉ có bản ghi có checkout: xóa ngày đang kiểm tra ra khỏi danh sách ngày thiếu checkout BUỔI CHIỀU
                if current_day_afternoon_attendance:
                    if current_day_afternoon_attendance.filtered(lambda l: l.check_in and l.check_out):
                        not_checkin_afternoon_date.discard(day)
                        not_checkout_afternoon_date.discard(day)
                    else:
                        if current_day_afternoon_attendance.filtered(lambda l: l.check_in):
                            not_checkin_afternoon_date.discard(day)
                        if current_day_afternoon_attendance.filtered(lambda l: l.check_out):
                            not_checkout_afternoon_date.discard(day)

            #  Chạy đến đoạn này thì đã tìm ra:
            #  - Danh sách ngày thiếu checkin buổi sáng (not_checkin_morning_date)
            #  - Danh sách ngày thiếu checkout buổi sáng (not_checkout_morning_date)
            #  - Danh sách ngày thiếu checkin buổi chiều (not_checkin_afternoon_date)
            #  - Danh sách ngày thiếu checkout buổi chiều (not_checkout_afternoon_date)
            values = []
            # Duyệt qua list những ngày bị thiếu để tạo th_miss_att_line_ids tương ứng cho nhân viên
            for miss_date in not_checkin_morning_date:
                value = (0, 0, {
                    'employee_id': employee.id,
                    'miss_date': miss_date,
                    'is_miss_checkin': True,
                    'is_miss_checkout': False,
                    'is_morning_shift': True,
                })
                values.append(value)
            for miss_date in not_checkout_morning_date:
                value = (0, 0, {
                    'employee_id': employee.id,
                    'miss_date': miss_date,
                    'is_miss_checkin': False,
                    'is_miss_checkout': True,
                    'is_morning_shift': True,
                })
                values.append(value)
            for miss_date in not_checkin_afternoon_date:
                value = (0, 0, {
                    'employee_id': employee.id,
                    'miss_date': miss_date,
                    'is_miss_checkin': True,
                    'is_miss_checkout': False,
                    'is_morning_shift': False,
                })
                values.append(value)
            for miss_date in not_checkout_afternoon_date:
                value = (0, 0, {
                    'employee_id': employee.id,
                    'miss_date': miss_date,
                    'is_miss_checkin': False,
                    'is_miss_checkout': True,
                    'is_morning_shift': False,
                })
                values.append(value)
            employee.th_miss_att_line_ids = values

        # Dựa vào th_miss_att_line_ids của nhân viên để gửi email:
        # Lấy ngày thiếu checkin sáng: filtered(lambda l: l.is_miss_checkin and l.is_morning_shift)
        # Lấy ngày thiếu checkout sáng: filtered(lambda l: l.is_miss_checkout and l.is_morning_shift)
        # Lấy ngày thiếu checkin chiều: filtered(lambda l: l.is_miss_checkin and not l.is_morning_shift)
        # Lấy ngày thiếu checkout chiều: filtered(lambda l: l.is_miss_checkout and not l.is_morning_shift)
        self.send_notify_missing_attendance_employee()
        self.send_notify_missing_attendance_manager()
        self.send_notify_missing_attendance_hr_manager()

    @api.depends('th_miss_att_line_ids')
    def _compute_th_miss_day_count(self):
        for rec in self:
            rec.th_miss_day_count = len(rec.th_miss_att_line_ids)

    def send_notify_missing_attendance_employee(self):
        email_template = self.env.ref("th_work_leave.th_notifications_missing_checkin_checkout_employee")
        for employee in self.search([('th_miss_day_count', '!=', 0)]):
            context = {
                'not_checkin_morning_date': employee.th_miss_att_line_ids.filtered(lambda l: l.is_miss_checkin and l.is_morning_shift),
                'not_checkin_afternoon_date': employee.th_miss_att_line_ids.filtered(lambda l: l.is_miss_checkin and not l.is_morning_shift),
                'not_checkout_morning_date': employee.th_miss_att_line_ids.filtered(lambda l: l.is_miss_checkout and l.is_morning_shift),
                'not_checkout_afternoon_date': employee.th_miss_att_line_ids.filtered(lambda l: l.is_miss_checkout and not l.is_morning_shift),
            }
            email_template.with_context(context).send_mail(employee.id)

    def send_notify_missing_attendance_manager(self):
        email_template = self.env.ref("th_work_leave.th_notifications_missing_checkin_checkout_manager")
        employee_ids = self.search([('th_miss_day_count', '!=', 0)])
        manager_ids = employee_ids.mapped('parent_id')
        for manager in manager_ids:
            employees = employee_ids.filtered(lambda l: l.parent_id == manager)
            context = {'employee': employees}
            email_template.with_context(context).send_mail(manager.id)

    def send_notify_missing_attendance_hr_manager(self):
        email_template = self.env.ref("th_work_leave.th_notifications_missing_checkin_checkout_hr_manager")
        employee_ids = self.search([('th_miss_day_count', '!=', 0)])
        department_ids = employee_ids.mapped('department_id')
        context = {'department': department_ids,
                   'employee_ids': employee_ids
                   }
        email_template.with_context(context).send_mail(self.sudo().env.company.th_hr_manager_id.id)

    @api.onchange('th_spec_att_id')
    def _onchange_round_work(self):
        for rec in self:
            if not rec.th_spec_att_id:
                # Xóa ngày bắt đầu và kết thúc làm tròn nếu bỏ chọn làm tròn công
                rec.th_date_accept = False
                rec.th_rounding_end_date = False

    def write(self, vals):
        result = super(HrEmployee, self).write(vals)
        # Check cấp phép đã phân bổ cho nhân viên chính thức khi thay đổi Ngày lên nhân viên chính thức
        if 'th_employee_official_promotion_date' in vals:
            # Tự động time_off sinh Kế hoạch Accrual chuẩn cho các nhân sự mới được cập nhật
            this_year_first_day = fields.Datetime.now().replace(month=1, day=1, hour=0, minute=0, second=0)
            leave_allocation_env = self.env['hr.leave.allocation']
            if hasattr(leave_allocation_env, '_action_validate_create_children_to_year'):
                leave_allocation_env._action_validate_create_children_to_year(this_year_first_day)

            for rec in self:
                if rec.th_state in ('official_staff', 'on_maternity') and rec.th_employee_official_promotion_date:
                    # Kiểm tra số ngày phép đã được cấp phát cho nhân viên chính thức và nhân viên đang nghỉ thai sản
                    allocated_leave = self.env['hr.leave.allocation'].search([
                        ('employee_id', '=', rec.id),
                        ('state', '=', 'validate'),
                        ('holiday_status_id.th_check_type', '=', 'is_paid_leave'),
                        ('holiday_status_id.requires_allocation', '=', 'yes'),
                        ('date_from', '>=', fields.Date.today().replace(day=1, month=1)),
                        ('date_to', '<=', fields.Date.today().replace(day=31, month=12))
                    ])
                    total_allocated_days = sum(allocated_leave.mapped('number_of_days'))

                    # Kiểm tra số ngày phép thực tế cần được cấp phát từ ngày lên chính thức đến thời điểm hiện tại
                    if fields.Date.today().year == rec.th_employee_official_promotion_date.year:
                        actual_allocation_days = fields.Date.today().month - rec.th_employee_official_promotion_date.month + 1
                        if total_allocated_days < actual_allocation_days:
                            days_to_allocate = actual_allocation_days - total_allocated_days
                            self.env['hr.leave.allocation'].th_automatically_reallocate_missing_leave(rec.id,
                                                                                                      days_to_allocate)
        return result

    @api.constrains('th_date_accept', 'th_rounding_end_date')
    def th_check_rounding_dates(self):
        for rec in self:
            if rec.th_date_accept and rec.th_rounding_end_date:
                if rec.th_date_accept > rec.th_rounding_end_date:
                    raise exceptions.ValidationError("Ngày kết thúc làm tròn công phải sau ngày bắt đầu làm tròn công!")
