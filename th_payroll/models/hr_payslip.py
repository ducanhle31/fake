from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError
from odoo import models, fields, api, _, exceptions, SUPERUSER_ID
import calendar


def get_worked_days(time):
    def get_month_days(day_time):
        return calendar.monthrange(day_time.year, day_time.month)[1]

    def get_num_of_sunday(sun_time):
        return len([1 for i in calendar.monthcalendar(sun_time.year, sun_time.month) if i[6] != 0])

    def get_num_of_saturday(sar_time):
        return len([1 for i in calendar.monthcalendar(sar_time.year, sar_time.month) if i[5] != 0])
    return get_month_days(time) - get_num_of_sunday(time) - get_num_of_saturday(time) / 2


class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    th_month_days = fields.Float('Number of worked days', compute='th_compute_month_days', store=True)
    th_code = fields.Many2one(related='contract_id.th_code')
    th_send_mail = fields.Datetime(string="Sent email on", readonly=1)
    th_lcb_line_ids = fields.Many2many("hr.payslip.line", "lcb_line_rel", compute="_th_compute_line_ids", store=True)
    th_tc_line_ids = fields.Many2many("hr.payslip.line", "tc_line_rel", compute="_th_compute_line_ids", store=True)
    th_kpi_line_ids = fields.Many2many("hr.payslip.line", "kpi_line_rel",compute="_th_compute_line_ids", store=True)
    th_gt_line_ids = fields.Many2many("hr.payslip.line", "gt_line_rel",compute="_th_compute_line_ids", store=True)

    @api.depends('line_ids')
    def _th_compute_line_ids(self):
        for rec in self:
            dict_value = {'lcb': [], 'tc': [], 'kpi': [], 'gt': []}
            for line in rec.line_ids:
                if line.total == 0:
                    continue
                line.salary_rule_id.th_type and dict_value[line.salary_rule_id.th_type].append(line.id)
            rec.th_lcb_line_ids = dict_value.get('lcb')
            rec.th_tc_line_ids = dict_value.get('tc')
            rec.th_kpi_line_ids = dict_value.get('kpi')
            rec.th_gt_line_ids = dict_value.get('gt')





    @api.depends('date_from', 'date_to')
    def th_compute_month_days(self):
        for rec in self:
            rec.th_month_days = False
            if rec.date_to and rec.date_from:
                days = (rec.date_to - rec.date_from).days
                num_of_sunday = [rec.date_from + relativedelta(days=x) for x in range(days + 1) if (rec.date_from + relativedelta(days=x)).weekday() == 6]
                num_of_saturday = [rec.date_from + relativedelta(days=x) for x in range(days + 1) if (rec.date_from + relativedelta(days=x)).weekday() == 5]
                rec.th_month_days = (days - len(num_of_sunday) - len(num_of_saturday) / 2) +1

    @api.model
    def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
        res = super().fields_view_get(view_id, view_type, toolbar, submenu)
        if toolbar and 'print' not in res['toolbar']:
            res['toolbar']['print'] = [{'id': self.env['ir.actions.report']._for_xml_id('th_payroll.th_hr_payslip_report').get('id'), 'name': _('Report for Payslip'), 'binding_view_types': 'list,form'},]
        return res

    def action_notify_send_mail(self, view, partner_ids, record_id, message, mail_name, employee, note=''):
        td = datetime.now() + relativedelta(hours=7)
        td = td.strftime('%H:%M %d-%m-%Y')

        month = int(self.date_from.month)
        year = int(self.date_from.year)
        date_start = f'{month}/1/{year}'
        date_end = f'{month + 1}/1/{year}'
        calendar_format = calendar.monthcalendar(year, month)
        number_of_date = calendar.monthrange(year, month)[-1]
        sundays = [self.date_from + relativedelta(days=x) for x in range(number_of_date + 1) if (self.date_from + relativedelta(days=x)).weekday() == 6]
        saturday = [self.date_from + relativedelta(days=x) for x in range(number_of_date + 1) if (self.date_from + relativedelta(days=x)).weekday() == 5]
        values = {'employee': employee.name,
                  'o': self,
                  'email': employee.work_email,
                  'date_start': self.date_from,
                  'date_end': self.date_to,
                  'number_of_date': number_of_date,
                  'number_of_working': int(number_of_date - len(sundays) - len(saturday)* 0.5),
                  'month': f'{month}/ {year}',
                  'td':td
                  }
        values['body'] = calendar_format
        workentry = self.env['hr.work.entry'].read_group(domain=[('employee_id', '=', employee.id), ('date_start', '>=', date_start), ('date_start', '<', date_end)],
                                                         fields=['th_workentry_day', 'sum_duration:sum(duration)'],
                                                         groupby=['th_workentry_day'],
                                                         orderby='th_workentry_day')
        workentry_by_date = {_.get('th_workentry_day'): _.get('sum_duration') / 8 for _ in workentry}
        paid_ids = self.env['hr.work.entry'].search([('employee_id', '=', employee.id), ('date_start', '>=', date_start), ('date_start', '<', date_end), ('work_entry_type_id.code', '=', 'PAL')])
        day_paid = [work.date_start.strftime('%d') for work in paid_ids]
        values['day_paid'] = ', '.join(day_paid)
        values['day_paid_leave'] = int(len(paid_ids))
        values['total_date'] = round(sum(workentry_by_date.values()), 2) + float(len(paid_ids))
        values['workentry_by_date'] = workentry_by_date
        values['actual_working_day'] = round(sum(workentry_by_date.values()), 2)
        assignation_msg = self.env['ir.qweb']._render(view, values, minimal_qcontext=True)
        assignation_msg = self.env['mail.render.mixin']._replace_local_links(assignation_msg)
        try:
            self.sudo().message_notify(
                subject=mail_name,
                body=assignation_msg,
                partner_ids=partner_ids,
                record_name=record_id.display_name,
                email_layout_xmlid='mail.mail_notification_light',
            )
        except Exception as e:
            raise exceptions.UserError(e)

    def send_email_to_employee(self):
        for rec in self:
            view = 'th_payroll.th_report_payslip_document'
            mail_name = f'Phiếu công tháng {self.date_from.month}/ {self.date_from.year}'
            message = 'Bạn có phiếu đánh giá chất lượng hàng cần xác nhận: {} - {} ngày còn lại'
            rec.with_user(SUPERUSER_ID).action_notify_send_mail(view, rec.employee_id.user_id.partner_id.ids, rec, message, mail_name, self.employee_id)
            rec.write({'th_send_mail': fields.Datetime.now()})

    def open_wizard(self):
        return {
            'name': _('Union report'),
            'view_mode': 'form',
            'res_model': 'th.report.selection',
            'type': 'ir.actions.act_window',
            'target': 'new',

        }

    def _get_worked_day_lines(self, domain=None, check_out_of_contract=True):
        """
        :returns: a list of dict containing the worked days values that should be applied for the given payslip
        """
        res = []
        # fill only if the contract as a working schedule linked
        self.ensure_one()
        contract = self.contract_id
        if contract.resource_calendar_id:
            res = self._get_worked_day_lines_values(domain=domain)
            if not check_out_of_contract:
                return res

            # If the contract doesn't cover the whole month, create
            # worked_days lines to adapt the wage accordingly
            out_days, out_hours = 0, 0
            reference_calendar = self._get_out_of_contract_calendar()
            if self.date_from < contract.date_start:
                start = fields.Datetime.to_datetime(self.date_from)
                stop = fields.Datetime.to_datetime(contract.date_start) + relativedelta(days=-1, hour=23, minute=59)
                out_time = reference_calendar.get_work_duration_data(start, stop, compute_leaves=False, domain=['|', ('work_entry_type_id', '=', False), ('work_entry_type_id.is_leave', '=', False)])
                out_days += out_time['days']
                out_hours += out_time['hours']
            if contract.date_end and contract.date_end < self.date_to:
                start = fields.Datetime.to_datetime(contract.date_end) + relativedelta(days=1)
                stop = fields.Datetime.to_datetime(self.date_to) + relativedelta(hour=23, minute=59)
                out_time = reference_calendar.get_work_duration_data(start, stop, compute_leaves=False, domain=['|', ('work_entry_type_id', '=', False), ('work_entry_type_id.is_leave', '=', False)])
                out_days += out_time['days']
                out_hours += out_time['hours']

            # if out_days or out_hours:
            #     work_entry_type = self.env.ref('hr_payroll.hr_work_entry_type_out_of_contract')
            #     res.append({
            #         'sequence': work_entry_type.sequence,
            #         'work_entry_type_id': work_entry_type.id,
            #         'number_of_days': out_days,
            #         'number_of_hours': out_hours,
            #     })
        return res

    @api.constrains('employee_id', 'payslip_run_id')
    def _constrain_employee_payslip_batch(self):
        for rec in self:
            if rec.sudo().search([('id', '!=', rec.id), ('employee_id', '=', rec.employee_id.id), ('payslip_run_id', '=', rec.payslip_run_id.id)]):
                raise ValidationError(_('Một nhân viên chỉ có thể có một phiếu lương cho mỗi đợt trả lương!'))

    def action_payslip_cancel(self):
        if self.filtered(lambda slip: slip.state == 'paid'):
            raise UserError(_("Cannot cancel a payslip that is paid."))
        self.write({'state': 'cancel'})
        self.mapped('payslip_run_id').action_close()
