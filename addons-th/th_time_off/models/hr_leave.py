from collections import defaultdict
from datetime import datetime, timedelta, time
from pytz import timezone, UTC
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError, ValidationError
from lxml import etree
from dateutil.relativedelta import relativedelta
from odoo.addons.resource.models.resource import HOURS_PER_DAY
from odoo import api, fields, models, tools, SUPERUSER_ID
from odoo.tools.safe_eval import pytz


class ThLeaveType(models.Model):
    _inherit = 'hr.leave'

    state = fields.Selection(selection_add=[('validate2', 'Đã duyệt lần 1'), ('validate',)], ondelete={'validate2': 'cascade'}, tracking=False)
    th_reason_refuse = fields.Text('Reason refuses')
    th_allocation_number_of_days = fields.Float(string="The number of days allocated",
                                                compute="_compute_th_allocation_number_of_days")
    th_remaining_number_of_days = fields.Float(string="Remaining day(s)",
                                               compute="_compute_th_remaining_number_of_days")
    th_used_time_off = fields.Many2many('th.used.time.off', string='Leave', compute="_compute_th_used_time_off")
    th_used_time_off_month_ids = fields.Many2many('th.used.time.off', string='Nghỉ phép trong tháng', compute="_compute_th_used_time_off_month")
    th_count_member_selected = fields.Boolean(string='count member', compute="_compute_count_member")
    th_holiday_status_name = fields.Char(string=' ', compute="_compute_th_holiday_status_name")
    th_requires_allocation = fields.Selection(related="holiday_status_id.th_check_type")
    th_total_leave_of_this_year = fields.Float(compute="_compute_th_total_leave_of_this_year")
    name = fields.Char('Reason', compute='_compute_description', inverse='_inverse_description',
                       search='_search_description', compute_sudo=False, required=True)
    employee_ids = fields.Many2many(groups="base.group_user")
    th_manager_need_approve_ids = fields.Many2many('res.users',
                                                   compute='_compute_th_manager_need_approve_ids',
                                                   store=True,
                                                   precompute=False,
                                                   string='Quản lý cần phê duyệt')

    @api.depends('employee_id', 'holiday_status_id')
    def _compute_th_total_leave_of_this_year(self):
        for rec in self:
            start_date = datetime.combine(fields.Date.today().replace(day=1, month=1, year=rec.date_from.year), time.min)
            end_date = datetime.combine(fields.Date.today().replace(day=31, month=12, year=rec.date_from.year), time.max)
            total = sum(
                self.env['hr.leave'].search(
                    [('employee_id', '=', rec.employee_id.id), ('holiday_status_id', '=', rec.holiday_status_id.id),
                     ('state', '=', 'validate'), ('date_from', '>', start_date), ('date_from', '<', end_date)]).mapped('number_of_days'))
            rec.th_total_leave_of_this_year = total

    @api.depends('holiday_status_id')
    def _compute_th_holiday_status_name(self):
        for rec in self:
            rec.th_holiday_status_name = rec.holiday_status_id.name

    @api.depends('holiday_status_id', 'employee_id')
    def _compute_th_used_time_off(self):
        for rec in self:
            start_date = datetime.combine(fields.Date.today().replace(day=1, month=1, year=rec.date_from.year), time.min)
            end_date = datetime.combine(fields.Date.today().replace(day=31, month=12, year=rec.date_from.year), time.max)
            used_time_off = self.env['th.used.time.off'].search(
                [('th_employee_id', '=', rec.employee_id.id), ('th_leave_type_id', '=', rec.holiday_status_id.id),
                 ('th_date', '>=', start_date), ('th_date', '<=', end_date)])
            rec.th_used_time_off = [(6, 0, used_time_off.ids)]

    @api.depends('holiday_status_id', 'employee_id')
    def _compute_th_used_time_off_month(self):
        for rec in self:
            if not rec.date_from:
                continue
            start_date = rec.date_from.replace(day=1)
            end_date = start_date + relativedelta(months=1, days=-1)
            start_of_month = datetime.combine(start_date, time.min)
            end_of_month = datetime.combine(end_date, time.max)
            time_off_month = self.env['th.used.time.off'].search(
                [('th_employee_id', '=', rec.employee_id.id), ('th_leave_type_id', '=', rec.holiday_status_id.id),
                 ('th_date', '>=', start_of_month), ('th_date', '<=', end_of_month)])
            rec.th_used_time_off_month_ids = [(6, 0, time_off_month.ids)]

    @api.depends('employee_id', 'holiday_status_id', 'date_from')
    def _compute_th_allocation_number_of_days(self):
        for rec in self:
            if not rec.date_from or not rec.employee_id or not rec.holiday_status_id:
                rec.th_allocation_number_of_days = 0
                continue
            start_date = datetime.combine(rec.date_from.replace(day=1, month=1), time.min)
            end_date = datetime.combine(rec.date_from.replace(day=31, month=12), time.max)
            allocations_is_paid_leave = self.env['hr.leave.allocation'].search(
                [('employee_id', '=', rec.employee_id.id),
                 ('state', '=', 'validate'), ('holiday_status_id.id', '=', rec.holiday_status_id.id),
                 ('holiday_status_id.th_check_type', '=', 'is_paid_leave'),
                 ('date_from', '>=', start_date),
                 ('date_to', '<=', end_date)])
            if allocations_is_paid_leave:
                total_allocation = sum(allocations_is_paid_leave.mapped('number_of_days_display'))
                # Lấy ngày lên chính thức của nhân viên làm mốc bắt đầu tính phép
                promotion_date = rec.employee_id.th_employee_official_promotion_date
                if not promotion_date:
                    # Nếu chưa có ngày lên chính thức, trả về tổng allocation gốc
                    rec.th_allocation_number_of_days = total_allocation
                    continue
                leave_month = rec.date_from.month
                leave_year = rec.date_from.year
                promo_month = promotion_date.month
                promo_year = promotion_date.year
                # Nếu nghỉ phép trước tháng lên chính thức trả về 0 ngày phép
                current_month = fields.Date.today().month
                if promo_year == leave_year:
                    # Nhân viên mới trong năm: không có phép dư, chỉ tính số tháng từ lúc lên chính thức
                    month_limit = leave_month - promo_month + 1
                else:
                    # Phép dư đầu năm = Tổng phân bổ hiện có - Các tháng đã qua của năm nay
                    carry_over = total_allocation - current_month
                    month_limit = carry_over + leave_month
                    
                # Giới hạn: không vượt quá tổng allocation (nếu tự cấp phát) và không âm
                rec.th_allocation_number_of_days = min(max(month_limit, 0), total_allocation)
            else:
                rec.th_allocation_number_of_days = 0

    @api.depends('employee_ids')
    def _compute_count_member(self):
        if len(self.employee_ids) > 1:
            for rec in self:
                rec.th_count_member_selected = True
        else:
            for rec in self:
                rec.th_count_member_selected = False

    @api.depends('employee_id', 'th_allocation_number_of_days', 'holiday_status_id', 'date_from')
    def _compute_th_remaining_number_of_days(self):
        for rec in self:
            start_date = datetime.combine(fields.Datetime.now().replace(day=1, month=1, year=rec.date_from.year), time.min)
            end_date = datetime.combine(fields.Datetime.now().replace(day=31, month=12, year=rec.date_from.year), time.max)
            th_allocation_number_of_days = rec.th_allocation_number_of_days
            allocations = self.env['hr.leave'].search(
                [('employee_id', '=', rec.employee_id.id), ('state', 'not in', ['refuse']),
                 ('holiday_status_id.th_check_type', '=', 'is_paid_leave'),
                 ('holiday_status_id', '=', rec.holiday_status_id.id),
                 ('date_from', '>=', start_date),
                 ('date_to', '<=', end_date)])

            rec.th_remaining_number_of_days = th_allocation_number_of_days - sum(
                allocations.mapped('number_of_days_display')) if allocations else rec.th_allocation_number_of_days

    #     Kiểm tra có ngày làm bù không
    def get_work_days_compensate_for_holidays(self, th_date):
        if not th_date:
            if not self.env.user.employee_id:
                raise ValidationError(_('Tài khoản của bạn chưa được liên kết với hồ sơ nhân viên. Vui lòng liên hệ với phòng nhân sự để tạo hồ sơ nhân viên trước khi gửi yêu cầu nghỉ.'))
            
        this_year_first_day = th_date.replace(day=1, month=1)
        this_year_last_day = th_date.replace(day=31, month=12)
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

    def check_offset_date(self, date_from, date_to, result):
        half_work_day = 0.5
        half_work_hours = 4
        saturday = 5
        sunday = 6

        selected_date_from = date_from.weekday()
        same_date = date_from.date() == date_to.date()
        offset_day = self.get_work_days_compensate_for_holidays(date_from)

        if offset_day:
            for record in offset_day:
                wfl_workday = record['th_wfl_workday']
                wfl_hours = record['th_wfl_work_hours']
                wfl_session = record['th_wfl_select_session']
                wfl_work_date = record['th_wfl_work_date']

                if same_date and date_from.date() == wfl_work_date:
                    # Ngày được chọn là chủ nhật hoặc thứ 7 ko bù vào sáng
                    if selected_date_from == sunday or (selected_date_from == saturday and wfl_session != 'am'):

                        if self.request_unit_hours:
                            # kiểm tra theo giờ
                            result = self.get_hours_offset(result, record, selected_date_from)

                        elif self.request_unit_half:
                            # Kiểm tra nghỉ nửa ngày
                            result = self.get_half_day_offset(result, record, selected_date_from)
                        else:
                            # Kiểm tra xem có phải bù cả ngày không
                            if wfl_session == 'all':
                                result['days'] = half_work_day * 2
                                result['hours'] = half_work_hours * 2
                            else:
                                result['days'] += wfl_workday if result['days'] + wfl_workday <= half_work_day * 2 else half_work_day * 2
                                result['hours'] += wfl_hours if result['hours'] + wfl_hours <= half_work_hours * 2 else half_work_hours * 2

                        return result
                    else:
                        result['days'] = result['days']
                        if self.request_unit_half and self.request_date_from_period == 'pm' and selected_date_from == saturday:
                            result['days'] = 0
                            result['hours'] = 0

                if result['days'] >= 0 and not same_date:
                    for x in range((date_to - date_from).days + 1):

                        date_from_plus = date_from + relativedelta(days=x)
                        plus_days = result['days'] + wfl_workday
                        plus_hours = result['hours'] + wfl_hours

                        if date_from_plus.weekday() == saturday and date_from_plus.date() == wfl_work_date:
                            if wfl_session == 'pm' or wfl_session == 'all':
                                result['days'] += half_work_day
                                result['hours'] += half_work_hours

                        if date_from_plus.weekday() == sunday and date_from_plus.date() == wfl_work_date:
                            if wfl_session == 'all':
                                result['days'] += wfl_workday if plus_days < half_work_day * 2 else half_work_day * 2
                                result[
                                    'hours'] += wfl_hours if plus_hours < half_work_hours * 2 else half_work_hours * 2

                            else:
                                result['days'] += wfl_workday if plus_days < half_work_day else half_work_day
                                result['hours'] += wfl_hours if plus_hours < half_work_hours else half_work_hours
            return result

        return result

    def get_hours_offset(self, result, record, selected_date_from, rest_hour=1, saturday=5, half_work_hours=4, th_start_work=8, th_end_work=17):
        self.sudo()
        request_hour_from = float(self.request_hour_from)
        request_hour_to = float(self.request_hour_to)
        # Ngoài khoảng 8 - 17 giờ
        if request_hour_to <= th_start_work or request_hour_from >= th_end_work:
            result['hours'] = 0
            result['days'] = 0
        else:
            request_hour_from = request_hour_from if request_hour_from >= th_start_work else th_start_work
            request_hour_to = request_hour_to if request_hour_to <= th_end_work else th_end_work
            # kiểm tra phiên bù
            th_hour_from = 13 if 12 <= request_hour_from <= 13 or record['th_wfl_select_session'] == 'pm' and selected_date_from != saturday else request_hour_from
            th_hour_to = 12 if 12 <= request_hour_to <= 13 or record['th_wfl_select_session'] == 'am' else request_hour_to

            th_work_hours = th_hour_to - th_hour_from
            # th_hour_from < 12 giờ và th_hour_to > 13 giờ
            result['hours'] = th_work_hours - rest_hour if th_hour_from < 12 and th_hour_to > 13 else th_work_hours if th_work_hours > 0 else 0
            result['days'] = result['hours'] / (half_work_hours * 2) if result['hours'] > 0 else 0

        return result

    def get_half_day_offset(self, result, record, selected_date_from, half_work_hours=4, th_half_work_day=0.5, sunday=6):
        self.sudo()
        if (record['th_wfl_select_session'] == 'am' or record['th_wfl_select_session'] == 'all') \
                and self.request_date_from_period == 'am' \
                or (self.request_date_from_period == 'am' and selected_date_from != sunday):
            result['days'] = th_half_work_day
            result['hours'] = half_work_hours

        elif (record['th_wfl_select_session'] == 'pm' or record['th_wfl_select_session'] == 'all') and self.request_date_from_period == 'pm':
            result['days'] = th_half_work_day
            result['hours'] = half_work_hours
        else:
            result['days'] = 0
            result['hours'] = 0

        return result

    def _get_number_of_days_change(self, date_from, date_to, employee_id):
        half_work_day = 0.5
        half_work_hours = 4
        saturday = 5
        offset_day = self.get_work_days_compensate_for_holidays(date_from)

        if employee_id:
            user_tz = self.env.user.sudo().search([('employee_id', '=', employee_id)]).tz
            date_from_utc = (date_from.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok'))).replace(tzinfo=None)
            date_to_utc = date_to.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok')).replace(tzinfo=None)

            domain = [('company_id', 'in', self.env.company.ids + self.env.context.get('allowed_company_ids', []))]
            employee = self.env['hr.employee'].browse(employee_id)
            result = employee._get_work_days_data_batch(date_from, date_to, domain=domain)[employee.id]

            selected_date_from = date_from_utc.weekday()
            same_date = date_from_utc.date() == date_to_utc.date()

            # Tránh ngày chủ nhật hoặc chiều thứ 7 vì base trả về 0
            if self.request_unit_half and result['hours'] > 0:
                result['days'] = half_work_day

            if same_date and selected_date_from == saturday:
                if not self.request_unit_hours:
                    result['days'] = half_work_day if 0 < result['hours'] < half_work_hours*2 else half_work_day*2 if result['hours'] >= half_work_hours*2 else 0
                else:
                    result['days'] = result['hours'] / 8

                if self.request_unit_half and self.request_date_from_period == 'pm':
                    result['days'] = 0
                    result['hours'] = 0

            if result['days'] >= 0 and not same_date:
                for x in range((date_to_utc - date_from_utc).days + 1):
                    if (date_from_utc + relativedelta(days=x)).weekday() == saturday:
                        # result['hours'] luôn được base trả giá tri đúng
                        result['days'] = result['hours'] / (half_work_hours*2)

            if offset_day:
                result = self.check_offset_date(date_from_utc, date_to_utc, result)
            return result

        today_hours = self.env.company.resource_calendar_id.get_work_hours_count(
            datetime.combine(date_from.date(), time.min),
            datetime.combine(date_from.date(), time.max),
            False)

        date_from_utc = (date_from.replace(tzinfo=UTC).astimezone(timezone('Asia/Bangkok'))).replace(tzinfo=None)
        date_to_utc = (date_to.replace(tzinfo=UTC).astimezone(timezone('Asia/Bangkok'))).replace(tzinfo=None)

        hours = self.env.company.resource_calendar_id.get_work_hours_count(date_from, date_to)
        days = hours / (HOURS_PER_DAY or today_hours) if not self.request_unit_half else 0.5
        result = {'days': days, 'hours': hours}
        if offset_day:
            result = self.check_offset_date(date_from_utc, date_to_utc, result)
        return result

    def _get_number_of_days(self, date_from, date_to, employee_id):
        super(ThLeaveType, self)._get_number_of_days(date_from, date_to, employee_id)
        result = self._get_number_of_days_change(date_from, date_to, employee_id)
        return result

    @api.depends('number_of_days')
    def _compute_number_of_hours_display(self):
        for holiday in self:
            calendar = holiday._get_calendar()
            if holiday.date_from and holiday.date_to:
                if holiday.state == 'validate':
                    number_of_hours = holiday.number_of_days * 8
                else:
                    number_of_hours = holiday._get_number_of_days(holiday.date_from, holiday.date_to, holiday.employee_id.id)['hours']
                holiday.number_of_hours_display = number_of_hours or (holiday.number_of_days * (calendar.hours_per_day or HOURS_PER_DAY))
            else:
                holiday.number_of_hours_display = 0

    @api.depends('holiday_status_id.requires_allocation', 'validation_type', 'employee_id', 'date_from', 'date_to')
    def _compute_from_holiday_status_id(self):
        invalid_self = self.filtered(lambda l: not l.date_to or not l.date_from)
        if invalid_self:
            invalid_self.update({'holiday_allocation_id': False})
            self = self - invalid_self
        if not self:
            return
        allocations = self.env['hr.leave.allocation'].search_read(
            [
                ('holiday_status_id', 'in', self.holiday_status_id.ids),
                ('employee_id', 'in', self.employee_id.ids),
                ('state', '=', 'validate'),
                '|',
                ('date_to', '>=', min(self.mapped('date_to'))),
                '&',
                ('date_to', '=', False),
                ('date_from', '<=', max(self.mapped('date_from'))),
            ], ['id', 'date_from', 'date_to', 'holiday_status_id', 'employee_id', 'max_leaves', 'taken_leave_ids'],
            order="date_to, id"
        )
        allocations_dict = defaultdict(lambda: [])
        for allocation in allocations:
            allocation['taken_leaves'] = self.env['hr.leave'].browse(allocation.pop('taken_leave_ids')) \
                .filtered(lambda l: l.state in ['confirm', 'validate', 'validate1'])
            allocations_dict[(allocation['holiday_status_id'][0], allocation['employee_id'][0])].append(allocation)

        for leave in self:
            if leave.holiday_status_id.requires_allocation == 'yes' and leave.date_from and leave.date_to:
                found_allocation = False
                date_to = leave.date_to.replace(tzinfo=UTC).astimezone(timezone(leave.tz)).date()
                date_from = leave.date_from.replace(tzinfo=UTC).astimezone(timezone(leave.tz)).date()
                leave_unit = 'number_of_%s_display' % ('hours' if leave.leave_type_request_unit == 'hour' else 'days')
                for allocation in allocations_dict[(leave.holiday_status_id.id, leave.employee_id.id)]:
                    date_to_check = allocation['date_to'] >= date_to if allocation['date_to'] else True
                    date_from_check = allocation['date_from'] <= date_from
                    if (date_to_check and date_from_check):
                        allocation_taken_leaves = allocation['taken_leaves'] - leave
                        allocation_taken_number_of_units = sum(allocation_taken_leaves.mapped(leave_unit))
                        leave_number_of_units = leave[leave_unit]
                        if allocation['max_leaves'] >= allocation_taken_number_of_units + leave_number_of_units:
                            found_allocation = allocation['id']
                            break
                leave.holiday_allocation_id = self.env['hr.leave.allocation'].browse(
                    found_allocation) if found_allocation else False
            else:
                leave.holiday_allocation_id = False

    def action_approve(self):
        if any(holiday.state not in ['confirm', 'validate2'] for holiday in self):
            raise UserError(_('Time off request must be confirmed ("To Approve") in order to approve it.'))

        current_employee = self.env.user.employee_id
        hr_user = eval(self.env['ir.config_parameter'].sudo().get_param('th_l_a_manager_ids'))
        for rec in self:
            if rec.validation_type == 'th_second_approval':
                if hr_user and self.env.user.id in hr_user:
                    for holiday in self.filtered(lambda holiday: holiday.employee_id.user_id):
                        user_tz = timezone(holiday.tz)
                        utc_tz = pytz.utc.localize(holiday.date_from).astimezone(user_tz)
                        holiday.message_post(
                            body=_(
                                'Your %(leave_type)s planned on %(date)s has been accepted',
                                leave_type=holiday.holiday_status_id.display_name,
                                date=utc_tz.replace(tzinfo=None)
                            ),
                            partner_ids=holiday.employee_id.user_id.partner_id.ids)
                    self.filtered(lambda hol: not hol.validation_type == 'both').action_validate()
                    return True
                else:
                    if rec.state == 'validate2':
                        raise ValidationError(
                            _('Phiếu nghỉ phép đã được duyệt lần 1. Vui lòng chờ văn phòng duyệt lần 2'))
                    if self.env.user in rec.th_manager_need_approve_ids:
                        rec.message_post(body=f"{self.env.user.name} đã phê duyệt nghỉ phép.")
                        rec.write({
                            'th_manager_need_approve_ids': [(3, self.env.user.id)]
                        })
                        if not rec.th_manager_need_approve_ids:
                            self.filtered(lambda hol: hol.validation_type == 'th_second_approval').write({
                                'state': 'validate2',
                            })
                        if not rec.first_approver_id:
                            self.filtered(lambda hol: hol.validation_type == 'th_second_approval').write({
                                'first_approver_id': current_employee.id
                            })

                    return True

        self.filtered(lambda hol: hol.validation_type == 'both').write(
            {'state': 'validate1', 'first_approver_id': current_employee.id})

        # Post a second message, more verbose than the tracking message
        for holiday in self.filtered(lambda holiday: holiday.employee_id.user_id):
            user_tz = timezone(holiday.tz)
            utc_tz = pytz.utc.localize(holiday.date_from).astimezone(user_tz)
            holiday.message_post(
                body=_(
                    'Your %(leave_type)s planned on %(date)s has been accepted',
                    leave_type=holiday.holiday_status_id.display_name,
                    date=utc_tz.replace(tzinfo=None)
                ),
                partner_ids=holiday.employee_id.user_id.partner_id.ids)

        self.filtered(lambda hol: not hol.validation_type == 'both').action_validate()
        if not self.env.context.get('leave_fast_create'):
            self.activity_update()
        return True

    def action_validate(self):
        current_employee = self.env.user.employee_id
        leaves = self._get_leaves_on_public_holiday()
        if leaves:
            raise ValidationError(
                _('The following employees are not supposed to work during that period:\n %s') % ','.join(
                    leaves.mapped('employee_id.name')))

        if any(holiday.state not in ['confirm', 'validate1', 'validate2'] and holiday.validation_type != 'no_validation'
               for holiday in self):
            raise UserError(_('Time off request must be confirmed in order to approve it.'))

        self.write({'state': 'validate'})

        for rec in self:
            data = rec
            if rec.state == 'validate':
                rec.check_and_create_values_used_time_off(data, rec.date_from)

        leaves_second_approver = self.env['hr.leave']
        leaves_first_approver = self.env['hr.leave']

        for leave in self:
            if leave.validation_type == 'both' or leave.validation_type == 'th_second_approval':
                leaves_second_approver += leave
            else:
                leaves_first_approver += leave

            if leave.holiday_type != 'employee' or \
                    (leave.holiday_type == 'employee' and len(leave.employee_ids) > 1):
                if leave.holiday_type == 'employee':
                    employees = leave.employee_ids
                elif leave.holiday_type == 'category':
                    employees = leave.category_id.employee_ids
                elif leave.holiday_type == 'company':
                    employees = self.env['hr.employee'].search([('company_id', '=', leave.mode_company_id.id)])
                else:
                    employees = leave.department_id.member_ids

                conflicting_leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True
                ).search([
                    ('date_from', '<=', leave.date_to),
                    ('date_to', '>', leave.date_from),
                    ('state', 'not in', ['cancel', 'refuse']),
                    ('holiday_type', '=', 'employee'),
                    ('employee_id', 'in', employees.ids)])

                if conflicting_leaves:
                    # YTI: More complex use cases could be managed in master
                    if leave.leave_type_request_unit != 'day' or any(
                            l.leave_type_request_unit == 'hour' for l in conflicting_leaves):
                        raise ValidationError(_('You can not have 2 time off that overlaps on the same day.'))

                    # keep track of conflicting leaves states before refusal
                    target_states = {l.id: l.state for l in conflicting_leaves}
                    conflicting_leaves.action_refuse()
                    split_leaves_vals = []
                    for conflicting_leave in conflicting_leaves:
                        if conflicting_leave.leave_type_request_unit == 'half_day' and conflicting_leave.request_unit_half:
                            continue

                        # Leaves in days
                        if conflicting_leave.date_from < leave.date_from:
                            before_leave_vals = conflicting_leave.copy_data({
                                'date_from': conflicting_leave.date_from.date(),
                                'date_to': leave.date_from.date() + timedelta(days=-1),
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            before_leave = self.env['hr.leave'].new(before_leave_vals)
                            before_leave._compute_date_from_to()

                            # Could happen for part-time contract, that time off is not necessary
                            # anymore.
                            # Imagine you work on monday-wednesday-friday only.
                            # You take a time off on friday.
                            # We create a company time off on friday.
                            # By looking at the last attendance before the company time off
                            # start date to compute the date_to, you would have a date_from > date_to.
                            # Just don't create the leave at that time. That's the reason why we use
                            # new instead of create. As the leave is not actually created yet, the sql
                            # constraint didn't check date_from < date_to yet.
                            if before_leave.date_from < before_leave.date_to:
                                split_leaves_vals.append(before_leave._convert_to_write(before_leave._cache))
                        if conflicting_leave.date_to > leave.date_to:
                            after_leave_vals = conflicting_leave.copy_data({
                                'date_from': leave.date_to.date() + timedelta(days=1),
                                'date_to': conflicting_leave.date_to.date(),
                                'state': target_states[conflicting_leave.id],
                            })[0]
                            after_leave = self.env['hr.leave'].new(after_leave_vals)
                            after_leave._compute_date_from_to()
                            # Could happen for part-time contract, that time off is not necessary
                            # anymore.
                            if after_leave.date_from < after_leave.date_to:
                                split_leaves_vals.append(after_leave._convert_to_write(after_leave._cache))

                    split_leaves = self.env['hr.leave'].with_context(
                        tracking_disable=True,
                        mail_activity_automation_skip=True,
                        leave_fast_create=True,
                        leave_skip_state_check=True
                    ).create(split_leaves_vals)

                    split_leaves.filtered(lambda l: l.state in 'validate')._validate_leave_request()

                values = leave._prepare_employees_holiday_values(employees)
                leaves = self.env['hr.leave'].with_context(
                    tracking_disable=True,
                    mail_activity_automation_skip=True,
                    leave_fast_create=True,
                    no_calendar_sync=True,
                    leave_skip_state_check=True,
                    # date_from and date_to are computed based on the employee tz
                    # If _compute_date_from_to is used instead, it will trigger _compute_number_of_days
                    # and create a conflict on the number of days calculation between the different leaves
                    leave_compute_date_from_to=True,
                ).create(values)

                leaves._validate_leave_request()

        leaves_second_approver.write({'second_approver_id': current_employee.id})
        leaves_first_approver.write({'first_approver_id': current_employee.id})

        employee_requests = self.filtered(lambda hol: hol.holiday_type == 'employee')
        employee_requests._validate_leave_request()
        if not self.env.context.get('leave_fast_create'):
            employee_requests.filtered(lambda holiday: holiday.validation_type != 'no_validation').activity_update()
        return True

    def th_action_refuse(self):
        try:
            form_view_id = self.env.ref("th_time_off.th_hr_leave_reason_view_form").id
        except Exception as e:
            form_view_id = False
        return {
            'type': 'ir.actions.act_window',
            'name': _('Would you like to refuse this leave?'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'hr.leave',
            'views': [(form_view_id, 'form')],
            'target': 'new',
            'res_id': self.id
        }

    def action_refuse(self):
        current_employee = self.env.user.employee_id
        if any(holiday.state not in ['draft', 'confirm', 'validate', 'validate1', 'validate2'] for holiday in self):
            raise UserError(_('Time off request must be confirmed or validated in order to refuse it.'))

        validated_holidays = self.filtered(lambda hol: hol.state == 'validate1')
        validated_holidays.write({'state': 'refuse', 'first_approver_id': current_employee.id})
        (self - validated_holidays).write({'state': 'refuse', 'second_approver_id': current_employee.id})
        # Delete the meeting
        self.mapped('meeting_id').sudo().write({'active': False})
        # If a category that created several holidays, cancel all related
        linked_requests = self.mapped('linked_request_ids')
        if linked_requests:
            linked_requests.action_refuse()

        # Post a second message, more verbose than the tracking message
        for holiday in self:
            time_zone = timezone(holiday.employee_id.tz) if holiday.employee_id.tz else timezone('Asia/Bangkok')

            date_from = (holiday.date_from.replace(tzinfo=UTC).astimezone(time_zone)).replace(tzinfo=None).date()
            # date_to = (holiday.date_to.replace(tzinfo=UTC).astimezone(time_zone)).replace(tzinfo=None).date()

            if holiday.employee_id.user_id:
                if holiday.th_reason_refuse:
                    holiday.message_post(
                        body=_('Your %(leave_type)s planned on %(date)s has been refused. Reason: %(th_reason)s',
                               leave_type=holiday.holiday_status_id.display_name,
                               date=date_from,
                               th_reason=holiday.th_reason_refuse),
                        partner_ids=holiday.employee_id.user_id.partner_id.ids)
                else:
                    holiday.message_post(
                        body=_('Your %(leave_type)s planned on %(date)s has been refused.',
                               leave_type=holiday.holiday_status_id.display_name,
                               date=date_from),
                        partner_ids=holiday.employee_id.user_id.partner_id.ids)
        for rec in self:
            if rec.parent_id:
                self.env['th.used.time.off'].search([('th_leave_id', '=', rec.parent_id.id), ('th_employee_id', '=', rec.employee_id.id)]).unlink()
            self.env['th.used.time.off'].search([('th_leave_id', '=', rec.id), ('th_employee_id', '=', rec.employee_id.id)]).unlink()

        self.activity_update()
        return True

    def get_remain_day(self, employee_ids):
        hr_leave_type = self.env['hr.leave.type'].search([])
        return hr_leave_type.get_employees_days(employee_ids)

    def get_name_holiday(self):
        return self.holiday_status_id.name

    def get_type_time_off(self):
        return {'id': self.env['hr.leave.type'].search([('th_check_type', '=', 'is_paid_leave')]).id}

    def open_view_help(self):
        group_administration = False
        group_officer = False
        group_user = False
        if self.user_has_groups('hr_holidays.group_hr_holidays_manager'):
            group_administration = '3'
        elif self.user_has_groups('hr_holidays.group_hr_holidays_user'):
            group_officer = '2'
        else:
            group_user = '1'
        return {'type': 'ir.actions.act_window',
                'res_model': 'help.hr.leave',
                'view_mode': 'form',
                'views': [(self.env.ref('th_time_off.th_help_hr_leave').id, 'form')],
                'res_id': 1,
                'target': 'new',
                'context': {'invisible_buttons': True, 'group_administration': group_administration,
                            'group_officer': group_officer, 'group_user': group_user},
                'flags': {'form': {'action_buttons': False}}
                }

    # đổi lại ngày giờ sử dung trong def create và write
    def _change_datetime(self, datas, date_from):
        saturday = 5
        offset_day = self.get_work_days_compensate_for_holidays(date_from)
        date_change = {}

        for rec in datas:

            if rec.get('date_from') and rec.get('date_to'):

                th_date_from = datetime.strptime(str(rec['date_from']), '%Y-%m-%d %H:%M:%S')
                th_date_to = datetime.strptime(str(rec['date_to']), '%Y-%m-%d %H:%M:%S')

                th_date_from = timezone('UTC').localize(th_date_from).astimezone(timezone(self.env.user.tz)).replace(tzinfo=None)
                th_date_to = timezone('UTC').localize(th_date_to).astimezone(timezone(self.env.user.tz)).replace(tzinfo=None)
                # utc +7 => datetime - 7 with (8, 12, 13, 17)
                in_morning = th_date_from.replace(hour=1)
                out_morning = th_date_to.replace(hour=5)
                in_afternoon = th_date_from.replace(hour=6)
                out_afternoon = th_date_to.replace(hour=10)
                same_date = th_date_from.date() == th_date_to.date()

                if not rec.get('request_unit_half') and not rec.get('request_unit_hours'):
                    if th_date_to.weekday() == saturday or (same_date and th_date_from.weekday() == 5):
                        rec['date_from'] = str(in_morning)
                        rec['date_to'] = str(out_morning)
                    else:
                        rec['date_from'] = str(in_morning)
                        rec['date_to'] = str(out_afternoon)

                if rec.get('request_unit_half'):
                    if rec['request_date_from_period'] == 'am':
                        rec['date_from'] = str(in_morning)
                        rec['date_to'] = str(out_morning)
                    else:
                        rec['date_from'] = str(in_afternoon)
                        rec['date_to'] = str(out_afternoon)

                if offset_day:
                    for record in offset_day:
                        session = record['th_wfl_select_session']
                        if th_date_to.date() == record['th_wfl_work_date']:
                            if not rec.get('request_unit_half') and not rec.get('request_unit_hours'):
                                if session == 'all' or session == 'pm':
                                    rec['date_to'] = str(out_afternoon)

                date_change.update({
                    "date_from": rec['date_from'],
                    "date_to": rec['date_to'],
                })

        return date_change

    @api.depends('request_date_from_period', 'request_hour_from', 'request_hour_to', 'request_date_from',
                 'request_date_to', 'request_unit_half', 'request_unit_hours', 'employee_id')
    def _compute_date_from_to(self):
        super()._compute_date_from_to()

        for rec in self:
            date_from = rec.date_from
            date_to = rec.date_to
            request_unit_half = rec.request_unit_half
            request_unit_hours = rec.request_unit_hours
            request_date_from_period = rec.request_date_from_period

            data = [{
                'date_from': date_from,
                'date_to': date_to,
                'request_unit_half': request_unit_half,
                'request_unit_hours': request_unit_hours,
                'request_date_from_period': request_date_from_period,
            }]
            date_change = self._change_datetime(data, date_from)
            if date_change.get('date_from') and date_change.get('date_to'):
                rec['date_from'] = date_change['date_from']
                rec['date_to'] = date_change['date_to']

    def write(self, vals):
        holidays = super(ThLeaveType, self).write(vals)
        for rec in self:
            if ('date_from' in vals and vals.get('date_from')) or ('date_to' in vals and vals.get('date_to')) or \
                    ('request_hour_from' in vals and vals.get('request_hour_from')) or \
                    ('request_hour_to' in vals and vals.get('request_hour_to')):
                rec.request_date_from = timezone('UTC').localize(rec.date_from).astimezone(
                    timezone(self.env.user.tz)).replace(tzinfo=None)
        return holidays

    def check_and_create_values_used_time_off(self, data, th_date):
        half_hours_day = 4
        half_work_day = 0.5

        all_day = []
        half_am = []
        half_pm = []

        offset_day = self.get_work_days_compensate_for_holidays(th_date)
        for day in offset_day:
            if day['th_wfl_select_session'] == 'all':
                all_day += [day['th_wfl_work_date']]
            elif day['th_wfl_select_session'] == 'am':
                half_am += [day['th_wfl_work_date']]
            else:
                half_pm += [day['th_wfl_work_date']]

        for rec in data:
            for date in range((rec.date_to - rec.date_from).days + 1):
                th_date_from = False
                th_date_to = False
                th_session_type = 'all'
                number_of_days = 0
                date_from_plus = (rec.date_from + relativedelta(days=date)).date()
                th_date_change = datetime(year=date_from_plus.year, month=date_from_plus.month, day=date_from_plus.day)
                # utc user
                date_from_utc_user = timezone('UTC').localize(rec.date_from).astimezone(timezone(self.env.user.tz)).replace(tzinfo=None)
                date_to_utc_user = timezone('UTC').localize(rec.date_to).astimezone(timezone(self.env.user.tz)).replace(tzinfo=None)
                if date_from_plus.weekday() == 6:
                    # Kiểm tra có trong ngày bù không?
                    if date_from_plus in (all_day + half_am + half_pm):
                        th_date_from = th_date_change.replace(hour=1)
                        th_date_to = th_date_change.replace(hour=10)

                        if date_from_plus in half_am:
                            th_date_to = th_date_to.replace(hour=5)
                        elif date_from_plus in half_pm:
                            th_date_from = th_date_from.replace(hour=6)

                        if not rec.request_unit_half and not rec.request_unit_hours:
                            if date_from_plus in all_day:
                                number_of_days = half_work_day * 2 if rec.number_of_days > 1 else rec.number_of_days
                            else:
                                number_of_days = half_work_day if rec.number_of_days > 0.5 else rec.number_of_days

                        # # Đã có check number_of_days == 0
                        if rec.request_unit_half:
                            th_session_type = 'half'
                            if (date_from_plus in (half_am + all_day) and rec.request_date_from_period == 'am') \
                                    or (date_from_plus in (half_pm + all_day) and rec.request_date_from_period == 'pm'):
                                number_of_days = half_work_day
                                th_date_from = rec.date_from
                                th_date_to = rec.date_to

                        if rec.request_unit_hours:
                            th_session_type = 'hour'
                            th_date_from = rec.date_from
                            th_date_to = rec.date_to

                            if date_from_plus in (half_am + half_pm):
                                number_of_days = half_work_day if rec.number_of_hours_display > half_hours_day else rec.number_of_hours_display / 8
                            else:
                                number_of_days = half_work_day * 2 if rec.number_of_hours_display > half_hours_day * 2 else rec.number_of_hours_display / 8
                    else:
                        continue

                elif date_from_plus.weekday() == 5:
                    if date_from_plus in (all_day + half_pm):
                        th_date_from = th_date_change.replace(hour=1)
                        th_date_to = th_date_change.replace(hour=10)
                        if rec.request_unit_hours:
                            th_session_type = 'hour'
                            th_date_from = rec.date_from
                            th_date_to = rec.date_to
                            number_of_days = (half_hours_day*2)/(half_hours_day*2) if rec.number_of_hours_display > half_hours_day*2 else rec.number_of_hours_display/(half_hours_day*2)
                        elif rec.number_of_days > half_work_day * 2:
                            number_of_days = half_work_day * 2
                        else:
                            number_of_days = rec.number_of_days
                            if rec.request_date_from_period == 'am' and rec.request_unit_half:
                                th_date_to = th_date_to.replace(hour=5)

                            if rec.request_date_from_period == 'pm':
                                th_date_from = th_date_from.replace(hour=6)
                    else:
                        if rec.request_unit_hours:
                            th_session_type = 'hour'
                            number_of_days = half_work_day if rec.number_of_hours_display > half_hours_day else rec.number_of_hours_display/(half_hours_day*2)
                        else:
                            number_of_days = half_work_day if rec.number_of_days > half_work_day else rec.number_of_days
                else:
                    if rec.request_unit_hours:
                        number_of_days = (half_hours_day*2)/(half_hours_day*2) if rec.number_of_hours_display > (half_hours_day*2) else rec.number_of_hours_display/(half_hours_day*2)
                    else:
                        number_of_days = half_work_day*2 if rec.number_of_days > half_work_day*2 else rec.number_of_days
                for employee in rec.employee_ids:
                    self.env['th.used.time.off'].create({'th_duration_display': f"{float(number_of_days)} day",
                                                         'th_duration_display_vn': f"{float(number_of_days)} ngày",
                                                         'th_number_of_days': number_of_days,
                                                         'th_date': date_from_plus,
                                                         'th_employee_id': employee.id,
                                                         'th_leave_type_id': rec.holiday_status_id.id,
                                                         'th_leave_id': rec.id,
                                                         'th_session_type': th_session_type,
                                                         'th_session': rec.request_date_from_period,
                                                         'th_date_from': th_date_from,
                                                         'th_date_to': th_date_to,
                                                         })

    def create_values_used_time_off(self):
        self.env['th.used.time.off'].search([]).unlink()
        data = self.search([('state', '=', 'validate')], order="id")
        self.check_and_create_values_used_time_off(data, datetime.now())

    def unlink(self):
        for rec in self:
            self.env['th.used.time.off'].search([('th_leave_id', '=', rec.id), ('th_employee_id', '=', rec.employee_id.id)]).unlink()
        return super(ThLeaveType, self).unlink()

    @api.constrains('request_date_from', 'request_date_to')
    def _constrains_action(self):
        for rec in self:
            if rec.request_date_from.year < datetime.today().year:
                if (datetime.today().date() - rec.request_date_from).days > 40:
                    raise UserError(_(f'The start time is incorrect: years less than {datetime.today().year}'))
            elif rec.request_date_to.year > datetime.today().year + 1:
                raise UserError(_(f'The end time is incorrect: years greater than {datetime.today().year + 1}'))

    # xử lý form gửi mail time off
    def name_get(self):
        res = super(ThLeaveType, self).name_get()
        for leave in self:
            display_date = ''
            time_zone = timezone(leave.employee_id.tz) if leave.employee_id.tz else timezone('Asia/Bangkok')

            if leave.date_from and leave.date_to:
                date_from = (leave.date_from.replace(tzinfo=UTC).astimezone(time_zone)).replace(tzinfo=None).date()
                date_to = (leave.date_to.replace(tzinfo=UTC).astimezone(time_zone)).replace(tzinfo=None).date()
                display_date = fields.Date.to_string(date_from)

            if self.env.context.get('short_name'):
                if leave.request_unit_hours:
                    res.append((
                        leave.id,
                        _("%(leave_type)s: %(duration).2f hours on %(date)s",
                          leave_type=leave.holiday_status_id.name,
                          duration=leave.number_of_hours_display,
                          date=fields.Date.to_string(date_from),
                          )
                    ))
                else:
                    display_date = fields.Date.to_string(date_from)
                    if leave.number_of_days > 1:
                        display_date += ' / %s' % fields.Date.to_string(date_to)
                    res.append((
                        leave.id,
                        _("%(leave_type)s: %(duration).2f days (%(start)s)",
                          leave_type=leave.holiday_status_id.name,
                          duration=leave.number_of_days,
                          start=display_date,
                          )
                    ))
            else:
                if leave.holiday_type == 'company':
                    target = leave.mode_company_id.name
                elif leave.holiday_type == 'department':
                    target = leave.department_id.name
                elif leave.holiday_type == 'category':
                    target = leave.category_id.name
                elif leave.employee_id:
                    target = leave.employee_id.name
                else:
                    target = ', '.join(leave.employee_ids.mapped('name'))
                if leave.request_unit_hours:
                    if self.env.context.get('hide_employee_name') and 'employee_id' in self.env.context.get('group_by',[]):
                        res.append((
                            leave.id,
                            _("%(leave_type)s: %(duration).2f hours on %(date)s",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_hours_display,
                              date=fields.Date.to_string(date_from),
                              )
                        ))
                    else:
                        res.append((
                            leave.id,
                            _("%(leave_type)s: %(duration).2f hours on %(date)s",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_hours_display,
                              date=fields.Date.to_string(date_from),
                              )
                        ))
                else:

                    if leave.number_of_days > 1:
                        display_date += ' / %s' % fields.Date.to_string(date_to)
                    if self.env.context.get('hide_employee_name') and 'employee_id' in self.env.context.get('group_by',[]):
                        res.append((
                            leave.id,
                            _("%(leave_type)s: %(duration).2f days (%(start)s)",
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_days,
                              start=display_date,
                              )
                        ))
                    else:
                        res.append((
                            leave.id,
                            _("%(leave_type)s: %(duration).2f days (%(start)s)",
                              person=target,
                              leave_type=leave.holiday_status_id.name,
                              duration=leave.number_of_days,
                              start=display_date,
                              )
                        ))
        return res

    def activity_update(self):
        to_clean, to_do = self.env['hr.leave'], self.env['hr.leave']
        for holiday in self:
            note = _('New %(leave_type)s Request created by %(user)s', leave_type=holiday.holiday_status_id.name, user=holiday.create_uid.name, )
            if holiday.state == 'draft':
                to_clean |= holiday
            elif holiday.state == 'confirm':
                if holiday.holiday_status_id.leave_validation_type != 'th_second_approval':
                    holiday.activity_schedule('hr_holidays.mail_act_leave_approval', note=note, user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)
                else:
                    for th_user_id in self.check_second_approve() if self.employee_id.leave_manager_id else self.check_second_approve():
                        holiday.activity_schedule('hr_holidays.mail_act_leave_approval', note=note, user_id=th_user_id)
            elif holiday.state == 'validate1':
                holiday.activity_feedback(['hr_holidays.mail_act_leave_approval'])
                holiday.activity_schedule('hr_holidays.mail_act_leave_second_approval', note=note, user_id=holiday.sudo()._get_responsible_for_approval().id or self.env.user.id)
            elif holiday.state == 'validate':
                to_do |= holiday
            elif holiday.state == 'refuse':
                to_clean |= holiday
        if to_clean:
            to_clean.activity_unlink(
                ['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])
        if to_do:
            to_do.activity_feedback(
                ['hr_holidays.mail_act_leave_approval', 'hr_holidays.mail_act_leave_second_approval'])

    def check_second_approve(self):
        # Lấy những người phê duyệt nghỉ phép lần 2
        th_l_a_manager_ids = self.env['ir.config_parameter'].sudo().get_param('th_l_a_manager_ids')
        # Lấy những quản lý phê duyệt theo cấp bậc
        approvers = self.th_manager_need_approve_ids.ids
        if th_l_a_manager_ids:
            return eval(th_l_a_manager_ids) + approvers
        else:
            if self.employee_id.leave_manager_id.ids in approvers:
                return approvers
            else:
                return self.employee_id.leave_manager_id.ids + approvers

    def _get_responsible_for_approval(self):
        rec = super()._get_responsible_for_approval()
        if self.validation_type == 'th_second_approval' or (self.validation_type == 'both' and self.state == 'confirm'):
            if self.employee_id.leave_manager_id:
                rec = self.employee_id.leave_manager_id
            elif self.employee_id.parent_id.user_id:
                rec = self.employee_id.parent_id.user_id

        return rec

    @api.depends('employee_id', 'employee_id.department_id', 'holiday_type')
    def _compute_department_id(self):
        for holiday in self:
            if holiday.employee_id:
                holiday.department_id = holiday.employee_id.department_id
            elif holiday.holiday_type == 'department':
                if not holiday.department_id:
                    holiday.department_id = self.env.user.employee_id.department_id
            else:
                holiday.department_id = False

    @api.depends('employee_id', 'number_of_days', 'date_from', 'date_to')
    def _compute_th_manager_need_approve_ids(self):
        # Lấy những quản lý phê duyệt theo cấp bậc
        all_rule = self.env['th.leave.approval.rule'].search([])
        code_sequence_map = {r.management_code: r.sequence for r in all_rule if r.management_code}
        for leave in self:
            approvers = []
            if not leave.employee_id:
                leave.th_manager_need_approve_ids = False
                continue
            current_employee_level = -1
            employee_tags = leave.employee_id.category_ids.mapped('th_management_code')
            for tag in employee_tags:
                if tag in code_sequence_map:
                    if code_sequence_map[tag] > current_employee_level:
                        current_employee_level = code_sequence_map[tag]
            rules = self.env['th.leave.approval.rule'].search([('min_days', '<=', leave.number_of_days),
                                                               ('max_days', '>=', leave.number_of_days),
                                                               ('sequence', '>', current_employee_level)],
                                                              order='sequence asc')
            # Nếu không tìm thấy rule, tìm rule cấp cao hơn kế tiếp
            if not rules:
                next_level_rule = self.env['th.leave.approval.rule'].search([('sequence', '>', current_employee_level)],
                                                                            order='sequence asc', limit=1)
                if next_level_rule:
                    rules = next_level_rule
            current_manager = leave.employee_id.parent_id
            visited_manager_ids = set()
            visited_manager_ids.add(leave.employee_id.id)
            while current_manager:
                if current_manager.id in visited_manager_ids:
                    # Nếu lặp lại quản lý cũ hoặc bản thân nhân viên -> Dừng lại
                    break
                visited_manager_ids.add(current_manager.id)
                # Check quản lý trực tiếp
                is_direct_manager = (current_manager.id == leave.employee_id.parent_id.id)
                match_rule = False
                # Kiểm tra xem quản lý khớp với rule nào
                manager_tags = current_manager.category_ids.mapped('th_management_code')
                if rules:
                    for rule in rules:
                        if rule.management_code in manager_tags:
                            match_rule = True
                            break
                if is_direct_manager or match_rule:
                    if current_manager.user_id and current_manager.user_id.id not in approvers:
                        approvers.append(current_manager.user_id.id)
                if current_manager.parent_id and current_manager.parent_id.id == current_manager.id:
                    break
                # Leo lên cấp tiếp theo
                current_manager = current_manager.parent_id
            leave.th_manager_need_approve_ids = approvers

    @api.depends_context('uid')
    def _compute_description(self):
        self.check_access_rights('read')
        self.check_access_rule('read')

        is_officer = self.user_has_groups('hr_holidays.group_hr_holidays_responsible')

        for leave in self:
            if is_officer or leave.user_id == self.env.user or leave.employee_id.leave_manager_id == self.env.user:
                leave.name = leave.sudo().private_name
            else:
                leave.name = '*****'
