from dateutil.relativedelta import relativedelta

from odoo import models, _
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime
from datetime import date


class ImporeSapoXlsx(models.AbstractModel):
    _name = 'report.th_payroll.th_trade_union_fees_must_be_paid'
    _description = 'Báo cáo tổng hợp phí công đoàn phải nộp'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, objs):
        year = datetime.strptime(data['start_date'], '%Y-%m-%d').date().year
        day = datetime.strptime(data['today'], '%Y-%m-%d').date()
        month = datetime.strptime(data['start_date'], '%Y-%m-%d').date()

        sheet_Q1 = workbook.add_worksheet(f'{year}.Q{data["template_name"]}')

        cell_format = workbook.add_format({'bold': True})
        cell_format.set_align('center')
        cell_format.set_align('vcenter')
        cell_format.set_text_wrap()
        cell_format.set_font_name('Times New Roman')
        cell_format.set_border(1)

        cell_format_2 = workbook.add_format({'bold': True,'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-'})
        cell_format_2.set_align('center')
        cell_format_2.set_align('vcenter')
        cell_format_2.set_text_wrap()
        cell_format_2.set_font_name('Times New Roman')
        cell_format_2.set_border(1)

        header_fmt_left = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 12, 'bold': True})
        header_fmt = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 12, 'bold': True,'align':'center'})

        sheet_Q1.write(0,0,'CÔNG TY CỔ PHẦN TƯ VẤN DỊCH VỤ ĐÀO TẠO AUM VIỆT NAM',header_fmt_left)
        sheet_Q1.merge_range('A3:H3','BẢNG TỔNG HỢP KINH PHÍ CÔNG ĐOÀN PHẢI NỘP',header_fmt)
        sheet_Q1.merge_range('A4:H4',f"{month.strftime('%m')}/{year} đến tháng {(month + relativedelta(months=2)).strftime('%m')}/{year}",workbook.add_format({'italic':True,'font_name': 'Times New Roman', 'font_size': 12,'align':'center'}))

        sheet_Q1.merge_range('A14:C14','Người lập biểu',header_fmt)
        sheet_Q1.merge_range('F13:H13',f"Hà Nội, ngày {datetime.strptime(data['today'], '%Y-%m-%d').date().day} tháng {datetime.strptime(data['today'], '%Y-%m-%d').date().strftime('%m')} năm {day.year}",workbook.add_format({'italic':True,'font_name': 'Times New Roman', 'font_size': 12,'align':'center'}))
        sheet_Q1.merge_range('F14:H14','Giám đốc',header_fmt)
        sheet_Q1.merge_range('A17:C17','Trần Thị Ngọc Hân',header_fmt)
        sheet_Q1.merge_range('F17:H17','Ngô Thị Minh Hiếu',header_fmt)
        sheet_Q1.merge_range('A11:B11','Tổng',cell_format)

        header = ['TT','Tháng trong năm', 'Số lao động tham gia BHXH/tháng (người/tháng)','Tổng quỹ lương đóng BHXH/tháng (đồng/tháng)',	
        'Trích Kinh phí Công đoàn (2%)','Số KPCĐ được cấp lại theo QĐ 1908','Số KPCĐ phải nộp về LĐLĐ Quận','Ghi chú']

        data_cl = [1,2,3]
        data_cl_date_Q1 = [f"{month.strftime('%m')}/{year}", f"{(month + relativedelta(months=1)).strftime('%m')}/{year}", f"{(month + relativedelta(months=2)).strftime('%m')}/{year}"]

        sheet_Q1.write_row(6,0,header,cell_format)
        sheet_Q1.write_column(7,0,data_cl,cell_format)
        sheet_Q1.write_column(7,1,data_cl_date_Q1,cell_format)

        sheet_Q1.write_formula('D11', '=SUM(D8:D10)',cell_format_2)
        sheet_Q1.write_formula('E8', '=D8*2%',cell_format_2)
        sheet_Q1.write_formula('E9', '=D9*2%',cell_format_2)
        sheet_Q1.write_formula('E10', '=D10*2%',cell_format_2)
        sheet_Q1.write_formula('E11', '=SUM(E8:E10)',cell_format_2)
        sheet_Q1.write_formula('F8', '=E8*75%',cell_format_2)
        sheet_Q1.write_formula('F9', '=E9*75%',cell_format_2)
        sheet_Q1.write_formula('F10', '=E10*75%',cell_format_2)
        sheet_Q1.write_formula('F11', '=SUM(F8:F10)',cell_format_2)
        sheet_Q1.write_formula('G8', '=E8-F8',cell_format_2)
        sheet_Q1.write_formula('G9', '=E9-F9',cell_format_2)
        sheet_Q1.write_formula('G10', '=E10-F10',cell_format_2)
        sheet_Q1.write_formula('G11', '=SUM(G8:G10)',cell_format_2)
        sheet_Q1.write_formula('H8', '',cell_format_2)
        sheet_Q1.write_formula('H9', '',cell_format_2)
        sheet_Q1.write_formula('H10', '',cell_format_2)
        sheet_Q1.write_formula('H11', '',cell_format_2)
        sheet_Q1.write_formula('C11', '=SUM(C8:C10)',cell_format_2)
        sheet_Q1.write_formula('D11', '=SUM(D8:D10)',cell_format_2)


        row = 8
        for i in range(month.month, month.month+3):
            domain = [('date_from', '>', month + relativedelta(month=1) + relativedelta(days=-1,months=i-1)), ('date_to', '<', month + relativedelta(month=1)  + relativedelta(months=i,)),('state','=','paid'),('line_ids.code','=','INS'),('contract_id.th_code','!=', False)]
            sheet_Q1.write(f"C{row}", self.env['hr.payslip'].search_count(domain),cell_format_2)
            sheet_Q1.write(f"D{row}", sum(self.env['hr.payslip'].search(domain).mapped('line_ids').filtered_domain([('code', '=', 'INS')]).mapped('amount')), cell_format_2)
            row += 1

        sheet_Q1.set_column(0,2,20)
        sheet_Q1.set_column(3,7,25)