# -*- coding: utf-8 -*-
from odoo import models, fields, api, Command, _, exceptions
from lxml import etree
from odoo.tools import format_datetime
from datetime import datetime, timedelta, date
from pytz import HOUR, timezone, UTC
from odoo.exceptions import ValidationError, AccessError
from dateutil.relativedelta import relativedelta


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    th_work_numbers = fields.Float(string="Work Day", compute="_th_compute_worked_hours", store=True)
    th_is_late_in = fields.Boolean('Late Attendance', compute='compute_th_is_late_in', store=True)

    @api.depends('check_in')
    def compute_th_is_late_in(self):
        for rec in self:
            # Kiểm tra check_in có giá trị trước khi sử dụng
            if not rec.check_in:
                rec.th_is_late_in = False
                rec.th_over_time = False
                continue
            employee = rec.employee_id
            th_spec_att = employee.th_spec_att_id
            th_date_accept = employee.th_date_accept
            th_rounding_end_date = employee.th_rounding_end_date
            check_in_date = (rec.check_in + timedelta(hours=7)).date()

            # Xác định hiệu lực của chế độ làm tròn
            is_round_active = bool(th_spec_att and th_date_accept and th_date_accept <= check_in_date and (not th_rounding_end_date or check_in_date <= th_rounding_end_date))
            subtraction_time = (th_spec_att.th_time_is_late or th_spec_att.th_time or 0) if is_round_active else 0
            if rec.check_in.weekday() == 5:
                subtraction_time = subtraction_time/2
            if is_round_active and subtraction_time > 0:
                specified_hours = rec.check_in
                is_late = False
                th_over_time = False
                if rec.check_in <= rec.check_in.replace(hour=1, minute=0,second=0) or (rec.check_in.replace(hour=5, minute=0,second=0) < rec.check_in <= rec.check_in.replace(hour=6, minute=0, second=0)):
                    is_late = False
                else:
                    if rec.check_in.replace(hour=1, minute=0,second=0) <= rec.check_in < rec.check_in.replace(hour=5, minute=0,second=0):
                        specified_hours = rec.check_in.replace(hour=1, minute=0,second=0)
                    elif rec.check_in.replace(hour=6, minute=0,second=0) <= rec.check_in < rec.check_in.replace(hour=10, minute=0,second=0):
                        specified_hours = rec.check_in.replace(hour=6, minute=0,second=0)
                    late_time = rec.check_in - specified_hours
                    if late_time and int(late_time.seconds/60) > subtraction_time:
                        is_late = True
                        th_over_time = True
                    if late_time and int(late_time.seconds/60) <= subtraction_time:
                        is_late = False
                    if late_time and int(late_time.seconds/60) <= subtraction_time and not rec.th_is_morning_att:
                        morning_attendance = self.env['hr.attendance'].search([('th_attendance_date','=',rec.th_attendance_date),('th_ern','=',rec.th_ern),('th_is_morning_att','=',True)])
                        if morning_attendance.check_in and morning_attendance.check_in > rec.check_in.replace(hour=1, minute=0,second=0) :
                            late_morning = morning_attendance.check_in - rec.check_in.replace(hour=1, minute=0,second=0)
                            try:
                                if int((late_morning + late_time).seconds/60) > subtraction_time:
                                    if int(late_morning.seconds/60) > subtraction_time/2:
                                        morning_attendance.th_is_late_in = True
                                    if int(late_time.seconds/60) > subtraction_time/2:
                                        is_late = True
                                    if int(late_morning.seconds/60) > subtraction_time and int(late_time.seconds/60) > subtraction_time:
                                        is_late = True
                                        th_over_time = True
                                        morning_attendance.th_is_late_in = True
                                        morning_attendance.th_over_time = True
                                else:
                                    is_late = False
                            except AccessError as e:
                                print(e)
                        else:
                            is_late = is_late
                            th_over_time = th_over_time
                rec.th_is_late_in = is_late
                rec.th_over_time = th_over_time
            else:
                rec.th_is_late_in = True if rec.check_in and ((rec.check_in.replace(hour=1, minute=0,second=0) < rec.check_in < rec.check_in.replace(hour=5, minute=0, second=0))
                                                              or (rec.check_in.replace(hour=6, minute=0,second=0) < rec.check_in < rec.check_in.replace(hour=10, minute=0, second=0))) \
                    else False
                rec.th_over_time = True if rec.check_in and ((rec.check_in.replace(hour=1, minute=0,second=0) < rec.check_in < rec.check_in.replace(hour=5, minute=0, second=0))
                                                              or (rec.check_in.replace(hour=6, minute=0,second=0) < rec.check_in < rec.check_in.replace(hour=10, minute=0, second=0))) \
                    else False


    # Đổi tên hàm do trùng tên với hàm của base
    @api.depends('check_in', 'check_out', 'employee_id')
    def _th_compute_worked_hours(self):
        saturday = 5
        sunday = 6
        for attendance in self:
            if attendance.check_out and attendance.check_in:
                check_out = attendance.check_out + relativedelta(hours=7)
                check_in = attendance.check_in + relativedelta(hours=7)

                sunday_half_am, sunday_half_pm, saturday_all, sunday_all = [], [], [], []

                wf_leaves = self.env['hr.leave'].get_work_days_compensate_for_holidays(check_in)
                for wf_leave in wf_leaves:
                    if wf_leave['th_wfl_work_date'].weekday() == saturday and wf_leave['th_wfl_select_session'] != 'am':
                        saturday_all.append(wf_leave['th_wfl_work_date'])
                    if wf_leave['th_wfl_work_date'].weekday() == sunday:
                        if wf_leave['th_wfl_select_session'] == 'all':
                            sunday_all.append(wf_leave['th_wfl_work_date'])
                        if wf_leave['th_wfl_select_session'] == 'pm':
                            sunday_half_pm.append(wf_leave['th_wfl_work_date'])
                        if wf_leave['th_wfl_select_session'] == 'am':
                            sunday_half_am.append(wf_leave['th_wfl_work_date'])

                # Xác định ngày thứ Bảy không làm bù cả ngày (chỉ làm buổi sáng)
                is_sat_half = (check_out.weekday() == check_in.weekday() == saturday) and check_out.date() not in saturday_all
                if is_sat_half:
                    if check_out.hour >= 12:
                        check_out = check_out.replace(hour=12, minute=0, second=0)

                # Kiểm tra chế độ làm tròn giờ vào (check_in) cho nhân viên
                employee = attendance.employee_id
                th_spec_att = employee.th_spec_att_id
                th_date_accept = employee.th_date_accept
                th_rounding_end_date = employee.th_rounding_end_date
                att_date = check_in.date()

                # Xác định có được hưởng chế độ làm tròn hay không
                is_round_active = False
                if th_spec_att and th_date_accept and th_date_accept <= att_date and (not th_rounding_end_date or att_date <= th_rounding_end_date):
                    is_round_active = True

                late_minutes = (th_spec_att.th_time_is_late or th_spec_att.th_time or 0) if is_round_active else 0
                # Thứ 7 thông thường giảm một nửa thời gian cho phép đi muộn
                if is_sat_half and late_minutes > 0:
                    late_minutes = late_minutes / 2

                # Chuẩn hóa và làm tròn giờ check_in:
                # Ca sáng: chuẩn 08:00
                if check_in.hour < 8:
                    check_in = check_in.replace(hour=8, minute=0, second=0)
                elif 8 <= check_in.hour < 12:
                    # Nếu đi muộn trong khoảng cho phép, làm tròn về 08:00
                    morning_standard = check_in.replace(hour=8, minute=0, second=0)
                    if late_minutes > 0 and check_in <= morning_standard + timedelta(minutes=late_minutes):
                        check_in = morning_standard

                # Ca chiều: chuẩn 13:00
                if 12 <= check_in.hour < 13:
                    check_in = check_in.replace(hour=13, minute=0, second=0)
                elif 13 <= check_in.hour < 17:
                    # Nếu đi muộn ca chiều trong khoảng cho phép, làm tròn về 13:00
                    afternoon_standard = check_in.replace(hour=13, minute=0, second=0)
                    if late_minutes > 0 and check_in <= afternoon_standard + timedelta(minutes=late_minutes):
                        check_in = afternoon_standard

                if 12 <= check_out.hour < 13:
                    check_out = check_out.replace(hour=12, minute=0, second=0)
                if check_out.hour >= 17:
                    check_out = check_out.replace(hour=17, minute=0, second=0)

                # Tính tổng giờ làm việc
                worked_hours = ((check_out - check_in).total_seconds() / 3600.0) - 1 if check_in.hour < 12 and check_out.hour >= 13 else (check_out - check_in).total_seconds() / 3600.0
                th_attendance_type = True if attendance.employee_id.th_attendance_type and attendance.employee_id.th_attendance_type == 'two_times' else False
                if not th_attendance_type:
                    worked_hours = 0 if worked_hours < 0 else worked_hours if worked_hours <= 4 else 4

                # Tính số ngày công
                worked_number = round(worked_hours / 8, 2) if worked_hours > 0 else 0

                # Thứ 7 không làm bù và CN có làm bù nửa ngày (tối đa 0.5 công)
                if ((check_out.weekday() == check_in.weekday() == saturday) and not check_out.date() in saturday_all) or \
                        ((check_out.weekday() == check_in.weekday() == sunday) and (
                                check_out.date() in sunday_half_am or check_out.date() in sunday_half_pm)):
                    worked_number = worked_number if worked_number < 0.5 else 0.5

                # Thứ 7 bù buổi chiều và CN bù cả ngày (tối đa 1.0 công)
                if ((check_out.weekday() == check_in.weekday() == saturday) and check_out.date() in saturday_all) or \
                        ((check_out.weekday() == check_in.weekday() == sunday) and check_out.date() in sunday_all):
                    worked_number = worked_number if worked_number < 1 else 1

                attendance.th_work_numbers = worked_number
            else:
                attendance.worked_hours = False
                attendance.th_work_numbers = 0

    @api.constrains('check_in', 'check_out', 'employee_id')
    def _check_validity(self):
        if self.env.context.get('skip_attendance_check'):
            return

    def _run_vacuum_invalid_attendance(self):
        pass
        # # Deactive all attendance check_in beetween 17 and 23
        # # Deactive all attendance Saturday Check-in between 12 and 23
        # sql = """
        #     update hr_attendance
        #     set active=false
        #     where (extract(hour from check_in) between 10 and 16) or (EXTRACT(isodow from th_attendance_date) = 6 and extract(hour from check_in) between 5 and 16)
        # """
        # self.env.cr.execute(sql)
