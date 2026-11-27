from odoo import fields, models, api
from datetime import date, datetime, time
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
import math


class ThLateInAttendence(models.TransientModel):
    _name = "report.th_attendance.th_late_in_attendance"
    _description = "Báo cáo đi muộn nhân viên"
    _inherit = 'report.report_xlsx.abstract'

    th_date_from = fields.Date(string="Từ ngày")
    th_date_to = fields.Date(string="Đến ngày")
    th_report_type = fields.Selection([('staff', 'Nhân viên'),
                                       ('manager', 'Quản lý'),
                                       ('maternity', 'Thai sản')],
                                      string="Loại báo cáo",
                                      default='staff')

    def action_generate_excel_report(self):
        # Đổi tên file excel dựa vào loại báo cáo
        if self.th_report_type == 'staff':
            report_name = "Báo cáo đi muộn nhân viên"
        elif self.th_report_type == 'manager':
            report_name = "Báo cáo đi muộn quản lý"
        elif self.th_report_type == 'maternity':
            report_name = "Báo cáo đi muộn thai sản"

        action = self.env.ref('th_work_leave.th_late_in_attendance_action_report_xlsx').report_action(self)
        action.update({'display_name': report_name})
        return action

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_to and rec.th_date_from and rec.th_date_to < rec.th_date_from:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_from or not rec.th_date_to:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    def generate_xlsx_report(self, workbook, data, partners):
        sheet = workbook.add_worksheet('Báo cáo đi muộn')
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1, 'bg_color': '#C6EFCE'})
        header_format_total = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1, 'bg_color': '#C6EFCE', 'font_color': 'red'})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 13, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True,
             'border': 1})
        dept_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'bold': True, 'align': 'left', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        dept_total_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'bold': True, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1, 'font_color': 'red'})

        # Tiêu đề cột
        report_type = partners.th_report_type
        if report_type == 'staff':
            report_title = "Báo cáo đi muộn nhân viên"
        elif report_type == 'manager':
            report_title = "Báo cáo đi muộn quản lý"
        elif report_type == 'maternity':
            report_title = "Báo cáo đi muộn thai sản"

        sheet.merge_range("A1:H1", report_title, title_format)
        sheet.merge_range("A2:H2", f"{partners.th_date_from.strftime('%d/%m/%Y')} đến {partners.th_date_to.strftime('%d/%m/%Y')}", title_format)
        sheet.write(3, 0, 'Họ tên', header_format)
        sheet.write(3, 1, 'Số lần muộn 1-2 phút', header_format)
        sheet.write(3, 2, 'Số lần muộn 3-5 phút', header_format)
        sheet.write(3, 3, 'Số lần muộn 6-10 phút', header_format)
        sheet.write(3, 4, 'Số lần muộn 11-15 phút', header_format)
        sheet.write(3, 5, 'Số lần muộn 16-20 phút', header_format)
        sheet.write(3, 6, 'Số lần muộn >=21 phút', header_format)
        sheet.write(3, 7, 'Tổng', header_format_total)

        row = 4
        # Chỉ lấy các phòng ban gốc cấp cao nhất (không có phòng ban cha)
        departments = self.env['hr.department'].search([('parent_id', '=', False)])
        grand_total_counters = {
            '1_to_2': 0, '3_to_5': 0, '6_to_10': 0,
            '11_to_15': 0, '16_to_20': 0, '21_and_over': 0
        }
        for department in departments:
            # Bộ đếm tổng cho phòng ban gốc (bao gồm cả các con cháu)
            dept_counters = {
                '1_to_2': 0, '3_to_5': 0, '6_to_10': 0,
                '11_to_15': 0, '16_to_20': 0, '21_and_over': 0
            }
            # Danh sách để lưu dữ liệu của các nhân viên có đi muộn trong phòng ban
            employee_late_data = []

            # Tìm tất cả phòng ban con cháu trực thuộc phòng ban gốc này
            all_sub_depts = self.env['hr.department'].search([('id', 'child_of', department.ids)])
            # Tìm tất cả nhân viên thuộc phòng ban gốc và các phòng ban con cháu đó
            employees = self.env['hr.employee'].search([('department_id', 'in', all_sub_depts.ids)])

            for employee in employees:
                # Lọc nhân viên dựa trên loại báo cáo
                if report_type == 'staff' and employee.th_spec_att_id.th_type != False:
                    continue
                if report_type == 'manager' and employee.th_spec_att_id.th_type != 'manager':
                    continue
                if report_type == 'maternity' and employee.th_spec_att_id.th_type != 'maternity':
                    continue

                # Khởi tạo bộ đếm cho từng nhân viên
                emp_counters = {
                    '1_to_2': 0, '3_to_5': 0, '6_to_10': 0,
                    '11_to_15': 0, '16_to_20': 0, '21_and_over': 0
                }

                # Lấy dữ liệu chấm công muộn
                late_att = self.env['hr.attendance'].search([
                    ('employee_id', '=', employee.id),
                    ('check_in', '>=', partners.th_date_from),
                    ('check_out', '<=', partners.th_date_to),
                    ('state', '=', 'approved'),
                    ('th_is_late_in', '=', True)
                ], order='check_in asc')

                # Nhóm các bản ghi chấm công theo ngày và lấy check_in đầu tiên của mỗi ngày
                daily_first_checkins = {}
                for att in late_att:
                    check_in_date = att.check_in.date()
                    if check_in_date not in daily_first_checkins:
                        daily_first_checkins[check_in_date] = att

                # Xử lý từng ngày với bản ghi check_in đầu tiên
                for check_in_date, first_att in daily_first_checkins.items():
                    check_in_utc = fields.Datetime.context_timestamp(self, first_att.check_in)
                    
                    # Xác định buổi làm việc dựa trên thời gian check_in đầu tiên
                    is_morning_shift = False
                    is_afternoon_shift = False
                    
                    if 8 <= check_in_utc.hour < 12:
                        is_morning_shift = True
                    elif 13 <= check_in_utc.hour < 17:
                        is_afternoon_shift = True
                    else:
                        # Nếu check_in ngoài giờ làm việc, bỏ qua
                        continue
                    
                    # Kiểm tra phiếu đi muộn được duyệt cho buổi tương ứng
                    late_request = self.env['th.late.early.request'].search([
                        ('th_employee_id', '=', employee.id),
                        ('th_request_date', '=', check_in_date),
                        ('th_request_type', '=', 'late'),
                        ('th_status', '=', 'confirm')
                    ], limit=1)
                    
                    # Nếu có phiếu đi muộn được duyệt, kiểm tra xem giờ check_in có nằm trong khoảng thời gian đã duyệt không
                    if late_request:
                        check_in_hour_float = check_in_utc.hour + check_in_utc.minute / 60.0
                        
                        # Kiểm tra xem phiếu đi muộn có phù hợp với buổi làm việc không
                        if is_morning_shift and check_in_hour_float <= late_request.th_time_to and late_request.th_shift == 'morning':
                            continue
                        elif is_afternoon_shift and check_in_hour_float <= late_request.th_time_to and late_request.th_shift == 'afternoon':
                            continue
                    
                    # Tính số phút đi muộn dựa trên buổi làm việc
                    late_minutes = 0
                    
                    if is_morning_shift:
                        # Tính đi muộn buổi sáng (ca bắt đầu 8h)
                        shift_start_local = check_in_utc.replace(hour=8, minute=0, second=0, microsecond=0)
                        time_difference = check_in_utc - shift_start_local
                        late_minutes = math.ceil(time_difference.total_seconds() / 60)
                    elif is_afternoon_shift:
                        # Tính đi muộn buổi chiều (ca bắt đầu 13h)
                        shift_start_local = check_in_utc.replace(hour=13, minute=0, second=0, microsecond=0)
                        time_difference = check_in_utc - shift_start_local
                        late_minutes = math.ceil(time_difference.total_seconds() / 60)
                    
                    # Phân loại mức độ đi muộn
                    if late_minutes > 0:
                        if 1 <= late_minutes <= 2:
                            emp_counters['1_to_2'] += 1
                        elif 3 <= late_minutes <= 5:
                            emp_counters['3_to_5'] += 1
                        elif 6 <= late_minutes <= 10:
                            emp_counters['6_to_10'] += 1
                        elif 11 <= late_minutes <= 15:
                            emp_counters['11_to_15'] += 1
                        elif 16 <= late_minutes <= 20:
                            emp_counters['16_to_20'] += 1
                        elif late_minutes >= 21:
                            emp_counters['21_and_over'] += 1

                emp_total = sum(emp_counters.values())

                if emp_total > 0:
                    employee_late_data.append({
                        'name': employee.name,
                        'counters': emp_counters,
                        'total': emp_total
                    })
                    for key in dept_counters:
                        dept_counters[key] += emp_counters[key]

            dept_total = sum(dept_counters.values())
            if dept_total > 0:
                # Ghi dữ liệu với định dạng đã được cập nhật
                sheet.write(row, 0, department.name, dept_format)
                sheet.write(row, 1, dept_counters['1_to_2'] if dept_counters['1_to_2'] != 0 else '', dept_format)
                sheet.write(row, 2, dept_counters['3_to_5'] if dept_counters['3_to_5'] != 0 else '', dept_format)
                sheet.write(row, 3, dept_counters['6_to_10'] if dept_counters['6_to_10'] != 0 else '', dept_format)
                sheet.write(row, 4, dept_counters['11_to_15'] if dept_counters['11_to_15'] != 0 else '', dept_format)
                sheet.write(row, 5, dept_counters['16_to_20'] if dept_counters['16_to_20'] != 0 else '', dept_format)
                sheet.write(row, 6, dept_counters['21_and_over'] if dept_counters['21_and_over'] != 0 else '', dept_format)
                sheet.write(row, 7, dept_total, dept_total_format)
                row += 1

                for emp_data in employee_late_data:
                    sheet.write(row, 0, emp_data['name'], normal_format)
                    sheet.write(row, 1, emp_data['counters']['1_to_2'] if emp_data['counters']['1_to_2'] != 0 else '', normal_format)
                    sheet.write(row, 2, emp_data['counters']['3_to_5'] if emp_data['counters']['3_to_5'] != 0 else '', normal_format)
                    sheet.write(row, 3, emp_data['counters']['6_to_10'] if emp_data['counters']['6_to_10'] != 0 else '', normal_format)
                    sheet.write(row, 4, emp_data['counters']['11_to_15'] if emp_data['counters']['11_to_15'] != 0 else '', normal_format)
                    sheet.write(row, 5, emp_data['counters']['16_to_20'] if emp_data['counters']['16_to_20'] != 0 else '', normal_format)
                    sheet.write(row, 6, emp_data['counters']['21_and_over'] if emp_data['counters']['21_and_over'] != 0 else '', normal_format)
                    sheet.write(row, 7, emp_data['total'], dept_total_format)
                    row += 1

                for key in grand_total_counters:
                    grand_total_counters[key] += dept_counters[key]
        grand_total = sum(grand_total_counters.values())
        if grand_total > 0:
            sheet.write(row, 0, 'GrandTotal', header_format)
            sheet.write(row, 1, grand_total_counters['1_to_2'] if grand_total_counters['1_to_2'] != 0 else '',
                        header_format)
            sheet.write(row, 2, grand_total_counters['3_to_5'] if grand_total_counters['3_to_5'] != 0 else '',
                        header_format)
            sheet.write(row, 3, grand_total_counters['6_to_10'] if grand_total_counters['6_to_10'] != 0 else '',
                        header_format)
            sheet.write(row, 4, grand_total_counters['11_to_15'] if grand_total_counters['11_to_15'] != 0 else '',
                        header_format)
            sheet.write(row, 5, grand_total_counters['16_to_20'] if grand_total_counters['16_to_20'] != 0 else '',
                        header_format)
            sheet.write(row, 6, grand_total_counters['21_and_over'] if grand_total_counters['21_and_over'] != 0 else '',
                        header_format)
            sheet.write(row, 7, grand_total, header_format_total)
        # Độ rộng cột
        sheet.set_column("A:A", 30)
        for col in range(1, 8):
            sheet.set_column(col, col, 15)
