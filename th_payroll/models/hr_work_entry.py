from datetime import timedelta, datetime
import calendar
from dateutil.relativedelta import relativedelta
from pytz import timezone, UTC
from odoo import fields, models, api, _


class HrWorkEntries(models.Model):
    _inherit = 'hr.work.entry'

    th_workentry_day = fields.Integer(compute="_compute_th_workentry_day", store=True)
    date_stop = fields.Datetime(compute=False, store=True, readonly=False, string='To')

    @api.depends('date_start')
    def _compute_th_workentry_day(self):
        for rec in self:
            rec.th_workentry_day = rec.date_start.day if rec.date_start else 0

    def _get_duration(self, date_start, date_stop):
        if not date_start or not date_stop:
            return 0
        dt = date_stop - date_start
        return dt / timedelta(hours=4) * 4 if dt.seconds < 14400 else 4

    @api.depends('date_stop', 'date_start', 'employee_id')
    def _compute_duration(self):
        for rec in self:
            date_start = rec.date_start
            date_stop = rec.date_stop
            if rec.date_start.hour == rec.date_stop.hour == 5 or (rec.date_start.hour < 1 and rec.date_stop.hour < 1) or (rec.date_start.hour >= 10 and rec.date_stop.hour >= 10):
                rec.duration = 0
                return
            if rec.date_start.hour < 1:
                date_start = rec.date_start.replace(hour=1, minute=0, second=0)
            if 5 <= rec.date_start.hour < 6:
                date_start = rec.date_start.replace(hour=6, minute=0, second=0)
            if 5 <= rec.date_stop.hour < 6 or (rec.date_start.hour < 5 and rec.date_stop.hour > 5):
                date_stop = rec.date_stop.replace(hour=5, minute=0, second=0)
            if rec.date_stop.hour >= 10:
                date_stop = rec.date_stop.replace(hour=10, minute=0, second=0)
            rec.duration = rec._get_duration(date_start, date_stop)

    def confirm_attendance_work_entry(self):
        self.search([('date_start', '>=', fields.Datetime.to_datetime(self._context.get('default_date_start'))),
                     ('date_stop', '<=', fields.Datetime.to_datetime(self._context.get('default_date_end'))),
                     ('employee_id', 'in', self._context.get('active_employee_ids'))]).filtered(lambda e: e.state == 'draft').state = 'validated'