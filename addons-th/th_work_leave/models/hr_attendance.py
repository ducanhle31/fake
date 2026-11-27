# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, Command, _, exceptions
from lxml import etree
from odoo.tools import format_datetime
from datetime import datetime, timedelta, date
from pytz import HOUR, timezone, UTC
from odoo.exceptions import ValidationError, AccessError
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)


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
                                _logger.exception('%s', e)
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

    @api.model
    def _th_calc_raw_worked_hours(self, check_in_dt, check_out_dt, is_two_times=False):
        """
        Tính số giờ làm việc thực tế (chưa làm tròn) sau khi áp dụng khung giờ làm việc chuẩn:
        - Ca sáng: 8:00 - 12:00
        - Ca chiều: 13:00 - 17:00
        """
        if not check_in_dt or not check_out_dt:
            return 0.0
        check_out = check_out_dt + relativedelta(hours=7)
        check_in = check_in_dt + relativedelta(hours=7)

        if check_in.hour < 8:
            check_in = check_in.replace(hour=8, minute=0, second=0)
        elif 12 <= check_in.hour < 13:
            check_in = check_in.replace(hour=13, minute=0, second=0)

        if 12 <= check_out.hour < 13:
            check_out = check_out.replace(hour=12, minute=0, second=0)
        elif check_out.hour >= 17:
            check_out = check_out.replace(hour=17, minute=0, second=0)

        wh = ((check_out - check_in).total_seconds() / 3600.0) - 1 if check_in.hour < 12 and check_out.hour >= 13 else (check_out - check_in).total_seconds() / 3600.0
        if not is_two_times:
            wh = 0.0 if wh < 0 else wh if wh <= 4.0 else 4.0
        else:
            wh = max(0.0, wh)
        return wh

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

                # Hạn mức thời gian đi muộn/thiếu giờ tối đa cho phép trong ngày (th_time_is_late)
                allowed_late_minutes = (th_spec_att.th_time_is_late or th_spec_att.th_time or 0) if is_round_active else 0
                # Quỹ thời gian được bù / làm tròn tối đa trong ngày (th_time)
                round_minutes = (th_spec_att.th_time or 0) if is_round_active else 0

                # Thứ 7 giảm một nửa thời gian làm tròn và bù công
                if is_sat_half:
                    allowed_late_minutes = allowed_late_minutes / 2.0
                    round_minutes = round_minutes / 2.0

                if check_in.hour < 8:
                    check_in = check_in.replace(hour=8, minute=0, second=0)
                elif 12 <= check_in.hour < 13:
                    check_in = check_in.replace(hour=13, minute=0, second=0)

                if 12 <= check_out.hour < 13:
                    check_out = check_out.replace(hour=12, minute=0, second=0)
                elif check_out.hour >= 17:
                    check_out = check_out.replace(hour=17, minute=0, second=0)

                worked_hours = ((check_out - check_in).total_seconds() / 3600.0) - 1 if check_in.hour < 12 and check_out.hour >= 13 else (check_out - check_in).total_seconds() / 3600.0
                th_attendance_type = True if attendance.employee_id.th_attendance_type and attendance.employee_id.th_attendance_type == 'two_times' else False
                if not th_attendance_type:
                    # Nhân viên chấm 4 lần: mỗi bản ghi tối đa 1 ca = 4 giờ = 0.5 công
                    worked_hours = 0 if worked_hours < 0 else worked_hours if worked_hours <= 4 else 4

                raw_worked_number = round(worked_hours / 8, 2) if worked_hours > 0 else 0
                worked_number = raw_worked_number

                # Thứ 7 không làm bù và CN có làm bù nửa ngày (tối đa 0.5 công)
                if ((check_out.weekday() == check_in.weekday() == saturday) and not check_out.date() in saturday_all) or \
                        ((check_out.weekday() == check_in.weekday() == sunday) and (
                                check_out.date() in sunday_half_am or check_out.date() in sunday_half_pm)):
                    worked_number = worked_number if worked_number < 0.5 else 0.5

                # Thứ 7 bù buổi chiều và CN bù cả ngày (tối đa 1.0 công)
                if ((check_out.weekday() == check_in.weekday() == saturday) and check_out.date() in saturday_all) or \
                        ((check_out.weekday() == check_in.weekday() == sunday) and check_out.date() in sunday_all):
                    worked_number = worked_number if worked_number < 1 else 1

                # Áp dụng làm tròn cho thứ 2 đến thứ 7, không áp dụng cho chủ nhật
                if is_round_active and round_minutes > 0 and check_in.weekday() in range(6):
                    if th_attendance_type:
                        # Chế độ chấm công 2 lần (1 bản ghi/ngày)
                        session_max_work = 0.5 if is_sat_half else 1.0
                        session_standard_hours = 4.0 if is_sat_half else 8.0
                        missing_hours = max(0.0, session_standard_hours - worked_hours)
                        allowed_late_hours = allowed_late_minutes / 60.0
                        round_hours = round_minutes / 60.0

                        if missing_hours <= allowed_late_hours:
                            compensated_hours = min(missing_hours, round_hours)
                            worked_number = round(min(session_max_work, (worked_hours + compensated_hours) / 8.0), 2)
                        else:
                            worked_number = raw_worked_number
                    else:
                        # Chế độ chấm công 4 lần (2 bản ghi/ngày)
                        if is_sat_half:
                            # Thứ 7 không làm bù: chỉ làm ca sáng (tối đa 0.5 công)
                            missing_hours = max(0.0, 4.0 - worked_hours)
                            allowed_late_hours = allowed_late_minutes / 60.0
                            round_hours = round_minutes / 60.0

                            if missing_hours <= allowed_late_hours:
                                compensated_hours = min(missing_hours, round_hours)
                                worked_number = round(min(0.5, (worked_hours + compensated_hours) / 8.0), 2)
                            else:
                                worked_number = raw_worked_number
                        else:
                            att_real_id = attendance._origin.id if attendance._origin else False
                            domain_exclude = [('id', '!=', att_real_id)] if att_real_id else []

                            other_att = self.env['hr.attendance'].search([
                                ('employee_id', '=', attendance.employee_id.id),
                                ('th_attendance_date', '=', attendance.th_attendance_date),
                                ('th_is_morning_att', '!=', attendance.th_is_morning_att),
                                ('state', '!=', 'refused'),
                            ] + domain_exclude, limit=1)

                            allowed_late_hours = allowed_late_minutes / 60.0
                            round_hours = round_minutes / 60.0

                            if other_att and other_att.check_in and other_att.check_out:
                                # Đã có đủ cả 2 ca trong ngày: xác định giờ làm thực tế của từng ca
                                other_wh = self._th_calc_raw_worked_hours(other_att.check_in, other_att.check_out, False)
                                if attendance.th_is_morning_att:
                                    wh_am = worked_hours
                                    wh_pm = other_wh
                                else:
                                    wh_am = other_wh
                                    wh_pm = worked_hours

                                missing_am = max(0.0, 4.0 - wh_am)
                                missing_pm = max(0.0, 4.0 - wh_pm)
                                total_missing = missing_am + missing_pm

                                # Điều kiện: tổng thời gian thiếu cả ngày không vượt quá hạn mức cho phép
                                if total_missing <= allowed_late_hours:
                                    # Ưu tiên bù hết vào ca sáng trước
                                    comp_am = min(missing_am, round_hours)
                                    # Quỹ làm tròn còn lại dành cho ca chiều
                                    remaining_round = max(0.0, round_hours - comp_am)
                                    comp_pm = min(missing_pm, remaining_round)

                                    if attendance.th_is_morning_att:
                                        worked_number = round(min(4.0, wh_am + comp_am) / 8.0, 2)
                                    else:
                                        worked_number = round(min(4.0, wh_pm + comp_pm) / 8.0, 2)
                                else:
                                    # Tổng thời gian thiếu cả ngày vượt quá thời gian được phép đi muộn:
                                    # Hủy làm tròn cả 2 ca, tính theo giờ thực tế
                                    worked_number = raw_worked_number
                            else:
                                # Trong ngày chỉ mới có 1 ca duy nhất hoặc chưa đủ cả 2 ca (ngày thường T2 - T6):
                                # Giữ nguyên số công thực tế, không làm tròn:
                                # - Nghỉ ca chiều (chỉ đi làm ca sáng): ca sáng không được làm tròn, tính đúng công thực tế.
                                # - Nghỉ ca sáng (chỉ đi làm ca chiều): ca chiều không được làm tròn, tính đúng công thực tế.
                                # - Khi cả 2 ca được chấm đủ trong ngày,sẽ tự động bù ưu tiên cho ca sáng trước.
                                worked_number = raw_worked_number

                attendance.th_work_numbers = worked_number
            else:
                attendance.worked_hours = False
                attendance.th_work_numbers = 0

    def _th_trigger_sibling_recompute(self):
        """
        Sau khi lưu bản ghi chấm công 4 lần, trigger recompute bản ghi ca còn lại trong cùng ngày.
        """
        if self.env.context.get('skip_sibling_recompute'):
            return
        four_times_recs = self.filtered(
            lambda a: a.employee_id.th_attendance_type == 'four_times'
                and a.employee_id.th_spec_att_id
                and a.check_in and a.check_out
        )
        if not four_times_recs:
            return
        sibling_ids = []
        for att in four_times_recs:
            sibling = self.env['hr.attendance'].search([
                ('employee_id', '=', att.employee_id.id),
                ('th_attendance_date', '=', att.th_attendance_date),
                ('th_is_morning_att', '!=', att.th_is_morning_att),
                ('state', '!=', 'refused'),
                ('id', '!=', att.id),
            ], limit=1)
            if sibling:
                sibling_ids.append(sibling.id)
        if sibling_ids:
            # Invalidate compute cache của các bản ghi ca kia để trigger recompute
            siblings = self.env['hr.attendance'].browse(set(sibling_ids)).exists()
            siblings.invalidate_recordset(['th_work_numbers'])
            siblings._th_compute_worked_hours()

    @api.model_create_multi
    def create(self, vals_list):
        result = super(HrAttendance, self).create(vals_list)
        # Trigger recompute ca kia sau khi tạo bản ghi mới (để ca sáng được cập nhật khi ca chiều vừa tạo)
        result._th_trigger_sibling_recompute()
        return result

    def write(self, vals):
        result = super(HrAttendance, self).write(vals)
        # Trigger recompute ca kia nếu check_in, check_out hoặc state thay đổi
        if any(f in vals for f in ('check_in', 'check_out', 'state', 'employee_id')):
            self._th_trigger_sibling_recompute()
        return result

    def unlink(self):
        # Bỏ qua tìm và recompute sibling nếu đang trong luồng sync tự động từ máy chấm công
        if self.env.context.get('skip_attendance_check') or self.env.context.get('skip_sibling_recompute'):
            return super(HrAttendance, self).unlink()

        # Tìm các bản ghi ca còn lại trước khi xóa để recompute sau khi xóa
        four_times_recs = self.filtered(
            lambda a: a.employee_id.th_attendance_type == 'four_times'
                and a.employee_id.th_spec_att_id
        )
        sibling_ids = []
        for att in four_times_recs:
            sibling = self.env['hr.attendance'].search([
                ('employee_id', '=', att.employee_id.id),
                ('th_attendance_date', '=', att.th_attendance_date),
                ('th_is_morning_att', '!=', att.th_is_morning_att),
                ('state', '!=', 'refused'),
                ('id', 'not in', self.ids),
            ], limit=1)
            if sibling:
                sibling_ids.append(sibling.id)

        result = super(HrAttendance, self).unlink()

        if sibling_ids:
            siblings = self.env['hr.attendance'].browse(set(sibling_ids)).exists()
            siblings.invalidate_recordset(['th_work_numbers'])
            siblings._th_compute_worked_hours()
        return result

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
