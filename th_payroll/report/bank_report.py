from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.float_utils import float_round
from odoo.tools.misc import format_date
from datetime import timedelta, datetime, date, time
from dateutil.rrule import *


class THPBankReport(models.AbstractModel):
    _name = 'bank.report'
    _inherit = "th.report"
    _description = 'Bank Report'

    filter_date = {
        'mode': 'range',
        'filter': 'this_month',
    }
    filter_product = False

    def index_child_header(self, options):
        structure = self.env['hr.payroll.structure'].search([('schedule_pay', '=', 'monthly')], limit=1)
        rules = self.env['hr.salary.rule'].search([('struct_id', '=', structure.id)])
        index = [[8, 0, 3], [12, 3, len(rules)+3]]
        return index

    @api.model
    def _get_columns_name(self, options):
        structure = self.env['hr.payroll.structure'].search([('schedule_pay', '=', 'monthly')], limit=1)
        rules = self.env['hr.salary.rule'].search([('struct_id', '=', structure.id)], order="id")
        columns_names = [
            {'name': f'STT', 'rowspan': 2, 'style': 'width:100px !important; border: 1px solid #e6e6e6; background-color: #C0C0C0;'},
            {'name': 'Từ ngày', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Đến ngày', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Mã thành viên', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Tên thành viên', 'rowspan': 2, 'style': 'width:100px; background-color: #C0C0C0;'},
            {'name': 'Chức danh', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'Phòng ban', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'Email', 'rowspan': 2, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;'},
            {'name': 'Các thông tin liên quan tài khoản ngân hàng', 'rowspan': 1, 'colspan': 3, 'style': ' text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Loại hợp đồng', 'rowspan': 2, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Các thành phần cấu thành lương', 'rowspan': 1,'colspan': len(rules), 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
            {'name': 'Tổng lương chi trả', 'rowspan': 2, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
        ]
        return columns_names

    @api.model
    def _get_child_columns_name(self, options):
        columns_names = [{'name': f'Tên ngân hàng', 'rowspan': 1, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
                         {'name': f'Số tài khoản', 'rowspan': 1, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },
                         {'name': f'Người thụ hưởng', 'rowspan': 1, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },]
        structure = self.env['hr.payroll.structure'].search([('schedule_pay', '=', 'monthly')], limit=1)
        rules = self.env['hr.salary.rule'].search([('struct_id', '=', structure.id)], order="id")
        for rule in rules:
            columns_names.append({'name': f'{rule.name}', 'rowspan': 1, 'colspan': 1, 'style': 'width:100px; text-align:center; white-space:pre-line; background-color: #C0C0C0;' },)
        return columns_names

    def _get_lines(self, options, line_id=None):
        date_from = format_date(self.env, options['date']['date_from'])
        date_to = format_date(self.env, options['date']['date_to'])
        structure = self.env['hr.payroll.structure'].search([('schedule_pay', '=', 'monthly')], limit=1)
        rules = self.env['hr.salary.rule'].search([('struct_id', '=', structure.id)], order="id")
        data = self._do_query(options)
        stt = 1
        result_lines = []
        for line in data:

            result_line = {
                'id': stt,
                'level': 0,
                'name':stt,
                'columns': [
                    {'name': date_from},
                    {'name': date_to},
                    {'name': line['registration_number']},
                    {'name': line['name']},
                    {'name': line['job_name']},
                    {'name': line['department_name']},
                    {'name': line['work_email']},
                    {'name': line['acc_number']},
                    {'name': line['bank_name']},
                    {'name': line['acc_holder_name']},
                ],
            }
            result_lines.append(result_line)
            stt += 1

        return []

    def _do_query(self, options):
        query = self._get_query(options)
        self._cr.execute(query)
        result = self._cr.dictfetchall()
        return result

    def _get_query(self, options):
        date_from = options['date']['date_from']
        date_to = options['date']['date_to']
        return f'''
            select he.registration_number,he.name,hj.name as job_name, hd.name as department_name, he.work_email, rpb.acc_number, rb.name as bank_name, rpb.acc_holder_name, hct.name
            from hr_employee he
            Join hr_department hd on he.department_id = hd.id
            JOIN hr_contract hc on he.contract_id = hc.id
            JOIN hr_contract_type hct on hct.id = hc.contract_type_id
            JOIN hr_payslip hp on he.id = hp.employee_id
            JOIN hr_job hj on he.job_id = hj.id
            JOIN res_partner_bank rpb on rpb.id = he.bank_account_id
            JOIN res_bank rb on rpb.bank_id = rb.id
            where hp.date_from BETWEEN '{date_from}' AND '{date_to}' and hp.date_to BETWEEN '{date_from}' AND '{date_to}'
            group by he.id,hj.id, hd.id, hct.id, rpb.id, rb.id;
        '''
