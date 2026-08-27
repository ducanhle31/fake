from odoo import api, fields, models
import calendar
from datetime import datetime


def get_worked_hours(time):
    def get_month_days(day_time):
        return calendar.monthrange(day_time.year, day_time.month)[1]

    def get_num_of_sunday(sun_time):
        return len([1 for i in calendar.monthcalendar(sun_time.year, sun_time.month) if i[6] != 0])

    def get_num_of_saturday(sar_time):
        return len([1 for i in calendar.monthcalendar(sar_time.year, sar_time.month) if i[5] != 0])

    return (get_month_days(time) - get_num_of_sunday(time) - get_num_of_saturday(time) / 2) * 8


class HrPayslipWorkedDays(models.Model):
    _inherit = 'hr.payslip.worked_days'

    th_num_of_days = fields.Float('Number of days', compute='th_compute_worked_time', store=True)
    th_num_of_hours = fields.Float('Number of hours', compute='th_compute_worked_time', store=True)
    th_code = fields.Char(related='work_entry_type_id.code', store=True)

    @api.depends('payslip_id.employee_id')
    def th_compute_worked_time(self):
        for rec in self:
            rec.th_num_of_days, rec.th_num_of_hours = 0, 0
            if rec.payslip_id.employee_id:
                attendance_data = self.env['hr.work.entry'].search([('employee_id', '=', rec.payslip_id.employee_id.id), ('work_entry_type_id', '=', rec.work_entry_type_id.id), ('date_start', '>=', datetime.combine(rec.payslip_id.date_from, datetime.min.time())), ('date_stop', '<=', datetime.combine(rec.payslip_id.date_to, datetime.max.time()))])
                if attendance_data:
                    rec.th_num_of_hours = sum(attendance_data.mapped('duration'))
                    rec.th_num_of_days = rec.th_num_of_hours / 8

    @api.depends('is_paid', 'th_num_of_hours', 'th_num_of_days', 'payslip_id', 'payslip_id.normal_wage', 'payslip_id.sum_worked_hours', 'payslip_id.contract_id.th_factor')
    def _compute_amount(self):
        for rec in self:
            rec.amount = (rec.th_num_of_hours / get_worked_hours(rec.payslip_id.date_from) * rec.payslip_id.contract_id.wage) * rec.payslip_id.contract_id.th_factor if rec.th_num_of_hours and rec.payslip_id and rec.payslip_id.struct_id not in rec.work_entry_type_id.unpaid_structure_ids else False
