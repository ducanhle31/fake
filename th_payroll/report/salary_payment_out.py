# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.exceptions import ValidationError
from datetime import datetime
from datetime import date


class SalaryPaymentOut(models.AbstractModel):
    _name = 'report.th_payroll.salary_payment_out'
    _description = 'Báo cáo thanh toán tiền lương'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, objs):
        sheet = workbook.add_worksheet()
        bold = workbook.add_format({'bold': True})
        bold.set_fg_color('#FF0000')
        bold.set_align('center')
        bold.set_align('vcenter')
        bold.set_text_wrap()
        bold.set_font_name('Times New Roman')
        bold.set_border(1)

        bold2 = workbook.add_format()
        bold2.set_align('center')
        bold2.set_align('vcenter')
        bold2.set_text_wrap()
        bold2.set_font_name('Times New Roman')

        bold3 = workbook.add_format({'num_format': '#,##0'})
        bold3.set_align('center')
        bold3.set_align('vcenter')
        bold3.set_text_wrap()
        bold3.set_font_name('Times New Roman')

        headers = [
            'Txn Reference \n Số tham chiếu',
            'Amount (VND) \n Số tiền chuyển',
            'Beneficiary Name \n Tên người nhận',
            'Account Number \n Tài khoản nhận',
            'Remarks \n Nội dung',
            'Ben Bank \n Ngân hàng chuyển',
            'Province \n Địa bàn',
            'Brand \n Chi nhánh',
            'Validation \n Kiểm tra',
        ]
        sheet.write_row(0, 0, headers, bold)
        datas = []
        for obj in objs.filtered(lambda d: d.employee_id and d.employee_id.bank_account_id and d.employee_id.bank_account_id.bank_id and d.employee_id.bank_account_id.bank_id.bic != 'TCB'):
            obj = obj.sudo()
            datas.append([obj.number if obj.number else '',
                      obj.line_ids.filtered_domain([('code', '=', 'NET')]).amount if obj.line_ids.filtered_domain([('code', '=', 'NET')]).amount else '',
                      obj.employee_id.bank_account_id.partner_id.name if obj.employee_id.bank_account_id.partner_id.name else '',
                      obj.employee_id.bank_account_id.acc_number if obj.employee_id.bank_account_id.acc_number else '',
                      f'Thanh toán {obj.name}' if obj.name else '',
                      obj.employee_id.bank_account_id.bank_id.name if obj.employee_id.bank_account_id.bank_id else '',
                      obj.employee_id.bank_account_id.bank_id.city if obj.employee_id.bank_account_id.bank_id.city else '',
                      obj.employee_id.bank_account_id.th_branch_name if obj.employee_id.bank_account_id.th_branch_name else '',
                      'OK' if obj.state == 'paid' else '',
                          ])
        stt = 1
        for data in datas:
            sheet.write(stt, 0, data[0], bold2)
            sheet.write(stt, 1, data[1], bold3)
            sheet.write_row(stt, 2, data[2:], bold2)
            stt += 1

        sheet.set_column(0, 8, 25)
        sheet.set_column(4, 4, 55)