from odoo import fields, models, api, _, exceptions
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
import datetime
from pytz import HOUR, timezone, UTC


class CalendarLeaves(models.Model):
    _inherit = "resource.calendar.leaves"

    name = fields.Char('Tên ngày lễ', translate=True)
    th_work_for_leave_state = fields.Boolean(string="Make up for the day off", default=False, help='make up for the day off')
    th_calendar_wfl_ids = fields.One2many('th.work.for.leave', 'th_calendar_leave_id')
    work_entry_type_id = fields.Many2one(string="Loại công việc", domain=[('th_is_resource_calendar_leave', '=', True)])

    def check_used_offset_date(self, id_resource=[], date=False):
        list_leaves = self.env['th.used.time.off'].sudo().search([('th_date_from', '!=', False)]).mapped('th_date')
        list_offset = self.env['th.work.for.leave'].sudo().search([('th_calendar_leave_id', 'in', id_resource)]).mapped('th_wfl_date')

        if date:
            for list_leave in list_leaves:
                if list_leave in [date]:
                    return True
        else:
            for list_leave in list_leaves:
                if list_leave in list_offset:
                    return True
        return False

    @api.constrains('th_work_for_leave_state')
    def _constraint_th_work_for_leave_state(self):
        if self:
            rec_id = self.ids
            leaved_offset = self.check_used_offset_date(id_resource=rec_id)

            if leaved_offset:
                raise ValidationError(_("There is already a leave record, it cannot be changed."))

    @api.onchange('th_work_for_leave_state')
    def _onchange_th_work_for_leave_state(self):
        for rec in self:
            if not rec.th_work_for_leave_state:
                rec.th_calendar_wfl_ids = False

    def unlink(self):
        if self:
            rec_id = self.ids
            leaved_offset = self.check_used_offset_date(id_resource=rec_id)

            if leaved_offset:
                raise ValidationError(_("There is already a leave record, it cannot be changed."))
        return super(CalendarLeaves, self).unlink()

    @api.constrains('date_from', 'date_to')
    def check_change_date_holidays(self):
        user_tz = self.env.user.tz
        date_to_utc = self.date_to.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok')).replace(tzinfo=None)
        date_from_utc = self.date_from.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok')).replace(tzinfo=None)
        compensated_date_ids = self.th_calendar_wfl_ids
        # rec.th_compensated_date > date_to_utc.date() or rec.th_compensated_date < date_from_utc.date()
        for rec in compensated_date_ids:
            if rec.th_compensated_date > date_to_utc.date() or rec.th_compensated_date < date_from_utc.date():
                raise ValidationError('Ngày %r không còn nằm trong kì nghỉ lễ' % str(rec.th_compensated_date.strftime('%d/%m/%Y')))


class CalendarWorkForLeaveHoliday(models.Model):
    _name = 'th.work.for.leave'
    _description = 'Work to make up for the holidays'

    th_calendar_leave_id = fields.Many2one('resource.calendar.leaves', ondelete="cascade")
    th_wfl_date = fields.Date(string='Date', required=True, default=fields.date.today())
    th_wfl_select_session = fields.Selection([
        ('am', 'Morning'), ('pm', 'Afternoon'), ('all', 'All')
    ], string='working session', required=True, default='am')
    th_work_day = fields.Float(compute="compute_method", store=True)
    th_work_hours = fields.Float(compute="compute_method", store=True)
    th_compensated_date = fields.Date(string='Ngày bị làm bù', required=True, default=fields.date.today())

    @api.depends('th_wfl_select_session')
    def compute_method(self):
        for rec in self:
            rec.th_work_hours = 8 if rec.th_wfl_select_session == 'all' else 4
            rec.th_work_day = 1 if rec.th_wfl_select_session == 'all' else 0.5

    def get_day_offset(self):
        th_offset_dates = self.env['resource.calendar.leaves'].sudo().search(
            [('th_work_for_leave_state', '=', 'True'),
             ('th_calendar_wfl_ids', '!=', False)]).th_calendar_wfl_ids.mapped('th_wfl_date')
        # return th_offset_dates
        return {fields.Date.to_string(day): (1 == 1) for day in th_offset_dates}

    def check_same_date_offset(self, vals):
        leave_holiday = self.env['resource.calendar.leaves'].sudo().search([('th_work_for_leave_state', '=', 'True')])
        list_leave_holiday = []
        day_has_been_compensated = []

        for rec in leave_holiday:
            for day in range((rec.date_to - rec.date_from).days + 1):
                list_leave_holiday += [(rec.date_from + relativedelta(days=day)).date()]
            for record in rec.th_calendar_wfl_ids:
                day_has_been_compensated += [record.th_wfl_date]

        for val in vals:
            th_wfl_date = datetime.datetime.strptime(val['th_wfl_date'], "%Y-%m-%d").date()
            if th_wfl_date in list_leave_holiday:
                raise ValidationError(_("%r is a public holiday. Please choose another date." % str(th_wfl_date.strftime('%Y/%m/%d'))))
            if th_wfl_date in day_has_been_compensated:
                raise ValidationError(_("%r has been offset. Please choose another date or re-select a working session." % str(th_wfl_date.strftime('%Y/%m/%d'))))

        return vals

    @api.model_create_multi
    def create(self, vals_list):
        leave_holiday = self.env['resource.calendar.leaves'].sudo().search([('th_work_for_leave_state', '=', 'True')])
        list_leave_holiday = []
        day_has_been_compensated = []

        for rec in leave_holiday:
            for day in range((rec.date_to - rec.date_from).days + 1):
                list_leave_holiday += [(rec.date_from + relativedelta(days=day)).date()]
            for record in rec.th_calendar_wfl_ids:
                day_has_been_compensated += [record.th_wfl_date]

        for val in vals_list:
            th_wfl_date = datetime.datetime.strptime(val['th_wfl_date'], "%Y-%m-%d").date()
            if th_wfl_date in list_leave_holiday:
                raise ValidationError(_("%r is a public holiday. Please choose another date." % str(th_wfl_date.strftime('%Y/%m/%d'))))
            if th_wfl_date in day_has_been_compensated:
                raise ValidationError(_("%r has been offset. Please choose another date or re-select a working session." % str(th_wfl_date.strftime('%Y/%m/%d'))))
        res = super(CalendarWorkForLeaveHoliday, self).create(vals_list)
        return res

    def write(self, vals):
        leave_holiday = self.env['resource.calendar.leaves'].sudo().search([('th_work_for_leave_state', '=', 'True')])
        list_leaves = self.env['th.used.time.off'].sudo().search([('th_date_from', '!=', False)]).mapped('th_date')
        list_leave_holiday = []
        day_has_been_compensated = []

        for rec in leave_holiday:
            for day in range((rec.date_to - rec.date_from).days + 1):
                list_leave_holiday += [(rec.date_from + relativedelta(days=day)).date()]
            for record in rec.th_calendar_wfl_ids:
                day_has_been_compensated += [record.th_wfl_date]

        if vals.get('th_wfl_date'):
            th_wfl_date = datetime.datetime.strptime(vals['th_wfl_date'], "%Y-%m-%d").date()
            if th_wfl_date in list_leave_holiday:
                raise ValidationError(_("%r is a public holiday. Please choose another date." % str(th_wfl_date.strftime('%Y/%m/%d'))))
            if th_wfl_date in day_has_been_compensated:
                raise ValidationError(_("%r has been offset. Please choose another date or re-select a working session." % str(th_wfl_date.strftime('%Y/%m/%d'))))

        for rec in self:
            list_offset = rec.sudo().mapped('th_wfl_date')
            for list_leave in list_leaves:
                if list_leave in list_offset:
                    raise ValidationError(_("There is already a leave record, it cannot be changed."))

        res = super(CalendarWorkForLeaveHoliday, self).write(vals)
        return res

    def unlink(self):
        for rec in self:
            rec_id = rec.th_calendar_leave_id.ids

            leaved_offset = self.env['resource.calendar.leaves'].sudo().check_used_offset_date(id_resource=rec_id, date=rec.th_wfl_date)
            if leaved_offset:
                raise ValidationError(_("There is already a leave record, it cannot be changed."))
        return super(CalendarWorkForLeaveHoliday, self).unlink()

    @api.constrains('th_compensated_date', 'th_wfl_date', 'th_wfl_select_session')
    def check_compensation_day(self):
        sunday = 6
        saturday = 5

        user_tz = self.env.user.tz
        date_to_utc = self.th_calendar_leave_id.date_to.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok')).replace(tzinfo=None)
        date_from_utc = self.th_calendar_leave_id.date_from.replace(tzinfo=UTC).astimezone(timezone(user_tz if user_tz else 'Asia/Bangkok')).replace(tzinfo=None)
        for rec in self:
            if rec.th_compensated_date > date_to_utc.date() or rec.th_compensated_date < date_from_utc.date():
                raise ValidationError('Bạn phải chọn ngày bị làm bù trong khoảng thời gian nghỉ lễ')

            if rec.th_compensated_date.weekday() == saturday and rec.th_wfl_select_session == 'all':
                raise ValidationError(f'Ngày "{rec.th_compensated_date}" có phiên làm việc không phù hợp!')

            if rec.th_wfl_date.weekday() == saturday and rec.th_wfl_select_session != 'pm':
                raise ValidationError(f'Ngày bù "{rec.th_wfl_date}" có phiên làm việc không phù hợp!')

            count_all = len(self.search([('th_compensated_date', '=', rec.th_compensated_date)]).filtered(lambda l: l.th_wfl_select_session == 'all'))
            count_am = len(self.search([('th_compensated_date', '=', rec.th_compensated_date)]).filtered(lambda l: l.th_wfl_select_session == 'am'))
            count_pm = len(self.search([('th_compensated_date', '=', rec.th_compensated_date)]).filtered(lambda l: l.th_wfl_select_session == 'pm'))

            if rec.th_compensated_date.weekday() not in [saturday, sunday]:
                if count_am >= 3 or count_pm >= 3 or count_am + count_pm >= 3:
                    raise ValidationError(f'Ngày "{rec.th_compensated_date}" đang vượt quá số phiên có thể làm bù!')

                if count_am < 2 <= count_all + count_am:
                    raise ValidationError(f'Ngày "{rec.th_compensated_date}" đang vượt quá số phiên có thể làm bù!')

                if count_pm < 2 <= count_all + count_pm:
                    raise ValidationError(f'Ngày "{rec.th_compensated_date}" đang vượt quá số phiên có thể làm bù!')

            if rec.th_compensated_date.weekday() == saturday and self.search_count([('th_compensated_date', '=', rec.th_compensated_date)]) > 1:
                raise ValidationError(f'Ngày "{rec.th_compensated_date}" đang đã có ngày làm bù!')


