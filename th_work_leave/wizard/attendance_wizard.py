from odoo import api, fields, models
from datetime import timedelta, datetime, date
import calendar
from dateutil.relativedelta import relativedelta
from decimal import Decimal, ROUND_HALF_UP

class ThAttendanceWizard(models.TransientModel):
    _name = "th.attendance.wizard"
    _description = "Kiểm tra công"

    th_month = fields.Selection(
        [('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'), ('5', 'May'), ('6', 'June'),
         ('7', 'July'), ('8', 'August'), ('9', 'September'), ('10', 'October'), ('11', 'November'),
         ('12', 'December'), ], string="Month")
    th_year = fields.Integer(string='Year', required=True, )
    preview = fields.Html(compute='_compute_preview',
                          sanitize=False,
                          sanitize_tags=False,
                          sanitize_attributes=False,
                          sanitize_style=False,
                          sanitize_form=False,
                          strip_style=False,
                          strip_classes=False)

    @api.model
    def default_get(self, fields):
        result = super(ThAttendanceWizard, self).default_get(fields)
        result['th_month'] = str(date.today().month)
        result['th_year'] = date.today().year
        return result

    def get_data_work_numbers(self, user, date, th_calendar):
        saturday = 5
        sunday = 6
        work_all_day = 1
        data = {}
        time_off_days = []
        wfh = []
        number_of_holidays = 0
        total_work_number = 0
        public_holiday = []
        offset_date = []
        number_of_working_days = 0
        sunday_half_am, sunday_half_pm, saturday_all, sunday_all = [], [], [], []
        wf_leaves = self.get_work_days_compensate_for_holidays(date)
        th_employee = user.employee_id
        compensated_dates = self.env['th.work.for.leave'].search_read([], ['th_compensated_date', 'th_work_day'])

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

        for cal in th_calendar:
            for c in cal:
                if c != 0:
                    date_replace = date.replace(day=c)
                    max_day = 1

                    # Nếu ko phải thứ 7 và CN + 1
                    # Nếu thứ 7 có bù(ko phải sáng) và cn bù cả ngày  + 1
                    if ((date_replace.weekday() != sunday and date_replace.weekday() != saturday) or
                            (date_replace.weekday() == saturday and date_replace in saturday_all) or
                            (date_replace.weekday() == sunday and date_replace in sunday_all)):
                        number_of_working_days += work_all_day

                    # Nếu thứ 7 + 0.5
                    # Nếu thứ 7 có bù(sáng) hoặc ko bù và cn bù nửa ngày  + 0.5
                    if ((date_replace.weekday() == saturday and not date_replace in saturday_all) or
                            (date_replace.weekday() == sunday and date_replace in sunday_half_am + sunday_half_pm)):
                        number_of_working_days += work_all_day / 2
                        max_day = work_all_day / 2

                    attendances = self.env['hr.attendance'].search([('employee_id', '=', th_employee.id), ('th_attendance_date', '=', date_replace), ('state', '=', 'approved')])
                    afternoon_saturday = attendances.filtered(lambda d: not d.th_is_morning_att)
                    work_number = float(Decimal(sum(attendances.mapped('th_work_numbers'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                    add_time = th_employee.th_spec_att_id.th_time if th_employee.th_spec_att_id else False
                    late_time = th_employee.th_spec_att_id.th_time_is_late if th_employee.th_spec_att_id else False
                    th_date_accept = th_employee.th_date_accept
                    th_rounding_end_date = th_employee.th_rounding_end_date
                    if add_time and th_date_accept and th_date_accept <= date_replace and (not th_rounding_end_date or date_replace <= th_rounding_end_date):
                        # Cho phép làm tròn công đối với chế độ thai sản khi chấm online (WFH)
                        if not attendances.filtered(lambda rec: rec.th_att_code == 'WFH') or th_employee.th_spec_att_id.th_type == 'maternity':
                            check_time_late = float(Decimal((late_time if late_time else add_time) / (480 if date_replace.weekday() != saturday  or (date_replace.weekday() == saturday and date_replace in saturday_all) else 960)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) + work_number
                            work_add_time = float(Decimal(add_time / (480 if date_replace.weekday() != saturday or (date_replace.weekday() == saturday and date_replace in saturday_all) else 960)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) + work_number

                            if max_day == work_all_day / 2:
                                if th_employee.th_attendance_type == 'four_times':
                                    work_add_time = work_add_time if check_time_late >= work_all_day/2 else work_number

                                elif th_employee.th_attendance_type == 'two_times':
                                    work_add_time = work_add_time if check_time_late >= work_all_day/2 else work_number

                            if max_day == work_all_day:
                                if th_employee.th_attendance_type == 'four_times':
                                    work_add_time = work_add_time if check_time_late >= work_all_day else work_number

                                elif th_employee.th_attendance_type == 'two_times':
                                    work_add_time = work_add_time if check_time_late >= work_all_day else work_number

                            if attendances and date_replace.weekday() == saturday or (len(attendances) >= work_all_day and 0 < work_number <= work_all_day/2):
                                work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day else work_all_day
                                if date_replace not in saturday_all:
                                    work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day / 2 else work_all_day / 2

                            elif date_replace.weekday() != sunday and attendances and work_number > 0:
                                work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day else work_all_day
                            elif not attendances:
                                work_number = 0

                    if attendances.filtered(lambda a: a.th_att_code == self.env['ir.config_parameter'].sudo().get_param('th_kiosk_att')):
                        wfh.append(c)

                    hr_leaves = self.env['th.used.time.off'].search([('th_employee_id', '=', th_employee.id), ('th_date', '=', date_replace)]).filtered(lambda l: l.th_leave_type_id.th_pay_wage)
                    num_leave = 0.0
                    for hr_leave in hr_leaves:
                        if len(attendances) == 1:
                            if attendances.th_is_morning_att and hr_leave.th_session_type == 'half' and hr_leave.th_session == 'am':
                                num_leave = 0
                            elif not attendances.th_is_morning_att and hr_leave.th_session_type == 'half' and hr_leave.th_session == 'pm':
                                num_leave = 0
                            else:
                                num_leave = work_all_day if hr_leave.th_number_of_days > work_all_day else hr_leave.th_number_of_days
                        if len(attendances) > 1 or len(attendances) == 0:
                            num_leave = work_all_day if hr_leave.th_number_of_days > work_all_day else hr_leave.th_number_of_days
                        if len(hr_leaves) > 1:
                            num_leave += num_leave
                    if hr_leaves:
                        time_off_days.append(c)

                    num_leave = num_leave if num_leave < work_all_day else work_all_day
                    if num_leave < 1:
                        if date_replace.weekday() == saturday:
                            if not afternoon_saturday and date_replace not in saturday_all:
                                data[c] = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number
                                work_number = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number
                            elif not afternoon_saturday and date_replace in saturday_all:
                                data[c] = 1.0 if work_number + num_leave > 1 else num_leave + work_number
                                work_number = 1.0 if work_number + num_leave > 1 else num_leave + work_number
                            elif afternoon_saturday and (date_replace in saturday_all):
                                data[c] = 1.0 if work_number + num_leave > 1 else num_leave + work_number
                                work_number = 1.0 if work_number + num_leave > 1 else num_leave + work_number
                            elif afternoon_saturday and (date_replace not in saturday_all) and not num_leave:
                                data[c] = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number
                                work_number = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number
                            elif afternoon_saturday and num_leave:
                                data[c] = work_number

                        elif date_replace.weekday() == sunday and date_replace in sunday_half_am + sunday_half_pm:
                            data[c] = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number
                            work_number = 0.5 if work_number + num_leave > 0.5 else num_leave + work_number

                        elif date_replace.weekday() == sunday and date_replace in sunday_all:
                            data[c] = 1.0 if work_number + num_leave > work_all_day else num_leave + work_number
                            work_number = 1.0 if work_number + num_leave > work_all_day else num_leave + work_number
                        elif date_replace.weekday() == sunday:
                            data[c] = 0.0
                            work_number = 0.0
                        else:
                            data[c] = 1.0 if work_number + num_leave > work_all_day else num_leave + work_number
                            work_number = 1.0 if work_number + num_leave > work_all_day else num_leave + work_number
                    else:
                        data[c] = num_leave
                        work_number = num_leave

                    # check xem có ngày nghỉ lễ
                    for holiday in self.env['resource.calendar.leaves'].search([('resource_id', '=', False)]):
                        hol_date_from = holiday.date_from.date()
                        hol_date_to = holiday.date_to.date()
                        if (date_replace.year == hol_date_from.year or date_replace.year == hol_date_to.year) and hol_date_from <= date_replace <= hol_date_to:
                            if ((th_employee.th_state == 'official_staff' and th_employee.th_employee_official_promotion_date and
                                th_employee.th_employee_official_promotion_date < hol_date_from) or
                                (th_employee.th_state == 'official_staff' and th_employee.th_employee_official_promotion_date and
                                 th_employee.th_employee_official_probationary_date < hol_date_from) or
                                (th_employee.th_state == 'on_maternity' and th_employee.th_maternity_leave_end_date and
                                 th_employee.th_maternity_leave_end_date < hol_date_to) or
                                (th_employee.th_employee_quit_date and th_employee.th_employee_quit_date > holiday.date_from.date() and
                                 th_employee.th_state == 'employee_quit') or
                                (user.employee_id.th_employee_official_probationary_date and user.employee_id.th_employee_official_probationary_date < holiday.date_from.date()
                                 and user.employee_id.th_state == 'probationary')) and date_replace.weekday() != sunday:
                                # điều kiện nếu thực tập không hưởng ngày nghỉ lễ
                                is_quit_no_probation = (
                                    th_employee.th_state == 'employee_quit' and
                                    th_employee.th_joined_date and
                                    th_employee.th_employee_quit_date and
                                    not th_employee.th_employee_official_probationary_date
                                )
                                if date_replace.weekday() != sunday and date_replace.weekday() != saturday and not is_quit_no_probation:
                                    data[c] = 1
                                    work_number = 0
                                    total_work_number += 1
                                elif date_replace.weekday() == saturday and not is_quit_no_probation:
                                    data[c] = 0.5
                                    work_number = 0
                                    total_work_number += 0.5
                                else:
                                    data[c] = 0.0
                                    work_number = 0
                                public_holiday.append(c)

                        for compensated_date in compensated_dates:
                            if date_replace == compensated_date['th_compensated_date'] and holiday.th_calendar_wfl_ids.filtered(lambda w: w.th_compensated_date == date_replace):
                                if date_replace == compensated_date['th_compensated_date']:
                                    date_work = data[c] - compensated_date['th_work_day'] if data[c] - compensated_date['th_work_day'] >= 0 else 0.0
                                    total_work_number -= date_work if date_work > 0 else data[c]
                                    number_of_working_days -= compensated_date['th_work_day']
                                    data[c] = date_work

                        # Bù 1 cả ngày
                        if date_replace.weekday() == sunday and date_replace in sunday_all and th_employee.th_joined_date \
                                and th_employee.th_joined_date < holiday.date_from.date() \
                                and th_employee.th_state != 'collaborators' and th_employee.th_state != 'intern':
                            offset_date.append(c)

                            # Bù nửa ngày
                        if ((date_replace.weekday() == saturday and date_replace in saturday_all) or
                                (date_replace.weekday() == sunday and date_replace in sunday_half_pm) or
                                (date_replace.weekday() == sunday and date_replace in sunday_half_am)) and th_employee.th_joined_date and th_employee.th_joined_date < holiday.date_from.date() and th_employee.th_state != 'collaborators' and th_employee.th_state != 'intern':
                            offset_date.append(c)

                    total_work_number += work_number

        data['total'] = float(Decimal(total_work_number).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        return data, time_off_days, wfh, public_holiday, number_of_working_days, offset_date

    @api.depends('th_month', 'th_year')
    def _compute_preview(self):
        """ compute a qweb based preview to display on the wizard """
        for wizard in self:
            if wizard.th_month:
                ir_ui_view = wizard.env['ir.ui.view']
                date = fields.Date.today().replace(day=1, month=int(wizard.th_month), year=int(wizard.th_year))
                th_calendar = calendar.monthcalendar(date.year, date.month)
                data, time_off_days, wfh, public_holiday, number_of_working_days, offset_date = self.get_data_work_numbers(user=self.env.user, date=date, th_calendar=th_calendar)
                wizard.preview = ir_ui_view._render_template(
                    'th_work_leave.th_work_numbers',
                    {'body': th_calendar, 'datas': data,
                     'time_off': ', '.join(str(g) for g in time_off_days),
                     'time_off_days': time_off_days,
                     'wfh': wfh,
                     'number_of_working_days': number_of_working_days,
                     'public_holiday': public_holiday,
                     'offset_date': offset_date,
                     })
            else:
                wizard.preview = False

    def get_work_days_compensate_for_holidays(self, date):
            this_year_first_day = date.replace(day=1, month=1)
            this_year_last_day = date.replace(day=31, month=12)
            calendar_leave_ids = self.env['resource.calendar.leaves'].sudo().search([('th_work_for_leave_state', '=', True)]).mapped('id')
            offset_day = []
            if not calendar_leave_ids:
                return offset_day
            for record in calendar_leave_ids:
                work_for_leaves = self.env['th.work.for.leave'].sudo().search(
                    [
                        ('th_calendar_leave_id', '=', record),
                        ('th_wfl_date', '>=', this_year_first_day),
                        ('th_wfl_date', '<=', this_year_last_day),
                     ])

                if work_for_leaves:
                    for rec in work_for_leaves:
                        offset_day += [{
                            'th_wfl_work_date': rec.th_wfl_date,  # dd/mm/yy Ngày bù
                            'th_wfl_work_hours': rec.th_work_hours,  # Giờ công(bù)
                            'th_wfl_workday': rec.th_work_day,  # Ngày công(bù)
                            'th_wfl_select_session': rec.th_wfl_select_session,  # Phiên làm việc
                        }]
            return offset_day
