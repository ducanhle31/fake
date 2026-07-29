from odoo import models, fields, api
from odoo.exceptions import UserError
from io import BytesIO
import base64


class ExportPayrollReportWizard(models.TransientModel):
    _name = 'th.export.payroll.report.wizard'
    _description = 'Wizard xuất báo cáo Payroll'

    # Chọn đợt lương cần xuất
    payslip_run_id = fields.Many2one('hr.payslip.run', string='Đợt lương', required=True)
    # File kết quả
    file_name = fields.Char(string='Tên file', default='bao_cao_payroll.xlsx')
    file_data = fields.Binary(string='Tập tin báo cáo')

    def action_export(self):
        
        self.ensure_one()
        if not self.payslip_run_id:
            raise UserError('Vui lòng chọn đợt lương cần xuất!')

        # Chuẩn bị workbook XLSX
        buffer = BytesIO()
        try:
            import xlsxwriter
        except Exception as e:
            raise UserError('Thiếu thư viện xlsxwriter: %s' % e)

        workbook = xlsxwriter.Workbook(buffer, {'in_memory': True})
        ws = workbook.add_worksheet('Payroll')

        # Định dạng header theo các nhóm màu
        fmt_header_yellow = workbook.add_format({'bold': True, 'bg_color': '#FFFF00', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_yellow_total = workbook.add_format({'bold': True, 'bg_color': '#FFFF00', 'border': 1, 'font_color': 'red', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_blue = workbook.add_format({'bold': True, 'bg_color': '#94DCF8', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_lightblue = workbook.add_format({'bold': True, 'bg_color': '#c0e6f5', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_green = workbook.add_format({'bold': True, 'bg_color': '#ccff33', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_pink = workbook.add_format({'bold': True, 'bg_color': '#FBE2D5', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_white = workbook.add_format({'bold': True, 'bg_color': '#FFFFFF', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_lightgreen = workbook.add_format({'bold': True, 'bg_color': '#b5e6a2', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_red = workbook.add_format({'bold': True, 'bg_color': '#FFFFFF', 'border': 1, 'font_color': '#FF0000', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_lightpink = workbook.add_format({'bold': True, 'bg_color': '#FFEFFF', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_default = workbook.add_format({'bold': True, 'bg_color': '#FFFFFF', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_orange = workbook.add_format({'bold': True, 'bg_color': '#FFC000', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_cyan = workbook.add_format({'bold': True, 'bg_color': '#00B0F0', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_greenlight = workbook.add_format({'bold': True, 'bg_color': '#99ffcc', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_green2 = workbook.add_format({'bold': True, 'bg_color': '#daf2d0', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_green3 = workbook.add_format({'bold': True, 'bg_color': '#ccff33', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_green4 = workbook.add_format({'bold': True, 'bg_color': '#eaffaf', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_blue2 = workbook.add_format({'bold': True, 'bg_color': '#caedfb', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_blue3 = workbook.add_format({'bold': True, 'bg_color': '#e5ffff', 'border': 1, 'font_color': '#2100CC', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_header_blue4 = workbook.add_format({'bg_color': '#83cceb', 'border': 1, 'font_color': '#000000', 'valign': 'vcenter','align': 'center', 'text_wrap': True, 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})
        fmt_money = workbook.add_format({'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-', 'border': 1, 'valign': 'vcenter', 'align': 'right'})
        fmt_text = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        fmt_date = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'align': 'center', 'valign': 'vcenter', 'num_format': 'dd/mm/yyyy'})
        fmt_number = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'num_format': '_-* #,##0.0_-;-* #,##0.0_-;_-* "-"??_-;_-@_-', 'valign': 'vcenter', 'align': 'right'})
        fmt_integer = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-', 'valign': 'vcenter', 'align': 'right'})
        fmt_section_total = workbook.add_format({'bold': True,'font_color': 'red', 'border': 1, 'valign': 'vcenter', 'num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-', 'align': 'right'})
        
        # Format cho phần thông tin bảng lương tháng
        fmt_title = workbook.add_format({'bold': True, 'font_size': 14, 'font_color': 'red', 'bg_color': '#FFFFFF',  'valign': 'vcenter'})
        fmt_info_label = workbook.add_format({'bold': True, 'font_color': 'blue', 'bg_color': '#fbe2d5',  'valign': 'vcenter', 'align': 'right'})
        fmt_info_value = workbook.add_format({'font_color': 'blue', 'bg_color': '#fbe2d5',  'valign': 'vcenter', 'num_format': 'm/d/yyyy'})
        fmt_info_number = workbook.add_format({'font_color': 'blue', 'bg_color': '#fbe2d5',  'valign': 'vcenter', 'num_format': '0.0'})

        # Định dạng cho phần tính tổng
        fmt_total_label = workbook.add_format({'bold': True,'border': 1 ,'font_color': 'red', 'bg_color': '#f0bce5','valign': 'vcenter', 'align': 'right','num_format': '_-* #,##0_-;-* #,##0_-;_-* "-"??_-;_-@_-',})        
        
        # Format cho bảng thuế lũy tiến
        fmt_tax_header = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'bg_color': '#ffffcc', 'align': 'center', 'valign': 'vcenter'})
        fmt_tax_data = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'align': 'right', 'valign': 'vcenter', 'num_format': '#,##0'})
        fmt_tax_percent = workbook.add_format({'border': 1, 'font_color': '#2100CC', 'align': 'center', 'valign': 'vcenter'})
        
        # Thông tin bảng lương tháng (dòng 0-4)
        ws.merge_range(0, 0, 0, 2, 'BẢNG LƯƠNG THÁNG…...', fmt_title)
        
        ws.merge_range(1, 0, 1, 2, 'Lương tháng từ ngày:', fmt_info_label)
        if self.payslip_run_id.date_start:
            ws.write_datetime(1, 3, self.payslip_run_id.date_start, fmt_info_value)
        else:
            ws.write(1, 3, '', fmt_info_value)
        
        ws.merge_range(2, 0, 2, 2, 'đến ngày:', fmt_info_label)
        if self.payslip_run_id.date_end:
            ws.write_datetime(2, 3, self.payslip_run_id.date_end, fmt_info_value)
        else:
            ws.write(2, 3, '', fmt_info_value)
        
        ws.merge_range(3, 0, 3, 2, 'Số ngày trong tháng', fmt_info_label)
        if self.payslip_run_id.date_start and self.payslip_run_id.date_end:
            days_in_month = (self.payslip_run_id.date_end - self.payslip_run_id.date_start).days + 1
            ws.write_number(3, 3, float(days_in_month), fmt_info_number)
        else:
            ws.write(3, 3, '', fmt_info_number)
        ws.merge_range(4, 0, 4, 2, 'Số ngày làm việc:', fmt_info_label)
        if self.payslip_run_id.th_actual_working_days:
            ws.write_number(4, 3, float(self.payslip_run_id.th_actual_working_days), fmt_info_number)
            
            
        #Header tổng hợp bảng lương
        ws.merge_range(5, 0, 5, 2, 'Thông tin member', fmt_total_label)
        ws.write_formula(5, 3, '=MAX(A6:A4743)', fmt_total_label)
        
        ws.merge_range(5, 4, 5, 13, '', fmt_total_label)
        ws.write_formula(5, 14, '=SUM(O10:O4782)', fmt_total_label)
        ws.write_formula(5, 15, '=MAX(P10:P4782)', fmt_total_label)
        
        ws.merge_range(5, 16, 5, 17, 'Bảo hiểm và công đoàn theo luật', fmt_header_green)
        ws.write_formula(5, 18, '=SUM(S10:S4735)', fmt_header_green)
        ws.write_formula(5, 19, '=SUM(T10:T4735)', fmt_header_green)
        ws.write_formula(5, 20, '=SUM(U10:U4735)', fmt_header_green)
        ws.write_formula(5, 21, '=SUM(V10:V4735)', fmt_header_orange)   
        ws.write_formula(5, 22, '=SUM(W10:W4735)', fmt_header_orange)
        
        ws.merge_range(5, 23, 5, 40, '', fmt_header_green2)
        
        ws.write_formula(5, 41, '=SUM(AP10:AP4735)', fmt_header_green3)
        ws.write_formula(5, 42, '=SUM(AQ10:AQ4735)', fmt_header_green3)
        ws.write_formula(5, 43, '=SUM(AR10:AR4735)', fmt_header_green3)
        ws.write_formula(5, 44, '=SUM(AS10:AS4735)', fmt_header_green3)
        ws.write_formula(5, 45, '=SUM(AT10:AT4735)', fmt_header_green3)
        ws.write_formula(5, 46, '=SUM(AU10:AU4735)', fmt_header_green3)
        ws.write_formula(5, 47, '=SUM(AV10:AV4735)', fmt_header_green3)
        
        ws.write_formula(5, 48, '=SUM(AW10:AW4735)', fmt_header_white)
        ws.write_formula(5, 49, '=SUM(AX10:AX4735)', fmt_header_blue)
        ws.write_formula(5, 50, '=SUM(AY10:AY4735)', fmt_header_blue2)
        ws.write_formula(5, 51, '=SUM(AZ10:AZ4735)', fmt_header_blue3)
        ws.write_formula(5, 52, '=SUM(BA10:BA4735)', fmt_header_pink)
        
        ws.write_formula(5, 53, '=SUM(BB10:BB4735)', fmt_header_green4)
        ws.write_formula(5, 54, '=SUM(BC10:BC4735)', fmt_header_green4)
        ws.write_formula(5, 55, '=SUM(BD10:BD4735)', fmt_header_green4)
        ws.write_formula(5, 56, '=SUM(BE10:BE4735)', fmt_header_green4)
        ws.write_formula(5, 57, '=SUM(BF10:BF4735)', fmt_header_green4)
        ws.write_formula(5, 58, '=SUM(BG10:BG4735)', fmt_header_green4)
        ws.write_formula(5, 59, '=SUM(BH10:BH4735)', fmt_header_green4)
        ws.write_formula(5, 60, '=SUM(BI10:BI4735)', fmt_header_green4)
        ws.write_formula(5, 61, '=SUM(BJ10:BJ4735)', fmt_header_green4)
        ws.write_formula(5, 62, '=SUM(BK10:BK4735)', fmt_header_green4)
        ws.write_formula(5, 63, '=SUM(BL10:BL4735)', fmt_header_green4)
        ws.write_formula(5, 64, '=SUM(BM10:BM4735)', fmt_header_green4)
        ws.write_formula(5, 65, '=SUM(BN10:BN4735)', fmt_header_green4)
        ws.write_formula(5, 66, '=SUM(BO10:BO4735)', fmt_header_green4)
        ws.write_formula(5, 67, '=SUM(BP10:BP4735)', fmt_header_green4)
        ws.write_formula(5, 68, '=SUM(BQ10:BQ4735)', fmt_header_green4)
        ws.write_formula(5, 69, '=SUM(BR10:BR4735)', fmt_header_white)
        ws.write_formula(5, 70, '=SUM(BS10:BS4735)', fmt_header_white)
        ws.write_formula(5, 71, '=SUM(BT10:BT4735)', fmt_header_green2)
        ws.write_formula(5, 72, '=SUM(BU10:BU4735)', fmt_header_lightblue)
        ws.write_formula(5, 73, '=SUM(BV10:BV4735)', fmt_header_blue4)
        ws.write_formula(5, 74, '=SUM(BW10:BW4735)', fmt_header_green)
        ws.write_formula(5, 75, '=SUM(BX10:BX4735)', fmt_header_lightpink)
        ws.write_formula(5, 76, '=SUM(BY10:BY4735)', fmt_header_blue3)
        ws.write_formula(5, 77, '=SUM(BZ10:BZ4735)', fmt_header_lightgreen)
        ws.write_formula(5, 78, '=SUM(CA10:CA4735)', fmt_header_lightgreen)
        ws.write_formula(5, 79, '=SUM(CB10:CB4735)', fmt_header_lightgreen)
        ws.write(5, 80, '', fmt_header_yellow)
        ws.write(5, 81, '', fmt_header_white)
        
        
        # Bảng thuế lũy tiến (dòng 0-3, cột 71-74)
        ws.write(0, 71, 'Giảm trừ người lao động:', fmt_tax_data)
        ws.write(0, 72, '15,500,000', fmt_tax_data)
        ws.write(0, 73, '-', fmt_tax_data)
        ws.write(0, 74, '10,000,000', fmt_tax_header)
        ws.write(0, 75, '30,000,000', fmt_tax_data)
        ws.write(0, 76, '60,000,000', fmt_tax_header)
        ws.write(0, 77, '100,000,000', fmt_tax_data)
        ws.write(0, 78, '', fmt_tax_header)
        ws.write(0, 79, '', fmt_tax_data)
        
        ws.write(1, 71, 'Giảm trừ người phụ thuộc:', fmt_tax_data)
        ws.write(1, 72, '6,200,000', fmt_tax_data)
        ws.write(1, 73, '-', fmt_tax_data)
        ws.write(1, 74, '500,000', fmt_tax_header)
        ws.write(1, 75, '2,500,000', fmt_tax_data)
        ws.write(1, 76, '8,500,000', fmt_tax_header)
        ws.write(1, 77, '20,500,000', fmt_tax_data)
        ws.write(1, 78, '', fmt_tax_header)
        ws.write(1, 79, '', fmt_tax_data)
        
        ws.write(2, 71, 'Phụ cấp ăn trưa:', fmt_tax_data)
        ws.write(2, 72, '1,200,000', fmt_tax_data)
        ws.write(2, 73, '5%', fmt_tax_percent)
        ws.write(2, 74, '10%', fmt_tax_header)
        ws.write(2, 75, '20%', fmt_tax_percent)
        ws.write(2, 76, '30%', fmt_tax_header)
        ws.write(2, 77, '35%', fmt_tax_percent)
        ws.write(2, 78, '', fmt_tax_header)
        ws.write(2, 79, '', fmt_tax_percent)
        
        
        #-------------------------------------------------------------------------------#
        # Header bảng lương (dòng 6-7)
        ws.merge_range(6, 0, 7, 0, 'TT', fmt_header_yellow)
        ws.merge_range(6, 1, 7, 1, 'Mã thành viên', fmt_header_yellow)
        ws.merge_range(6, 2, 7, 2, 'Tên thành viên', fmt_header_yellow)
        ws.merge_range(6, 3, 7, 3, 'Tên', fmt_header_yellow)

        # Nhóm Chức danh (2 cột)
        ws.merge_range(6, 4, 6, 5, 'Chức danh', fmt_header_blue)
        ws.write(7, 4, 'Chức danh', fmt_header_blue)
        ws.write(7, 5, 'Mã', fmt_header_blue)

        # Nhóm Đơn vị (2 cột)
        ws.merge_range(6, 6, 6, 7, 'Đơn vị', fmt_header_lightblue)
        ws.write(7, 6, 'Đơn vị', fmt_header_lightblue)
        ws.write(7, 7, 'Mã', fmt_header_lightblue)

        # Nhóm Thuế TN (2 cột)
        ws.merge_range(6, 8, 6, 9, 'Thuế TN', fmt_header_green)
        ws.write(7, 8, 'MST', fmt_header_green)
        ws.write(7, 9, '#Phụ thuộc', fmt_header_green)

        # Nhóm Mốc nhân sự (5 cột)
        ws.merge_range(6, 10, 7, 10, 'Ngày bắt đầu thử việc', fmt_header_blue)
        ws.merge_range(6, 11, 7, 11, 'Ngày kết thúc thử việc', fmt_header_blue)
        ws.merge_range(6, 12, 7, 12, 'Ngày trở thành viên chính thức', fmt_header_blue)
        ws.merge_range(6, 13, 7, 13, 'Ngày làm việc cuối cùng', fmt_header_blue)
        ws.merge_range(6, 14, 7, 14, 'Trạng thái hiện tại', fmt_header_blue)
        
        ws.merge_range(6, 15, 7, 15, 'Số phiếu trả lương', fmt_header_blue)

        # Nhóm Thông tin BH (6 cột)
        ws.merge_range(6, 16, 6, 21, 'Thông tin BH', fmt_header_green)
        ws.write(7, 16, 'Bắt đầu tham gia BH từ', fmt_header_green)
        ws.write(7, 17, 'Mã bậc lương', fmt_header_blue)
        ws.write(7, 18, 'Lương đóng BH', fmt_header_green)
        ws.write(7, 19, 'Member (BH)', fmt_header_pink)
        ws.write(7, 20, 'Member (CĐ)', fmt_header_blue)
        ws.write(7, 21, 'Tổng member phải đóng', fmt_header_lightblue)

        ws.merge_range(6, 22, 7, 22, 'Lương cơ bản (Hưởng theo ngày công)', fmt_header_pink)
        # Nhóm Lương thử việc (9 cột)
        ws.merge_range(6, 23, 6, 30, 'Lương thử việc', fmt_header_lightblue)
        ws.write(7, 23, 'Từ', fmt_header_white)
        ws.write(7, 24, 'Đến', fmt_header_white)
        ws.write(7, 25, '#ngày', fmt_header_white)
        ws.write(7, 26, 'Hệ số thử việc', fmt_header_yellow_total)
        ws.write(7, 27, '#ngày công thực tế', fmt_header_green)
        ws.write(7, 28, '#ngày nghỉ lễ tết có lương', fmt_header_green)
        ws.write(7, 29, '#ngày được trả lương', fmt_header_green)
        ws.write(7, 30, 'I Lương thử việc theo ngày công', fmt_header_yellow_total)

        # Nhóm Lương chính thức (10 cột)
        ws.merge_range(6, 31, 6, 40, 'Lương chính thức', fmt_header_default)
        ws.write(7, 31, 'Từ', fmt_header_default)
        ws.write(7, 32, 'Đến', fmt_header_default)
        ws.write(7, 33, '#ngày', fmt_header_default)
        ws.write(7, 34, '#ngày công thực tế', fmt_header_pink)
        ws.write(7, 35, '#ngày nghỉ phép', fmt_header_pink)
        ws.write(7, 36, '#ngày nghỉ chế độ', fmt_header_pink)
        ws.write(7, 37, '#ngày nghỉ lễ tết có hưởng lương', fmt_header_pink)
        ws.write(7, 38, 'Ra ngoài trong giờ làm việc', fmt_header_pink)
        ws.write(7, 39, '#ngày được trả lương', fmt_header_pink)
        ws.write(7, 40, 'II Lương theo ngày công', fmt_header_yellow_total)

        # Nhóm Phụ cấp ngoài giờ (2 cột: 41-42)
        ws.merge_range(6, 41, 6, 42, 'Phụ cấp ngoài giờ', fmt_header_default)
        ws.write(7, 41, 'Thời gian', fmt_header_lightblue)
        ws.write(7, 42, 'Tiền làm ngoài giờ', fmt_header_lightblue)

        # Nhóm Phụ cấp khác (5 cột: 43-47)
        ws.merge_range(6, 43, 6, 47, 'Phụ cấp khác', fmt_header_lightblue)
        ws.write(7, 43, 'Phụ cấp ăn trưa', fmt_header_lightgreen)
        ws.write(7, 44, 'Phụ cấp xăng xe đi lại', fmt_header_blue)
        ws.write(7, 45, 'Phụ cấp lương trách nhiệm', fmt_header_green)
        ws.write(7, 46, 'Phụ cấp biệt phái', fmt_header_pink)
        ws.write(7, 47, 'Tổng phụ cấp và KPI cơ bản', fmt_header_green)
        
        
        ws.merge_range(6, 48, 7, 48, 'Tổng thu nhập cơ bản', fmt_header_white)
        ws.merge_range(6, 49, 7, 49, 'Tổng lương theo năng suất', fmt_header_white)
        ws.merge_range(6, 50, 7, 50, 'Tổng lương cơ bản, phụ cấp và năng suất III+IV', fmt_header_yellow_total)

        ws.merge_range(6, 51, 7, 51, 'Thưởng tuần', fmt_header_white)

        ws.merge_range(6, 52, 7, 52, 'Tạm ứng/Hoàn trả', fmt_header_orange)
        ws.merge_range(6, 53, 6, 58, 'Tạm ứng/Hoàn trả chi phí tham gia sự kiện AUM', fmt_header_green)
        ws.write(7, 53, 'Y/N', fmt_header_green)
        ws.write(7, 54, 'Hoàn trả tiền du lịch 2024', fmt_header_green)
        ws.write(7, 55, '2025 Y/N', fmt_header_blue)
        ws.write(7, 56, 'Khấu trừ tham gia Sinh nhật AUM 2025', fmt_header_blue)
        ws.write(7, 57, 'Hoàn trả tiền tham gia lễ Tất niên 2025', fmt_header_greenlight)
        ws.write(7, 58, 'Tiền gửi xe', fmt_header_blue)

        # Nhóm Truy thu L8 (3 cột: 59-61)
        ws.merge_range(6, 59, 6, 61, 'Truy thu L8', fmt_header_green2)
        ws.write(7, 59, 'L8 đã tính com', fmt_header_green2)
        ws.write(7, 60, 'L8 truy thu', fmt_header_green2)
        ws.write(7, 61, 'Số tiền truy thu (VII)', fmt_header_green2)

        # Nhóm Thu vượt cước điện thoại (3 cột: 62-64)
        ws.merge_range(6, 62, 6, 64, 'Thu vượt cước điện thoại', fmt_header_blue3)
        ws.write(7, 62, 'Số tiền vượt cước', fmt_header_blue3)
        ws.write(7, 63, 'Số tiền công ty hỗ trợ', fmt_header_blue3)
        ws.write(7, 64, 'Số tiền cần thu', fmt_header_blue3)

        # Nhóm Phạt đi muộn (3 cột: 65-67)
        ws.merge_range(6, 65, 6, 67, 'Phạt đi muộn', fmt_header_yellow)
        ws.write(7, 65, 'Tổng số lần đi muộn', fmt_header_blue)
        ws.write(7, 66, 'Số lần đi muộn vượt quá cho phép', fmt_header_blue)
        ws.write(7, 67, 'Phạt đi muộn', fmt_header_blue)

        # Tổng tiền tạm ứng, truy thu hoặc trả bù (1 cột: 68)
        ws.merge_range(6, 68, 7, 68, 'Tổng tiền tạm ứng, truy thu hoặc trả bù', fmt_header_green3)
        ws.merge_range(6, 69, 7, 69, 'Tổng tiền lương theo ngày công, các khoản', fmt_header_white)
        ws.merge_range(6, 70, 7, 70, 'Tổng thu nhập trong tháng (bao gồm cả Bảo hiểm và công đoàn phí cty đóng)', fmt_header_yellow_total)

        ws.merge_range(6, 71, 7, 71, 'Thu nhập chịu thuế TNCN', fmt_header_default)
        ws.merge_range(6, 72, 7, 72, 'Thuế TNCN', fmt_header_lightblue)
        ws.merge_range(6, 73, 7, 73, 'Thực lĩnh', fmt_header_pink)
        
        ws.merge_range(6, 74, 6, 79, 'Tiền lương chi trả (Đã khấu trừ thuế TNCN)', fmt_header_blue)
        ws.write(7, 74, 'Thu hồi/Hoàn trả các tháng trước mang sang', fmt_header_pink)
        ws.write(7, 75, 'Tạm ứng lương', fmt_header_white)
        ws.write(7, 76, 'Chi trả lương', fmt_header_yellow_total)
        ws.write(7, 77, 'Quyết toán nghỉ việc', fmt_header_white)
        ws.write(7, 78, 'Chi trả bổ sung', fmt_header_white)
        ws.write(7, 79, 'Mang sang tháng sau', fmt_header_white)

        ws.merge_range(6, 80, 7, 80, 'Ghi chú', fmt_header_yellow)
        ws.merge_range(6, 81, 7, 81, 'Địa điểm làm việc', fmt_header_white)

        # Ghi dữ liệu số cột
        for i in range(78):
            if i >= 10:
                ws.write(8, i+4, str(i+1), fmt_header_blue4)
            else:
                ws.write(8, i, str(i+1), fmt_header_blue4)
        
        ws.merge_range(8, 10, 8, 13,'', fmt_header_blue4) 
        
        # Dữ liệu: lấy tất cả payslip thuộc đợt
        slips = self.env['hr.payslip'].search([
            ('payslip_run_id', '=', self.payslip_run_id.id)
        ])

        # Dữ liệu bắt đầu từ hàng thứ 8
        row = 9
        seq = 1
        for slip in slips:
            employee = slip.employee_id
            contract = slip.contract_id
            
            # --- THÔNG TIN NHÂN VIÊN - Lấy từ payslip ---
            # Chức danh và đơn vị từ payslip
            department = slip.th_department_id.name if slip.th_department_id else ''
            department_code = slip.th_department_code or ''
            job_name = slip.th_job_title.name if slip.th_job_title else ''
            job_code = slip.th_job_code or ''
            
            # Thuế và phụ thuộc
            tax_id = slip.th_tax_identification or ''
            dependents = slip.th_dependent_count or 0
            
            # Các mốc ngày nhân sự từ payslip
            probation_start = contract.date_start if contract and contract.trial_date_end else ''
            probation_end = slip.th_probation_end_date or ''
            official_date = slip.th_official_date or ''
            last_working_date = slip.th_last_working_date or ''
            current_status = 1  # Trạng thái hiện tại = 1
            
            # Đếm số phiếu lương của nhân viên
            payslip_count = self.env['hr.payslip'].search_count([
                ('employee_id', '=', employee.id)
            ])
            
            # Thông tin bảo hiểm từ payslip
            insurance_join_date = slip.th_joined_date or ''
            insurance_level_code = slip.th_rank_code_id.name if slip.th_rank_code_id else ''
            insurance_wage = slip.th_social_insurance_salary or 0.0
            
            def get_line_total(code):
                """Lấy tổng amount từ payslip line theo salary rule code"""
                line = slip.line_ids.filtered(lambda l: l.code == code)
                return line.total if line else 0.0
            
            def get_line_quantity(code):
                """Lấy quantity từ payslip line theo salary rule code"""
                line = slip.line_ids.filtered(lambda l: l.code == code)
                return line.quantity if line else 0.0
                
            def get_worked_days(code, field='number_of_days', applicable_employee=None):
                """Lấy dữ liệu từ worked days theo work entry type code và loại nhân viên"""
                wd = slip.worked_days_line_ids.filtered(lambda l: l.work_entry_type_id.code == code)
                if applicable_employee:
                    wd = wd.filtered(lambda l: l.th_applicable_employee == applicable_employee)
                if field == 'number_of_days':
                    return sum(wd.mapped('number_of_days'))
                elif field == 'number_of_hours':
                    return sum(wd.mapped('number_of_hours'))
                elif field == 'amount':
                    return sum(wd.mapped('amount'))
                return 0.0
            
            def get_input_amount(code):
                """Lấy amount từ payslip input theo input type code"""
                inp = slip.input_line_ids.filtered(lambda l: l.input_type_id.code == code)
                return sum(inp.mapped('amount'))
            
            # --- Phân loại worked days theo nhân viên thử việc/chính thức ---
            wd_prob = slip.worked_days_line_ids.filtered(lambda l: l.th_applicable_employee == 'probationary' and l.work_entry_type_id.code != 'OUT')
            wd_offi = slip.worked_days_line_ids.filtered(lambda l: l.th_applicable_employee == 'official' and l.work_entry_type_id.code != 'OUT')
            
            # Ngày công và tiền theo từng nhóm
            prob_days = sum(wd_prob.mapped('number_of_days'))
            prob_paid_days = sum(wd_prob.filtered(lambda l: l.is_paid).mapped('number_of_days'))
            prob_amount = get_line_total('PAYDAY_PROB')  # Lấy từ salary rule thay vì worked days
            
            offi_days = sum(wd_offi.mapped('number_of_days'))
            offi_paid_days = sum(wd_offi.filtered(lambda l: l.is_paid).mapped('number_of_days'))
            offi_amount = get_line_total('SAL_BY_DAY')  # Lấy từ salary rule thay vì worked days
            
            # Số ngày công thực tế trong tháng theo loại nhân viên
            actual_days_prob = get_worked_days('WORK100', applicable_employee='probationary') if wd_prob else 0.0
            actual_days_offi = get_worked_days('WORK100', applicable_employee='official') if wd_offi else 0.0
            
            # Các loại ngày nghỉ cho nhân viên chính thức
            offi_leave_annual = get_worked_days('LEAVE_ANNUAL_P', applicable_employee='official')  # Nghỉ phép
            offi_leave_stat = get_worked_days('LEAVE_STAT_P', applicable_employee='official')  # Nghỉ chế độ
            offi_leave_ph = get_worked_days('LEAVE_PH', applicable_employee='official')  # Nghỉ lễ tết
            
            # Lấy hệ số thử việc từ hợp đồng thử việc (theo logic work_entry)
            probation_contract_type = self.env.ref('th_contract.th_contract_type_probation', raise_if_not_found=False)
            probation_contracts = self.env['hr.contract'].search([
                ('employee_id', '=', employee.id),
                ('contract_type_id', '=', probation_contract_type.id if probation_contract_type else False),
                ('state', 'in', ['open', 'close']),
                '|',
                '&', ('date_start', '<=', slip.date_to),
                     '|', ('date_end', '>=', slip.date_from), ('date_end', '=', False),
                '&', ('date_start', '>=', slip.date_from), ('date_start', '<=', slip.date_to)
            ], order='date_start', limit=1)
            coef_probation = probation_contracts.th_probation_coefficient if probation_contracts else 1.0
            
            # --- Các loại bảo hiểm ---
            insurance_member_si = get_line_total('DED_SI_HI_UI')  # BHXH
            insurance_member_union = get_line_total('DED_UNION')  # Công đoàn
            insurance_member_total = get_line_total('TOTAL_SI_UI')  # Tổng

            # ---------------------------------------------------------
            # Cột 1-4: Thông tin cơ bản
            ws.write(row, 0, seq, fmt_integer)
            ws.write(row, 1, slip.th_employee_code or '', fmt_text)
            ws.write(row, 2, employee.name or '', fmt_text)
            cell_ref = f'C{row + 1}'
            formula = f'=IF({cell_ref}="","",RIGHT({cell_ref},LEN({cell_ref})-FIND("|",SUBSTITUTE({cell_ref}," ","|",LEN({cell_ref})-LEN(SUBSTITUTE({cell_ref}," ",""))))))'
            ws.write_formula(row, 3, formula, fmt_text)
            
            # Cột 5-10: Chức danh, đơn vị, thuế
            ws.write(row, 4, job_name, fmt_text)
            ws.write(row, 5, job_code, fmt_text)
            ws.write(row, 6, department, fmt_text)
            ws.write(row, 7, department_code, fmt_text)
            ws.write(row, 8, tax_id or '', fmt_text)
            ws.write_number(row, 9, dependents, fmt_integer)
            
            # Cột 11-16: Mốc nhân sự
            if probation_start:
                ws.write_datetime(row, 10, probation_start, fmt_date)
            else:
                ws.write(row, 10, '', fmt_date)
            if probation_end:
                ws.write_datetime(row, 11, probation_end, fmt_date)
            else:
                ws.write(row, 11, '', fmt_date)
            if official_date:
                ws.write_datetime(row, 12, official_date, fmt_date)
            else:
                ws.write(row, 12, '', fmt_date)
            if last_working_date:
                ws.write_datetime(row, 13, last_working_date, fmt_date)
            else:
                ws.write(row, 13, '', fmt_date)
            ws.write_number(row, 14, current_status, fmt_integer)
            ws.write_number(row, 15, payslip_count, fmt_integer)
            
            # Cột 17-22: Thông tin bảo hiểm
            if insurance_join_date:
                ws.write_datetime(row, 16, insurance_join_date, fmt_date)
            else:
                ws.write(row, 16, '', fmt_date)
            ws.write(row, 17, insurance_level_code or '', fmt_text)
            ws.write_number(row, 18, float(insurance_wage), fmt_money)
            ws.write_number(row, 19, float(insurance_member_si), fmt_money)
            ws.write_number(row, 20, float(insurance_member_union), fmt_money)
            ws.write_number(row, 21, float(insurance_member_total), fmt_money)
            
            # Cột 23: Lương cơ bản (hưởng theo ngày công)
            basic_wage = contract.wage if contract else 0.0
            ws.write_number(row, 22, float(basic_wage), fmt_money)
            
            # Cột 24-31: Nhóm thử việc - Lấy thời gian từ-đến theo phạm vi đợt lương
            probation_wage = contract.trial_wage if contract and hasattr(contract, 'trial_wage') else (basic_wage * coef_probation)
            # Tính thời gian từ-đến cho phần thử việc
            if wd_prob:
                # Nếu có worked_days thử việc
                prob_from = max(slip.date_from, wd_prob[0].contract_id.date_start) if wd_prob[0].contract_id else slip.date_from
                if wd_prob[0].contract_id and wd_prob[0].contract_id.date_end:
                    prob_to = min(slip.date_to, wd_prob[0].contract_id.date_end)
                else:
                    prob_to = slip.date_to
            else:
                # Nếu không có worked_days thử việc, để trống
                prob_from = None
                prob_to = None
            if prob_from:
                ws.write_datetime(row, 23, prob_from, fmt_date)
            else:
                ws.write(row, 23, '', fmt_text)
            if prob_to:
                ws.write_datetime(row, 24, prob_to, fmt_date)
            else:
                ws.write(row, 24, '', fmt_text)
            ws.write_formula(row, 25, '=IF(OR(X10="",Y10=""),0,(NETWORKDAYS(X10,Y10))+(INT(((Y10-((WEEKDAY(Y10)<>7)*WEEKDAY(Y10)))-X10)/7)+1)/2)', fmt_number)
            ws.write_number(row, 26, float(coef_probation), fmt_number)
            ws.write_number(row, 27, float(actual_days_prob), fmt_number)
            prob_leave_ph = get_worked_days('LEAVE_PH', applicable_employee='probationary') if wd_prob else 0.0
            ws.write_number(row, 28, float(prob_leave_ph), fmt_number)
            ws.write_number(row, 29, float(prob_paid_days), fmt_number)
            ws.write_number(row, 30, float(prob_amount), fmt_money)
            
            # Cột 32-41: Nhóm chính thức - Lấy thời gian từ-đến theo phạm vi đợt lương
            # Tính thời gian từ-đến cho phần chính thức
            if wd_offi:
                # Nếu có worked_days chính thức
                offi_from = max(slip.date_from, wd_offi[0].contract_id.date_start) if wd_offi[0].contract_id else slip.date_from
                if wd_offi[0].contract_id and wd_offi[0].contract_id.date_end:
                    offi_to = min(slip.date_to, wd_offi[0].contract_id.date_end)
                else:
                    offi_to = slip.date_to
            else:
                # Nếu không có worked_days chính thức, để trống
                offi_from = None
                offi_to = None
            if offi_from:
                ws.write_datetime(row, 31, offi_from, fmt_date)
            else:
                ws.write(row, 31, '', fmt_text)
            if offi_to:
                ws.write_datetime(row, 32, offi_to, fmt_date)
            else:
                ws.write(row, 32, '', fmt_text)
            ws.write_formula(row, 33, '=IF(OR(AF10="",AG10=""),0,(NETWORKDAYS(AF10,AG10))+(INT(((AG10-((WEEKDAY(AG10)<>7)*WEEKDAY(AG10)))-AF10)/7)+1)/2)', fmt_number)
            ws.write_number(row, 34, float(actual_days_offi), fmt_number)
            ws.write_number(row, 35, float(offi_leave_annual), fmt_number)
            ws.write_number(row, 36, float(offi_leave_stat), fmt_number)
            ws.write_number(row, 37, float(offi_leave_ph), fmt_number)
            ws.write_number(row, 38, 0.0, fmt_number) 
            ws.write_number(row, 39, float(offi_paid_days), fmt_number)
            ws.write_number(row, 40, float(offi_amount), fmt_money)
            
            # Cột 42-43: Phụ cấp ngoài giờ (OT)
            ot_hours = get_line_quantity('OT')
            ot_amount = get_line_total('OT')
            ws.write_number(row, 41, 0.0, fmt_number)
            ws.write_number(row, 42, float(ot_amount), fmt_money)
            
            # Cột 44-48: Phụ cấp khác
            alw_meal = get_line_total('ALW_MEAL')
            alw_fuel = get_line_total('ALW_FUEL')
            alw_resp = get_line_total('ALW_RESP')
            alw_assign = get_line_total('ALW_ASSIGN')
            total_alw = get_line_total('TOTAL_ALW')
            ws.write_number(row, 43, float(alw_meal), fmt_money)
            ws.write_number(row, 44, float(alw_fuel), fmt_money)
            ws.write_number(row, 45, float(alw_resp), fmt_money)
            ws.write_number(row, 46, float(alw_assign), fmt_money)
            ws.write_number(row, 47, float(total_alw), fmt_money)
            
            # Cột 49-51: Tổng thu nhập cơ bản, KPI
            gross_basic = get_line_total('GROSS_BASIC')
            kpi_total = get_line_total('KPI')
            sal_gbcp = get_line_total('SAL_GBCP')
            ws.write_number(row, 48, float(gross_basic), fmt_money)
            ws.write_number(row, 49, float(kpi_total), fmt_money)
            ws.write_number(row, 50, float(sal_gbcp), fmt_money)
            
            # Cột 52: Thưởng tuần
            bonus_wk = get_input_amount('BONUS_WK')
            ws.write_number(row, 51, float(bonus_wk), fmt_money)
            
            # Cột 53: Tạm ứng/Hoàn trả
            adv_rvrsl_kpi = get_input_amount('ADV_RVRSL_KPI')
            ws.write_number(row, 52, float(adv_rvrsl_kpi), fmt_money)
            
            # Cột 54-59: Tạm ứng/Hoàn trả chi phí sự kiện
            travel_refund = get_line_total('ALW_REFUND_TRAVEL')
            event_fee = get_line_total('DED_EVENT_FEE')
            yep_refund = get_line_total('ALW_REFUND_YEP')
            parking = get_line_total('ALW_PARKING')
            ws.write(row, 53, 'Y' if travel_refund > 0 else '', fmt_text)
            ws.write_number(row, 54, float(travel_refund), fmt_money)
            ws.write(row, 55, 'Y' if event_fee > 0 else '', fmt_text)
            ws.write_number(row, 56, float(event_fee), fmt_money)
            ws.write_number(row, 57, float(yep_refund), fmt_money)
            ws.write_number(row, 58, float(parking), fmt_money)
            
            # Cột 60-62: Truy thu L8
            l8_arrear = get_input_amount('DED_L8_AR')
            l8_deduct = get_line_total('DED_L8')
            ws.write_number(row, 59, 0.0, fmt_money)  # L8 đã tính com (không có data)
            ws.write_number(row, 60, float(l8_arrear), fmt_money)
            ws.write_number(row, 61, float(l8_deduct), fmt_money)
            
            # Cột 63-65: Vượt cước điện thoại
            phone_over = get_input_amount('DED_EXCESS')
            phone_deduct = get_line_total('DED_PHONE_OVER')
            phone_support = phone_over - phone_deduct if phone_over > phone_deduct else 0.0
            ws.write_number(row, 62, float(phone_over), fmt_money)
            ws.write_number(row, 63, float(phone_support), fmt_money)
            ws.write_number(row, 64, float(phone_deduct), fmt_money)
            
            # Cột 66-68: Phạt đi muộn
            late_input = get_input_amount('DED_LATE')
            late_penalty = get_line_total('DED_LATE_PENALTY')
            ws.write_number(row, 65, 0.0, fmt_integer)  # Số lần (chưa có data)
            ws.write_number(row, 66, 0.0, fmt_integer)  # Số lần vượt quá (chưa có data)
            ws.write_number(row, 67, float(late_penalty), fmt_money)
            
            # Cột 69-71: Tổng các khoản
            total_adv_arrear = get_line_total('TOTAL_ADV_ARREAR')
            total_inc_g = get_line_total('TOTAL_INC_G')
            gross_total = get_line_total('GROSS')
            ws.write_number(row, 68, float(total_adv_arrear), fmt_money)
            ws.write_number(row, 69, float(total_inc_g), fmt_money)
            ws.write_number(row, 70, float(gross_total), fmt_money)
            
            # Cột 72-74: Thuế và thực lĩnh
            taxable_inc = get_line_total('TAXABLE_INC')
            tax = get_line_total('TAX')
            net = get_line_total('NET')
            ws.write_number(row, 71, float(taxable_inc), fmt_money)
            ws.write_number(row, 72, float(tax), fmt_money)
            ws.write_number(row, 73, float(net), fmt_money)
            
            # Cột 75-80: Tiền lương chi trả
            adv_arrear_cf = get_line_total('ADV_ARREAR_CF')
            advance = get_input_amount('ADVANCE_SALARY')
            total_payment = get_line_total('TOTAL')
            ws.write_number(row, 74, float(adv_arrear_cf), fmt_money)
            ws.write_number(row, 75, float(advance), fmt_money)
            
            # Kiểm tra nếu là phiếu lương quyết toán thôi việc
            if slip.th_is_severance_payslip:
                ws.write_number(row, 76, 0.0, fmt_money)  # Chi trả lương = 0
                ws.write_number(row, 77, float(total_payment), fmt_money)  # Quyết toán nghỉ việc
            else:
                ws.write_number(row, 76, float(total_payment), fmt_money)  # Chi trả lương
                ws.write_number(row, 77, 0.0, fmt_money)  # Quyết toán nghỉ việc = 0
            
            ws.write_number(row, 78, 0.0, fmt_money)  # Chi trả bổ sung 
            ws.write_number(row, 79, 0.0, fmt_money)  # Mang sang tháng sau 
            
            # Cột 81-82: Ghi chú và địa điểm
            ws.write(row, 80, slip.note or '', fmt_text)
            workplace = employee.work_location_id.name if employee.work_location_id else ''
            ws.write(row, 81, workplace, fmt_text)

            row += 1
            seq += 1

        ws.set_row(7, 70.5)
        ws.set_column(0, 81, 10)
        
        ws.set_column(2, 2, 25)  # Tên thành viên
        ws.set_column(3, 3, 12)  # Tên thành viên
        ws.set_column(4, 4, 25)  # chức danh
        ws.set_column(6, 6, 12)  
        ws.set_column(8, 8, 15)  
        ws.set_column(22, 22, 15)  # Lương cơ bản (Hưởng theo ngày công)
        ws.set_column(48, 48, 15)  
        ws.set_column(50, 50, 15)  
        ws.set_column(69, 69, 12)  
        ws.set_column(70, 70, 18)  # Tổng thu nhập trong tháng
        ws.set_column(71, 79, 12)  
        

        workbook.close()
        buffer.seek(0)

        data = buffer.read()
        self.file_data = base64.b64encode(data)

        # Đặt tên file có kèm mã đợt
        name = 'bao_cao_payroll_%s.xlsx' % (self.payslip_run_id.name or self.payslip_run_id.id)
        self.file_name = name

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new'
        }
