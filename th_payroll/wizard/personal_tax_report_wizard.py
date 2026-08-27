# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError



class PersonalTaxXlsx(models.TransientModel):
    _name = 'report.th_payroll.personal_tax_xlsx'
    _description = 'Báo cáo thuế thu nhập cá nhân'
    _inherit = 'report.report_xlsx.abstract'

    th_month = fields.Selection([('1', 'January'),
                                 ('2', 'February'),
                                 ('3', 'March'),
                                 ('4', 'April'),
                                 ('5', 'May'),
                                 ('6', 'June'),
                                 ('7', 'July'),
                                 ('8', 'August'),
                                 ('9', 'September'),
                                 ('10', 'October'),
                                 ('11', 'November'),
                                 ('12', 'December')], string='Month', required=1)
    th_year = fields.Integer('Year')

    def action_generate_report(self):
        try:
            report = self.env.ref('th_payroll.th_personal_tax_report_xlsx')
            return report.report_action(self)
        except:
            raise ValidationError(_('Error when generate report, please contact administrator'))

    def generate_xlsx_report(self, workbook, data, records):
        sheet = workbook.add_worksheet('05-1BK-QTT-TNCN')
        self.format_xlsx_sheet(sheet)
        self.generate_thead(workbook, sheet)
        row_index = 4
        self.generate_sub_thead(workbook, sheet, row_index)
        row_index += 1

        month = int(records.th_month)
        year = int(records.th_year)
        date_from = date(year=year, month=month, day=1)
        date_to = date_from + relativedelta(months=1)
        payslips = self.env['hr.payslip'].search([('date_from', '>=', date_from), ('date_from', '<', date_to)])
        self.gerenate_data(workbook, sheet, payslips, row_index)

    def format_xlsx_sheet(self, sheet):
        sheet.set_row(1, 22.5)
        sheet.set_row(2, 16.5)
        sheet.set_row(3, 57)

        sheet.set_column(1, 1, 5.29)
        sheet.set_column(2, 5, 26)
        sheet.set_column(6, 7, 6.86)
        sheet.set_column(8, 23, 17)
        sheet.set_column(24, 24, 8.43)

    def generate_thead(self, workbook, sheet):
        thead_format = workbook.add_format(
            {'bold': True, 'font_size': 8, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'bg_color': '#CCFFCC', 'border': 1, 'font_name': 'Arial'})
        sheet.merge_range('B2:B4', 'STT', thead_format)
        sheet.merge_range('C2:C4', 'Họ và tên', thead_format)
        sheet.merge_range('D2:D4', 'Mã số thuế', thead_format)
        sheet.merge_range('E2:E4', 'Loại giấy tờ', thead_format)
        sheet.merge_range('F2:F4', 'Số CMND/Hộ chiếu', thead_format)
        sheet.merge_range('G2:G4', 'Cá nhân uỷ quyền quyết toán thay', thead_format)
        sheet.merge_range('H2:H4', 'CN nước ngoài ủy quyền quyết toán dưới 12 tháng', thead_format)

        sheet.merge_range('I2:L2', 'Thu nhập chịu thuế', thead_format)
        sheet.merge_range('I3:I4', 'Tổng số', thead_format)
        sheet.merge_range('J3:J4', 'Trong đó: TNCT tại tổ chức trước khi điều chuyển (trường hợp có đánh dấu vào chỉ tiêu [04] tại Tờ khai 05/QTT-TNCN)', thead_format)
        sheet.merge_range('K3:K4', 'Trong đó: thu nhập chịu thuế được miễn theo Hiệp định', thead_format)
        sheet.merge_range('L3:L4', 'Trong đó: thu nhập chịu thuế được miễn theo quy định của Hợp đồng dầu khí', thead_format)

        sheet.merge_range('M2:Q2', 'Các khoản giảm trừ', thead_format)
        sheet.merge_range('M3:M4', 'Số lượng NPT tính giảm trừ', thead_format)
        sheet.merge_range('N3:N4', 'Số tiền giảm trừ gia cảnh', thead_format)
        sheet.merge_range('O3:O4', 'Từ thiện, nhân đạo, khuyến học', thead_format)
        sheet.merge_range('P3:P4', 'Bảo hiểm được trừ', thead_format)
        sheet.merge_range('Q3:Q4', 'Quỹ hưu trí tự nguyện được trừ', thead_format)

        sheet.merge_range('R2:R4', 'Thu nhập tính thuế', thead_format)

        sheet.merge_range('S2:T2', 'Số thuế TNCN đã khấu trừ', thead_format)
        sheet.merge_range('S3:S4', 'Số thuế TNCN đã khấu trừ', thead_format)
        sheet.merge_range('T3:T4', 'Trong đó: số thuế đã khấu trừ tại tổ chức trước khi điều chuyển (trường hợp có đánh dấu vào chỉ tiêu [04] tại Tờ khai 05/QTT', thead_format)

        sheet.merge_range('U2:W2', 'Chi tiết kết quả quyết toán thay cho cá nhân nộp thuế', thead_format)
        sheet.merge_range('U3:U4', 'Tổng số thuế phải nộp', thead_format)
        sheet.merge_range('V3:V4', 'Số thuế đã nộp thừa', thead_format)
        sheet.merge_range('W3:W4', 'Số thuế còn phải nộp', thead_format)
        sheet.merge_range('X2:X4', 'Cá nhân có số thuế được miễn do có số thuế còn phải nộp từ 50.000 đồng trở xuống', thead_format)
        sheet.merge_range('Y2:Y5', 'Mã loại giấy tờ', thead_format)

    def generate_sub_thead(self, workbook, sheet, row_index):
        thead_format = workbook.add_format(
            {'bold': True, 'font_size': 8, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'bg_color': '#CCFFCC', 'border': 1, 'font_name': 'Arial'})
        thead = {1: '[06]', 2: '[07]', 3: '[08]', 4: '[09a]', 5: '[09]', 6: '[10]',
                 7: '[11]', 8: '[12]', 9: '[13]', 10: '[14]', 11: '[15]', 12: '[16]',
                 13: '[17]',  14: '[18]', 15: '[19]', 16: '[20]', 17: '[21]', 18: '[22]',
                 19: '[23]', 20: '[24]', 21: '[25]', 22: '[26]', 23: '[27]'
                 }
        for col_index, value in thead.items():
            sheet.write(row_index, col_index, value, thead_format)

    def gerenate_data(self, workbook, sheet, records, row_index):
        data_normal_format = workbook.add_format(
            {'bold': True, 'font_size': 8, 'border': 1, 'font_name': 'Arial', 'num_format': '@'})
        data_readonly_format = workbook.add_format(
            {'bold': True, 'font_size': 8, 'bg_color': '#DDEBF7', 'border': 1, 'font_name': 'Arial', 'num_format': '@'})
        data_num_format = workbook.add_format({
            'bold': True, 'font_size': 8, 'border': 1, 'num_format': '#,###'
        })
        data_num_readonly = workbook.add_format({
            'bold': True, 'font_size': 8, 'bg_color': '#DDEBF7', 'border': 1, 'num_format': '#,###'
        })
        stt = 1
        for rec in records:
            contract = rec.employee_id.contract_id
            employee = rec.employee_id
            # Processing data
            emp_name = employee.name
            emp_tax_no = employee.th_tax_no if employee.th_tax_no else ''
            emp_id_type_name = employee.th_type_of_id_name if employee.th_type_of_id_name else ''
            identification_no = employee.identification_id if employee.identification_id else ''
            authorized_PIT_finalization = True
            authorized_PIT_finalization_for_foreigner = False
            tax_application = rec.line_ids.filtered(lambda l: l.code == 'TAP').total
            taxable_incomes_old_company = 0
            nontax_income_under_agreement = 0
            nontax_income_under_petrolium_contract = 0
            number_of_dependant = contract.number_of_dependant
            deduction_family_circumstances = contract.deduction_family_circumstances if contract.deduction_family_circumstances else 0
            charitable_deducted = contract.charitable_deducted if contract.charitable_deducted else 0
            insurance_is_deducted = contract.insurance_is_deducted
            superannuation_deducted = contract.superannuation_deducted
            pit_withheld = contract.pit_withheld if contract.pit_withheld else 0
            tax = rec.line_ids.filtered(lambda l: l.code == 'TAX').total
            overpaid_tax = 0
            remain_tax_payable = 0
            free_tax_under_50k = False
            type_of_id = employee.th_type_of_id

            # Put data to dict and write to sheet
            tbody = {
                1: {'data': stt, 'format': data_normal_format},
                2: {'data': emp_name, 'format': data_normal_format},
                3: {'data': emp_tax_no, 'format': data_normal_format},
                4: {'data': emp_id_type_name, 'format': data_normal_format},
                5: {'data': identification_no, 'format': data_normal_format},
                6: {'data': authorized_PIT_finalization, 'format': data_normal_format},
                7: {'data': authorized_PIT_finalization_for_foreigner, 'format':data_normal_format},
                8: {'data': tax_application, 'format': data_num_format},
                9: {'data': taxable_incomes_old_company, 'format': data_num_format},
                10: {'data': nontax_income_under_agreement, 'format': data_num_format},
                11: {'data': nontax_income_under_petrolium_contract, 'format': data_num_format},
                12: {'data': number_of_dependant, 'format': data_num_readonly},
                13: {'data': deduction_family_circumstances, 'format': data_num_format},
                14: {'data': charitable_deducted, 'format': data_num_format},
                15: {'data': insurance_is_deducted, 'format': data_num_format},
                16: {'data': superannuation_deducted, 'format': data_num_format},
                17: {'data': tax_application, 'format': data_num_readonly},
                18: {'data': pit_withheld, 'format': data_num_format},
                19: {'data': taxable_incomes_old_company, 'format': data_num_format},
                20: {'data': tax, 'format': data_num_readonly},
                21: {'data': overpaid_tax, 'format': data_num_readonly},
                22: {'data': remain_tax_payable, 'format': data_num_readonly},
                23: {'data': free_tax_under_50k, 'format':data_readonly_format},
                24: {'data': type_of_id, 'format': data_readonly_format}
            }

            for col_index, value in tbody.items():
                sheet.write(row_index, col_index, value.get('data'), value.get('format'))

            stt += 1
            row_index += 1
