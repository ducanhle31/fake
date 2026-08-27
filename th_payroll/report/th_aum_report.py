# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta, datetime, date
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
from odoo.addons.resource.models.resource import float_to_time
import calendar

kpi_dict = {'BASIC': 'Lương ngày công',
            'GROSS': 'Lương cơ bản',
            'NET': 'Lương thực nhận',
            'KPI2': 'KPI2',
            'KPI3': 'HCKT - KPI 3',
            'L8': 'Số L8',
            'L5A': 'Số L5a',
            'TCT': 'Thưởng đạt chỉ tiêu kế hoạch',
            'QLHT': 'Quản lý học tâp',
            'TSCN': 'Tuyển sinh cử nhân',
            'MH': 'Môn học',
            'L4VMC': 'L4 chương trình VMC',
            'HSBG': 'Số hồ sơ bàn giao',
            'KPI4': 'Khối công nghệ - KPI 4',
            'KPI5': 'Hỗ trợ/quản lý - KPI 5',
            'L2': 'L2',
            'HPDH': 'Học viên nộp học phí đúng hạn',
            'HPQH': 'Học viên nộp học phí quá hạn',
            'TSVMC': 'Tuyển sinh VMC',
            'KNGV': 'Kết nối giáo viên',
            'HLAOF': 'Chỉnh sửa học liệu AOF',
            'THST': 'Thu hồ sơ thiếu',
}

class AttendancePeriodWizardAll(models.TransientModel):
    _name = 'report.th_payroll.th_aum_report'
    _description = "AUM Payslip report"
    _inherit = 'report.report_xlsx.abstract'

    th_month = fields.Selection([('1', 'tháng 1'), ('2', 'tháng 2'),
                                 ('3', 'tháng 3'), ('4', 'tháng 4'),
                                 ('5', 'tháng 5'), ('6', 'tháng 6'),
                                 ('7', 'tháng 7'), ('8', 'tháng 8'),
                                 ('9', 'tháng 9'), ('10', 'tháng 10'),
                                 ('11', 'tháng 11'), ('12', 'tháng 12')], string='Month')
    th_year = fields.Integer('Year', required=True)


    def generate_xlsx_report(self, workbook, data, partners):
        worksheet = workbook.add_worksheet('Báo báo bảng lương')
        self.generate_header(workbook, data, partners, worksheet)
        self.generate_content(workbook, data, partners, worksheet)
        self.format_sheet(worksheet)

    def generate_content(self, workbook, data, partners, worksheet):
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy', 'right': 1, 'bottom': 3})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3})
        number_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11,
             'num_format': '_(* #,##0.0_);_(* (#,##0.0);_(* "-"??_);_(@_)', 'right': 1, 'bottom': 1})

        # Generate data
        start_date = date(int(partners.th_year), int(partners.th_month), 1)
        end_date = start_date + relativedelta(months=1)
        payslips = self.env['hr.payslip'].search([('date_from', '>=', start_date), ('date_to', '<', end_date)])
        start_row_index = 4
        index = 1
        for payslip in payslips:
            employee = payslip.sudo().employee_id
            data_dict = {}
            for line in payslip.line_ids:
                rule_code = line.salary_rule_id.code
                data_dict[rule_code] = line.total
            worksheet.write(start_row_index, 0, index, normal_format)
            worksheet.write(start_row_index, 1, employee.registration_number or "", normal_format)
            worksheet.write(start_row_index, 2, employee.name, normal_format)
            worksheet.write(start_row_index, 3, employee.department_id.name or "", normal_format)
            worksheet.write(start_row_index, 4, employee.work_email or employee.th_email or "", normal_format)
            worksheet.write(start_row_index, 5, employee.mobile_phone or employee.work_phone or employee.phone or "", normal_format)
            worksheet.write(start_row_index, 6, employee.th_joined_date or "", date_format)
            worksheet.write(start_row_index, 7, payslip.number or "", date_format)
            col = 8
            for key in kpi_dict.keys():
                worksheet.write(start_row_index, col, data_dict.get(f"{key}", 0), number_format)
                col +=1
            start_row_index += 1
            index += 1




    def generate_header(self, workbook,data, partners, worksheet):
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        # Generate Header
        worksheet.merge_range("A1:AD1", "Báo cáo bảng lương", title_format)
        worksheet.merge_range("A2:AD2", f"Tháng {partners.th_month} năm  {partners.th_year}", title_format)
        worksheet.write(3, 0, 'STT', header_format)
        worksheet.write(3, 1, 'Mã N.Viên:', header_format)
        worksheet.write(3, 2, 'Tên N.Viên', header_format)
        worksheet.write(3, 3, 'Phòng ban', header_format)
        worksheet.write(3, 4, 'Email', header_format)
        worksheet.write(3, 5, 'SDT', header_format)
        worksheet.write(3, 6, 'Ngày bắt đầu làm việc', header_format)
        worksheet.write(3, 7, 'Mã phiếu lương', header_format)
        col = 8
        for value in kpi_dict.values():
            worksheet.write(3, col, value, header_format)
            col +=1

    def format_sheet(self, worksheet):
        # Format Excel
        worksheet.set_column("C:J", 23)
        worksheet.set_column("K:AC", 14)

    def action_generate_excel_report(self):
        return self.env.ref('th_payroll.th_aum_payslip_report_xlsx').report_action(self)