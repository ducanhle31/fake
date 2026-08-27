from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.http import request


class SelectionReportWizad(models.TransientModel):
    _name = 'th.report.selection'
    _description = 'purchase.order.selection'


    th_quarter = fields.Selection([('q1', 'Q1'), ('q2', 'Q2'), ('q3', 'Q3'), ('q4', 'Q4'), ], string="Quarter")
    report_tcp = fields.Boolean(default=False)
    th_month = fields.Selection([('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'), ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'), ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December'), ], string="Month")
    th_report_act = fields.Char()
    year = fields.Integer(string='Year', required=True,)

    def default_get(self, default_fields):
        res = super(SelectionReportWizad, self).default_get(default_fields)
        filter = request.session.get('session_filter_all', {})
        today = fields.Date.today().month
        if 1 <= today <= 3:
            res['th_quarter'] = 'q1'
        elif 4 <= today <= 6:
            res['th_quarter'] = 'q2'
        elif 7 <= today <= 9:
            res['th_quarter'] = 'q3'
        else:
            res['th_quarter'] = 'q4'
        res['th_month'] = f'{today}'
        return res

    def get_report_customs(self):
        data = {}
        if not self.report_tcp:
            report = self.env.ref('th_payroll.action_report_th_trade_union_fees_must_be_paid')
            today = fields.Date.today()
            if self.th_quarter == 'q1':
                data = {
                    'start_date': today + relativedelta(month=1, day=1, year=self.year),
                    'end_date':  today + relativedelta(month=3, day=31, year=self.year),
                    'today':  today,
                    'template_name':  1,
                }
            if self.th_quarter == 'q2':
                data = {
                    'start_date': today + relativedelta(month=4, day=1, year=self.year),
                    'end_date':  today + relativedelta(month=6, day=30, year=self.year),
                    'today':  today,
                    'template_name':  2,
                }
            if self.th_quarter == 'q3':
                data = {
                    'start_date': today + relativedelta(month=7, day=1, year=self.year),
                    'end_date':  today + relativedelta(month=9, day=30, year=self.year),
                    'today':  today,
                    'template_name':  3,
                }
            if self.th_quarter == 'q4':
                data = {
                    'start_date': today + relativedelta(month=10, day=1, year=self.year),
                    'end_date':  today + relativedelta(month=12, day=31, year=self.year),
                    'today':  today,
                    'template_name':  4,
                }

            return report.report_action(self.env['hr.payslip'].browse(self._context.get('active_id')), data)
        else:

            act_report = f'th_payroll.' + self.th_report_act
            report = self.env.ref(act_report)
            today = fields.Date.today()
            domain = [('date_from', '>=', today + relativedelta(month=1, day=1, year=self.year) + relativedelta(months=int(self.th_month) -1 )),
                      ('date_to', '<=', today + relativedelta(month=1, day=1, year=self.year) + relativedelta(months=int(self.th_month), days=-1))]
            if self.env['hr.payslip'].search(domain):
                # aum payroll
                if self.th_report_act == 'action_th_aum_payroll_report':
                    data = {
                        'start_date': today + relativedelta(month=1, day=1, year=self.year) + relativedelta(months=int(self.th_month)),
                        'end_date': today + relativedelta(month=1, day=1, year=self.year) + relativedelta(months=int(self.th_month)+1, days=-1),
                        'today': today,
                    }
                    self.env.ref(act_report).sudo().write({'name': f'{self.year}.{self.th_month}-Payroll structure'})
                    return report.report_action(self.env['hr.payslip'].search(domain), data)
                payslip = self.env['hr.payslip'].search(domain).filtered(lambda s: s.state in ['done', 'paid'])
                # in TCB
                if self.th_report_act == 'th_salary_payment_in_report_action':
                    payslip = self.env['hr.payslip'].search(domain).filtered(lambda s: s.state in ['done', 'paid'] and s.employee_id and s.employee_id.bank_account_id and s.employee_id.bank_account_id.bank_id and s.employee_id.bank_account_id.bank_id.bic == 'TCB')
                # out TCB
                if self.th_report_act == 'th_salary_payment_out_report_action':
                    payslip = self.env['hr.payslip'].search(domain).filtered(lambda s: s.state in ['done', 'paid'] and s.employee_id and s.employee_id.bank_account_id and s.employee_id.bank_account_id.bank_id and s.employee_id.bank_account_id.bank_id.bic != 'TCB')
                if not payslip:
                    raise ValidationError(_(f'No matching payslip'))
                else:
                    return report.report_action(payslip, data)
            else:
                month = f"0{int(self.th_month)}" if int(self.th_month) < 10 else int(self.th_month)
                raise ValidationError(_(f'Salary slip not found for {month}/{self.year}.'))