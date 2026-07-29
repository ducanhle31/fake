# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta, datetime, date
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError
from odoo.addons.resource.models.resource import float_to_time
import calendar
from dateutil.rrule import rrule, WEEKLY, SA, SU

class AttendancePeriodWizardAll(models.TransientModel):
    _name = 'report.th_attendance.attendance_period_report_all'
    _description = "Attendance Period Report All Xlsx"
    _inherit = 'report.report_xlsx.abstract'

    th_month = fields.Selection([('1', 'January'), ('2', 'February'),
                                 ('3', 'March'), ('4', 'April'),
                                 ('5', 'May'), ('6', 'June'),
                                 ('7', 'July'), ('8', 'August'),
                                 ('9', 'September'), ('10', 'October'),
                                 ('11', 'November'), ('12', 'December')], string='Month')
    th_year = fields.Integer('Year', required=True)

    def name_get(self):
        res = []
        for rec in self:
            res.append((rec.id, f"Attendance in {rec.th_month}/{rec.th_year}"))
        return res

    def generate_xlsx_report(self, workbook, data, partners):
        summary_sheet = workbook.add_worksheet('Bảng tính công')
        attendance_sheet = workbook.add_worksheet('Dữ liệu công')
        time_off_sheet = workbook.add_worksheet('Dữ liệu nghỉ phép')
        attendance_request_sheet = workbook.add_worksheet('Dữ liệu bù công')
        attendance_work_online = workbook.add_worksheet('Dữ liệu công online')

        self.generate_attendance_request_sheet(workbook, data, partners, attendance_request_sheet)
        number_of_att_row = self.generate_attendance_sheet(workbook, data, partners, attendance_sheet)
        number_of_leave_row = self.generate_time_off_sheet(workbook, data, partners, time_off_sheet)
        self.with_context({'number_of_att_row': number_of_att_row, 'number_of_leave_row': number_of_leave_row}).generate_summary_sheet(workbook, data, partners, summary_sheet)
        self.action_attendance_online(workbook, data, partners, attendance_work_online)


    def generate_attendance_sheet(self, workbook, data, partners, worksheet):
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy', 'right': 1, 'bottom': 3})
        time_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'hh:mm', 'right': 1, 'bottom': 3})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3})
        number_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '#,##0.00', 'right': 1, 'bottom': 3})
        start_date = date(int(partners.th_year), int(partners.th_month), 1)
        end_date = start_date + relativedelta(months=1)
        attendance_ids = self.sudo().env['hr.attendance'].search([('state', '=', 'approved'), ('th_attendance_date', '>=', start_date), ('th_attendance_date', '<', end_date)])

        # Generate Header
        worksheet.merge_range("A1:H1", "Chi tiết chấm công", title_format)
        worksheet.merge_range("A2:H2", f"Tháng {partners.th_month} năm {partners.th_year}", title_format)
        worksheet.write(3, 0, 'Mã chấm công:', header_format)
        worksheet.write(3, 1, 'Tên N.Viên', header_format)
        worksheet.write(3, 2, 'Phòng ban', header_format)
        worksheet.write(3, 3, 'Ngày', header_format)
        worksheet.write(3, 4, 'Vào', header_format)
        worksheet.write(3, 5, 'Ra', header_format)
        worksheet.write(3, 6, 'Công', header_format)
        worksheet.write(3, 7, 'Công máy', header_format)
        worksheet.write(3, 8, 'Mã chấm công', header_format)
        worksheet.write(3, 9, 'Đã sửa đổi (Chấm công bù)', header_format)

        # Generate Data
        start_row_index = 4
        for attendance in attendance_ids:
            employee = attendance.sudo().employee_id
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, attendance.th_attendance_date, date_format)
            worksheet.write(start_row_index, 4, attendance.check_in + relativedelta(hours=7) if attendance.check_in else "", time_format)
            worksheet.write(start_row_index, 5, attendance.check_out + relativedelta(hours=7) if attendance.check_out else "", time_format)
            worksheet.write(start_row_index, 6, round(attendance.th_work_numbers if attendance.th_work_numbers else 0, 2), number_format)
            worksheet.write(start_row_index, 7, round(attendance.th_real_work_numbers, 2), number_format)
            worksheet.write(start_row_index, 8, attendance.th_att_code, number_format)
            worksheet.write(start_row_index, 9, "x" if attendance.th_is_changed else "", normal_format)
            start_row_index += 1
        # Format Excel
        worksheet.set_column("A:A", 15)
        worksheet.set_column("B:B", 25)
        worksheet.set_column("C:C", 41)
        worksheet.set_column("D:D", 16)
        worksheet.set_column("E:G", 8)
        worksheet.set_column('I:I', None, None, {'hidden': True})
        worksheet.set_column('J:J', None, None, {'hidden': True})
        worksheet.freeze_panes("A5")

        return start_row_index

    def generate_time_off_sheet(self, workbook, data, partners, worksheet):
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy hh:mm', 'right': 1, 'bottom': 3})
        number_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '#,##0.00', 'right': 1, 'bottom': 3})

        # Generate header
        worksheet.merge_range("A1:H1", "Chi tiết nghỉ phép", title_format)
        worksheet.merge_range("A2:H2", f"Tháng {partners.th_month} năm {partners.th_year}", title_format)
        worksheet.write(3, 0, 'Mã chấm công:', header_format)
        worksheet.write(3, 1, 'Tên N.Viên', header_format)
        worksheet.write(3, 2, 'Phòng ban', header_format)
        worksheet.write(3, 3, 'Từ ngày', header_format)
        worksheet.write(3, 4, 'Đến ngày', header_format)
        worksheet.write(3, 5, 'Công', header_format)
        worksheet.write(3, 6, 'Ghi chú', header_format)
        worksheet.write(3, 7, 'Duyệt', header_format)
        # Generate time-off data
        start_datetime = datetime(partners.th_year, int(partners.th_month), 1)
        end_datetime = start_datetime + relativedelta(months=1)
        start_date = start_datetime.date()
        end_date = end_datetime.date()
        paid_leave_type_ids = set(self.sudo().env['hr.leave.type'].search([('th_pay_wage', '=', True), ('requires_allocation', '=', 'yes')]).ids)
        law_leave_type_ids = set(self.sudo().env['hr.leave.type'].search([('th_pay_wage', '=', True), ('th_law_leave', '=', True), ('requires_allocation', '=', 'no')]).ids)
        unpaid_leave_type_ids = set(self.sudo().env['hr.leave.type'].search([('th_pay_wage', '=', False), ('th_law_leave', '=', False)]).ids)
        all_leave_ids = self.sudo().env['hr.leave'].search([('date_from', '>=', start_datetime), ('date_from', '<=', end_datetime)])
        paid_leave_ids = all_leave_ids.filtered(lambda l: l.holiday_status_id.id in paid_leave_type_ids)
        law_leave_ids = all_leave_ids.filtered(lambda l: l.holiday_status_id.id in law_leave_type_ids)
        unpaid_leave_ids = all_leave_ids.filtered(lambda l: l.holiday_status_id.id in unpaid_leave_type_ids)

        start_row_index = 4
        for leave in paid_leave_ids:
            employee = leave.sudo().employee_id
            leave_status = "Duyệt" if leave.state == "validate" else ""
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, leave.date_from + relativedelta(hours=7) if leave.date_from else "", date_format)
            worksheet.write(start_row_index, 4, leave.date_to + relativedelta(hours=7) if leave.date_to else "", date_format)
            worksheet.write(start_row_index, 5, leave.number_of_days if leave.number_of_days else "", number_format)
            worksheet.write(start_row_index, 6, "Phép", normal_format)
            worksheet.write(start_row_index, 7, leave_status, normal_format)
            start_row_index += 1

        for leave in law_leave_ids:
            employee = leave.sudo().employee_id
            leave_status = "Duyệt" if leave.state == "validate" else ""
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, leave.date_from + relativedelta(hours=7) if leave.date_from else "", date_format)
            worksheet.write(start_row_index, 4, leave.date_to + relativedelta(hours=7) if leave.date_to else "", date_format)
            worksheet.write(start_row_index, 5, leave.number_of_days if leave.number_of_days else "", number_format)
            worksheet.write(start_row_index, 6, "Chế độ", normal_format)
            worksheet.write(start_row_index, 7, leave_status, normal_format)
            start_row_index += 1

        for leave in unpaid_leave_ids:
            employee = leave.sudo().employee_id
            leave_status = "Duyệt" if leave.state == "validate" else ""
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, leave.date_from + relativedelta(hours=7) if leave.date_from else "", date_format)
            worksheet.write(start_row_index, 4, leave.date_to + relativedelta(hours=7) if leave.date_to else "", date_format)
            worksheet.write(start_row_index, 5, leave.number_of_days, number_format)
            worksheet.write(start_row_index, 6, "KL", normal_format)
            worksheet.write(start_row_index, 7, leave_status, normal_format)
            start_row_index += 1

        # Format Excel
        worksheet.set_column("A:A", 15)
        worksheet.set_column("B:B", 25)
        worksheet.set_column("C:C", 41)
        worksheet.set_column("D:E", 16)
        worksheet.set_column("F:G", 8)
        worksheet.freeze_panes("A5")

        return start_row_index

    def generate_summary_sheet(self, workbook, data, partners, worksheet):
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'num_format': 'dd', 'right': 1, 'bottom': 1, 'top': 1})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 1})
        index_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'num_format': '@', 'right': 1, 'bottom': 1})
        number_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '_(* #,##0.00_);_(* (#,##0.00);_(* "-"??_);_(@_)', 'right': 1, 'bottom': 1})
        work_day_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11,
             'num_format': '_(* #,##0.00_);_(* (#,##0.00);_(* "-"??_);_(@_)', 'right': 1, 'bottom': 1})
        # Generate header
        worksheet.merge_range("A1:AP1", f"Bảng chấm công", title_format)
        worksheet.write("K2", "Tháng", title_format)
        worksheet.write("L2", partners.th_month, title_format)
        worksheet.write("M2", "năm", title_format)
        worksheet.write("N2", partners.th_year, title_format)
        worksheet.merge_range("A4:A5", f"TT", header_format)
        worksheet.merge_range("B4:B5", f"Mã số nhân viên", header_format)
        worksheet.merge_range("C4:C5", f"Mã chấm công", header_format)
        worksheet.merge_range("D4:D5", f"Họ và tên", header_format)
        worksheet.merge_range("E4:E5", f"Email", header_format)
        worksheet.merge_range("F4:F5", f"Phòng ban", header_format)
        worksheet.merge_range("G4:G5", f"Chức vụ", header_format)
        worksheet.merge_range("H4:H5", f"Khu vực", header_format)
        worksheet.merge_range("I4:I5", f"Số lần chấm công", header_format)
        worksheet.merge_range("J4:J5", f"Loại làm tròn", header_format)
        worksheet.merge_range("K4:K5", f"Tổng cộng ngày công hưởng lương", header_format)
        worksheet.merge_range("L4:L5", f"Số ngày trực chat/ trực cuối", header_format)
        worksheet.merge_range("M4:M5", f"Số ngày nghỉ chế độ", header_format)
        worksheet.merge_range("N4:N5", f"Ngày công thực tập sinh", header_format)
        worksheet.merge_range("O4:O5", f"Ngày công hưởng thử việc", header_format)
        worksheet.merge_range("P4:P5", f"Ngày công hưởng chính thức", header_format)
        worksheet.merge_range("Q4:Q5", f"Số ngày nghỉ lễ", header_format)
        worksheet.merge_range("R4:R5", f"Số ngày nghỉ phép", header_format)
        worksheet.merge_range("S4:S5", f"Tổng cộng ngày làm việc", header_format)
        map_week_day = {0: "T2", 1: "T3", 2: "T4", 3: "T5", 4: "T6", 5: "T7", 6: "CN"}
        my_calendar = {}
        att_column_name_lst = ["T", "U", "V", "W", "X",
                               "Y", "Z", "AA", "AB", "AC", "AD", "AE", "AF", "AG",
                               "AH", "AI", "AJ", "AK", "AL", "AM", "AN", "AO",
                               "AP", "AQ", "AR", "AS", "AT", "AU", "AV", "AW", "AX"]
        leave_len, from_date, wfl_day_sat_mor, wfl_day_sat_all, wfl_day_san, wfl_day_san_all = self._get_public_holiday(partners)
        col_wfl_day_sat_mor, col_wfl_day_sat_all, col_wfl_day_san, col_wfl_day_san_all = [], [], [], []
        for item in calendar.Calendar().itermonthdays2(int(partners.th_year), int(partners.th_month)):
            if not item[0]:
                continue
            my_calendar[item[0]] = map_week_day[item[1]]
        start_col_index = col_index = 19
        for day, name in my_calendar.items():
            if day in wfl_day_sat_mor and name == 'T7':
                col_wfl_day_sat_mor.append(att_column_name_lst[start_col_index - col_index])
            if day in wfl_day_sat_all and name == 'T7':
                col_wfl_day_sat_all.append(att_column_name_lst[start_col_index - col_index])
            if day in wfl_day_san and name == 'CN':
                col_wfl_day_san.append(att_column_name_lst[start_col_index - col_index])
            if day in wfl_day_san_all and name == 'T7':
                col_wfl_day_san_all.append(att_column_name_lst[start_col_index - col_index])
            worksheet.write_formula(3, start_col_index, f"""=DATE(N2,L2,{day})""", date_format)
            worksheet.write(4, start_col_index, name, normal_format)
            start_col_index += 1

        for index in range(0, 63):
            worksheet.write(5, index, index+1, index_format)
            worksheet.write(6, index, "", index_format)
        # worksheet.merge_range("AW4:AW5", "", header_format)
        worksheet.merge_range("AY4:AY5", "Ký nhận", header_format)
        worksheet.merge_range("AZ4:AZ5", "Ngày nghỉ phép", header_format)
        worksheet.merge_range("BA4:BA5", "Số ngày nghỉ phép", header_format)
        worksheet.merge_range("BB4:BB5", "Công BHXH", header_format)
        worksheet.merge_range("BC4:BC5", "Công thực tế", header_format)
        worksheet.merge_range("BD4:BD5", "Tổng số ngày nghỉ", header_format)
        worksheet.merge_range("BE4:BG4", "Nghỉ phép", header_format)
        worksheet.write("BE5", "Ngày lễ", header_format)
        worksheet.write("BF5", "Số ngày nghỉ chế độ", header_format)
        worksheet.write("BG5", "Số ngày nghỉ phép", header_format)

        # worksheet.merge_range("BF4:BF5", "", header_format)
        worksheet.merge_range("BH4:BH5", "Phạm luật", header_format)
        worksheet.merge_range("BI4:BI5", "Xử lý", header_format)
        worksheet.merge_range("BJ4:BJ5", "Ghi chú", header_format)
        worksheet.merge_range("BK4:BK5", "Công online", header_format)
        worksheet.merge_range("BL4:BL5", "Số công bù", header_format)
        worksheet.merge_range("BM4:BM5", "Ngày bắt đầu làm tròn", header_format)
        worksheet.merge_range("BN4:BN5", "Ngày Kết thúc làm tròn", header_format)

        # Generate data
        start_row_index = 7
        index = 1
        number_of_att_row = self.env.context.get('number_of_att_row')
        number_of_leave_row = self.env.context.get('number_of_leave_row')
        work_days_fomula = F"""=SUMIFS('Dữ liệu công'!$G$5:$G${number_of_att_row},'Dữ liệu công'!$A$5:$A${number_of_att_row},'Bảng tính công'!$C%s,'Dữ liệu công'!$D$5:$D${number_of_att_row},'Bảng tính công'!%s$4)"""
        wfh_fomula = F"""=SUMIFS('Dữ liệu công'!G5:G{number_of_att_row},'Dữ liệu công'!I5:I{number_of_att_row},"WFH",'Dữ liệu công'!A5:A{number_of_att_row},'Bảng tính công'!C%s)"""
        paid_leave_fomula = F"""=SUMIFS('Dữ liệu nghỉ phép'!F5:F{number_of_leave_row},'Dữ liệu nghỉ phép'!G5:G{number_of_leave_row},"Phép",'Dữ liệu nghỉ phép'!H5:H{number_of_leave_row},"Duyệt",'Dữ liệu nghỉ phép'!A5:A{number_of_leave_row},'Bảng tính công'!C%s)"""
        law_leave_fomula = F"""=SUMIFS('Dữ liệu nghỉ phép'!F5:F{number_of_leave_row},'Dữ liệu nghỉ phép'!G5:G{number_of_leave_row},"Chế độ",'Dữ liệu nghỉ phép'!H5:H{number_of_leave_row},"Duyệt",'Dữ liệu nghỉ phép'!A5:A{number_of_leave_row},'Bảng tính công'!C%s)"""
        changed_work_number_fomula = F"""=SUMIFS('Dữ liệu công'!G5: G{number_of_att_row}, 'Dữ liệu công'!J5: J{number_of_att_row}, "x", 'Dữ liệu công'!A5: A{number_of_att_row}, 'Bảng tính công'!C%s)"""

        for employee in self.sudo().env['hr.employee'].search([], order='pin asc'):
            real_row_index = start_row_index + 1

            actual_state = employee.th_state
            if employee.th_state in ['employee_quit', 'on_maternity']:
                if employee.th_employee_official_promotion_date:
                    actual_state = 'official_staff'
                elif employee.th_employee_official_probationary_date:
                    actual_state = 'probationary'
                else:
                    actual_state = 'intern'

            if employee.th_attendance_type == 'two_times':
                th_attendance_type = "2 lần"
            elif employee.th_attendance_type == 'four_times':
                th_attendance_type = "4 lần"
            else:
                th_attendance_type = ""

            paid_leave_ids = self.sudo().env['hr.leave'].search([('state', '=', 'validate'), ('date_from', '>=', datetime(partners.th_year, int(partners.th_month), 1)),
                                                                 ('date_from', '<=', datetime(partners.th_year, int(partners.th_month), 1) + relativedelta(months=1))])\
                .filtered(lambda l: l.holiday_status_id.id in self.sudo().env['hr.leave.type'].search(
                    [('th_pay_wage', '=', True), ('requires_allocation', '=', 'yes')]).ids and l.employee_id.id == employee.id)
            str_day = []

            for day in [[(leave.request_date_from + relativedelta(days=i)).day for i in
              range((leave.request_date_to - leave.request_date_from).days + 1)] if (
                        leave.request_date_to - leave.request_date_from).days else [leave.request_date_from.day] for
             leave in paid_leave_ids]:
                str_day += day
            str_day.sort()

            th_holiday_accept = False
            if actual_state in ['probationary', 'official_staff', 'on_maternity'] and employee.th_state != 'on_maternity':
                # Kiểm tra ngày bắt đầu làm việc hoặc lên thử việc/chính thức trước ngày lễ
                has_started = False
                if employee.th_employee_official_probationary_date and from_date and employee.th_employee_official_probationary_date < from_date:
                    has_started = True
                if employee.th_employee_official_promotion_date and from_date and employee.th_employee_official_promotion_date < from_date:
                    has_started = True
                
                # Kiểm tra ngày nghỉ việc phải sau ngày áp dụng nghỉ lễ
                has_not_quit = True
                if employee.th_employee_quit_date and from_date and employee.th_employee_quit_date <= from_date:
                    has_not_quit = False
                
                if has_started and has_not_quit:
                    th_holiday_accept = True

            worksheet.write(start_row_index, 0, index, normal_format)
            worksheet.write(start_row_index, 1, employee.registration_number if employee.registration_number else employee.th_intern_number if employee.th_intern_number else "", normal_format)
            worksheet.write(start_row_index, 2, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 3, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 4, employee.th_email if employee.th_email else "", normal_format)
            worksheet.write(start_row_index, 5, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 6, employee.job_id.name if employee.job_id else "", normal_format)
            worksheet.write(start_row_index, 7, employee.work_location_id.name if employee.work_location_id else "", normal_format)
            worksheet.write(start_row_index, 8, th_attendance_type, normal_format)
            worksheet.write(start_row_index, 9, employee.th_spec_att_id.name if employee.th_spec_att_id else "", normal_format)
            
            # Tính toán ngày công thực tập, thử việc và chính thức dựa trên các mốc thời gian
            start_date_month = date(partners.th_year, int(partners.th_month), 1)
            end_date_month = start_date_month + relativedelta(months=1) - relativedelta(days=1)
            
            # Công thức tính công thực tập (cột N), thử việc (cột O) và công chính thức (cột P)
            intern_formula = ""
            probationary_formula = ""
            official_formula = ""
            
            # Kiểm tra nhân viên có ngày lên thử việc từ thực tập không
            if employee.th_employee_official_probationary_date:
                probationary_date = employee.th_employee_official_probationary_date.date() if isinstance(employee.th_employee_official_probationary_date, datetime) else employee.th_employee_official_probationary_date
                joined_date = None
                
                # Lấy ngày bắt đầu làm việc (thực tập)
                if employee.th_joined_date:
                    joined_date = employee.th_joined_date.date() if isinstance(employee.th_joined_date, datetime) else employee.th_joined_date
                
                # Đã lên thử việc trước tháng này -> không có công thực tập
                if probationary_date <= start_date_month:
                    intern_formula = "0"
                # Chưa lên thử việc trong tháng -> toàn bộ công vào thực tập
                elif probationary_date > end_date_month:
                    # Nếu có ngày bắt đầu làm việc trong tháng, tính từ ngày đó
                    if joined_date and start_date_month <= joined_date <= end_date_month:
                        join_day = joined_date.day
                        intern_cols = []
                        for i in range(join_day - 1, len(my_calendar)):
                            intern_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                        intern_formula = f"""=SUM({','.join(intern_cols)})""" if intern_cols else "0"
                    elif joined_date and joined_date > end_date_month:
                        # Chưa bắt đầu làm việc trong tháng này
                        intern_formula = "0"
                    else:
                        # Đã bắt đầu từ trước hoặc không có thông tin -> toàn bộ công là thực tập
                        intern_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                # Lên thử việc trong tháng -> tách công thực tập và thử việc
                else:
                    probation_day = probationary_date.day
                    
                    # Xác định ngày bắt đầu tính công thực tập
                    if joined_date and start_date_month <= joined_date <= end_date_month:
                        # Bắt đầu làm việc trong tháng -> tính từ ngày joined_date đến trước probationary_date
                        join_day = joined_date.day
                        intern_cols = []
                        for i in range(join_day - 1, probation_day - 1):
                            intern_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                        intern_formula = f"""=SUM({','.join(intern_cols)})""" if intern_cols else "0"
                    elif joined_date and joined_date > probationary_date:
                        # Ngày bắt đầu sau ngày lên thử việc (trường hợp bất thường) -> không có công thực tập
                        intern_formula = "0"
                    else:
                        # Đã bắt đầu từ trước tháng hoặc không có thông tin -> tính từ đầu tháng đến trước probationary_date
                        intern_cols = []
                        for i in range(probation_day - 1):
                            intern_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                        intern_formula = f"""=SUM({','.join(intern_cols)})""" if intern_cols else "0"
            else:
                # Không có thông tin ngày lên thử việc
                if actual_state == 'intern':
                    # Kiểm tra ngày bắt đầu làm việc
                    if employee.th_joined_date:
                        joined_date = employee.th_joined_date.date() if isinstance(employee.th_joined_date, datetime) else employee.th_joined_date
                        if start_date_month <= joined_date <= end_date_month:
                            # Bắt đầu trong tháng -> tính từ ngày đó
                            join_day = joined_date.day
                            intern_cols = []
                            for i in range(join_day - 1, len(my_calendar)):
                                intern_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                            intern_formula = f"""=SUM({','.join(intern_cols)})""" if intern_cols else "0"
                        elif joined_date > end_date_month:
                            # Chưa bắt đầu trong tháng này
                            intern_formula = "0"
                        else:
                            # Đã bắt đầu từ trước
                            intern_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    else:
                        intern_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                else:
                    intern_formula = "0"
            
            # Kiểm tra nhân viên có ngày lên chính thức không
            if employee.th_employee_official_promotion_date and actual_state == 'official_staff':
                promotion_date = employee.th_employee_official_promotion_date.date() if isinstance(employee.th_employee_official_promotion_date, datetime) else employee.th_employee_official_promotion_date

                # Đã chính thức trước tháng này -> toàn bộ công vào chính thức
                if promotion_date <= start_date_month:
                    probationary_formula = "0"
                    official_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    intern_formula = "0"  # Đã chính thức -> không còn công thực tập
                    
                # Chưa lên chính thức trong tháng -> toàn bộ công vào thử việc
                elif promotion_date > end_date_month:
                    probationary_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    official_formula = "0"
                    # Giữ nguyên intern_formula đã tính ở trên

                # Lên chính thức trong tháng -> tách công
                else:
                    promo_day = employee.th_employee_official_promotion_date.day
                    probationary_cols = []
                    for i in range(promo_day - 1):
                        probationary_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                    probationary_formula = f"""=SUM({','.join(probationary_cols)})""" if probationary_cols else "0"
                    
                    # Công chính thức: từ ngày lên chính thức đến hết tháng
                    official_cols = []
                    for i in range(promo_day - 1, len(my_calendar)):
                        official_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                    official_formula = f"""=SUM({','.join(official_cols)})""" if official_cols else "0"
                    
            elif employee.th_employee_official_probationary_date and actual_state == 'probationary':
                # Nhân viên có ngày lên thử việc (từ thực tập sinh lên thử việc)
                probationary_date = employee.th_employee_official_probationary_date.date() if isinstance(employee.th_employee_official_probationary_date, datetime) else employee.th_employee_official_probationary_date
                if probationary_date <= start_date_month:
                    # Đã thử việc trước tháng này -> toàn bộ công vào thử việc, không có công thực tập
                    probationary_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    official_formula = "0"
                    intern_formula = "0"  # Quan trọng: đã lên thử việc rồi nên không còn công thực tập
                elif probationary_date > end_date_month:
                    # Chưa lên thử việc trong tháng -> toàn bộ công vào thực tập
                    probationary_formula = "0"
                    official_formula = "0"
                    intern_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                else:
                    # Lên thử việc trong tháng (từ thực tập lên thử việc)
                    probation_day = probationary_date.day
                    # Công thực tập: từ đầu tháng đến trước ngày lên thử việc
                    intern_cols = []
                    for i in range(probation_day - 1):
                        intern_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                    intern_formula = f"""=SUM({','.join(intern_cols)})""" if intern_cols else "0"
                    
                    # Công thử việc: từ ngày lên thử việc đến hết tháng
                    probationary_cols = []
                    for i in range(probation_day - 1, len(my_calendar)):
                        probationary_cols.append(f"{att_column_name_lst[i]}{real_row_index}")
                    probationary_formula = f"""=SUM({','.join(probationary_cols)})""" if probationary_cols else "0"
                    official_formula = "0"
            else:
                # Không có thông tin ngày lên chính thức hoặc thử việc
                if actual_state in ['official_staff']:
                    probationary_formula = "0"
                    official_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    intern_formula = "0"
                elif actual_state == 'probationary':
                    probationary_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    official_formula = "0"
                    intern_formula = "0"
                elif actual_state == 'intern':
                    intern_formula = F"""=SUM(T{real_row_index}:AX{real_row_index})"""
                    probationary_formula = "0"
                    official_formula = "0"
                else:
                    # Trạng thái khác
                    probationary_formula = "0"
                    official_formula = "0"
                    intern_formula = "0"
            
            # worksheet.write_formula(F"J{real_row_index}", )
            # Tổng cộng ngày công hưởng lương = Công thực làm (S) + L (trực) + M (nghỉ chế độ) + Q (nghỉ lễ) + R (nghỉ phép)
            worksheet.write_formula(F"K{real_row_index}", F"""=L{real_row_index}+M{real_row_index}+Q{real_row_index}+R{real_row_index}+S{real_row_index}""", number_format)
            worksheet.write_formula(F"L{real_row_index}", "", number_format)
            worksheet.write_formula(F"M{real_row_index}", law_leave_fomula % (real_row_index), number_format)
            worksheet.write_formula(F"N{real_row_index}", intern_formula, number_format)
            worksheet.write_formula(F"O{real_row_index}", probationary_formula, number_format)
            worksheet.write_formula(F"P{real_row_index}", official_formula, number_format)
            worksheet.write_formula(F"Q{real_row_index}", str(leave_len) if leave_len and th_holiday_accept else "", number_format)
            worksheet.write_formula(F"R{real_row_index}", paid_leave_fomula % (real_row_index), number_format)
            worksheet.write_formula(F"S{real_row_index}", F"""=SUM(T{real_row_index}:AX{real_row_index})""", number_format)

            worksheet.write(F"AY{real_row_index}", "", normal_format)
            worksheet.write(F"AZ{real_row_index}", ','.join([f'{f}' for f in str_day]) if str_day else "", normal_format)
            worksheet.write_formula(F"BA{real_row_index}", F"""=R{real_row_index}""", number_format)
            worksheet.write_formula(F"BB{real_row_index}", F"""=K{real_row_index}""", number_format)
            worksheet.write_formula(F"BC{real_row_index}", F"""=S{real_row_index}""", number_format)
            worksheet.write_formula(F"BD{real_row_index}", F"""=SUM(BE{real_row_index}:BG{real_row_index})""", number_format)
            worksheet.write_formula(F"BE{real_row_index}", F"""=Q{real_row_index}""", number_format)
            worksheet.write_formula(F"BF{real_row_index}", F"""=M{real_row_index}""", number_format)
            worksheet.write_formula(F"BG{real_row_index}", F"""=BA{real_row_index}""", number_format)
            worksheet.write(F"BH{real_row_index}", " ", normal_format)
            worksheet.write(F"BI{real_row_index}", " ", normal_format)
            worksheet.write(F"BJ{real_row_index}", " ", normal_format)
            worksheet.write_formula(F"BK{real_row_index}", wfh_fomula % (real_row_index), work_day_format)
            worksheet.write_formula(F"BL{real_row_index}", changed_work_number_fomula % (real_row_index), work_day_format)

            if employee.th_date_accept:
                th_date_accept = employee.th_date_accept
                worksheet.write(F"BM{real_row_index}", F"""=DATE({th_date_accept.year},{th_date_accept.month},{th_date_accept.day})""", date_format)
                if employee.th_rounding_end_date:
                    th_rounding_end_date = employee.th_rounding_end_date
                    worksheet.write(F"BN{real_row_index}", F"""=DATE({th_rounding_end_date.year},{th_rounding_end_date.month},{th_rounding_end_date.day})""", date_format)
                else:
                    worksheet.write(F"BN{real_row_index}", "", date_format)

            add_time = employee.th_spec_att_id.th_time if employee.th_spec_att_id else False
            late_time = employee.th_spec_att_id.th_time_is_late if employee.th_spec_att_id else False
            add_number = True if employee.th_attendance_type and employee.th_attendance_type == 'two_times' else False
            # Cho phép làm tròn công đối với chế độ thai sản khi chấm online (WFH)
            is_maternity = employee.th_spec_att_id.th_type == 'maternity'
            condition_wfh_fomula = F"""SUMIFS('Dữ liệu công'!$G$5:$G${number_of_att_row},'Dữ liệu công'!$A$5:$A${number_of_att_row},'Bảng tính công'!$C%s, 'Dữ liệu công'!I5:I{number_of_att_row},"WFH",'Dữ liệu công'!$D$5:$D${number_of_att_row},'Bảng tính công'!%s$4)"""
            condition_wfh_fomula1 = F""" IF(ISBLANK('Bảng tính công'!BM%s), FALSE, IF(ISBLANK('Bảng tính công'!BN%s), 'Bảng tính công'!BM%s <= 'Bảng tính công'!%s$4, AND('Bảng tính công'!BM%s <= 'Bảng tính công'!%s$4, 'Bảng tính công'!%s$4 <= 'Bảng tính công'!BN%s))) """
            work_day = F"""SUMIFS('Dữ liệu công'!$G$5:$G${number_of_att_row},'Dữ liệu công'!$A$5:$A${number_of_att_row},'Bảng tính công'!$C%s,'Dữ liệu công'!$D$5:$D${number_of_att_row},'Bảng tính công'!%s$4)"""
            if employee.id == 4725:
                print(1)
            if add_time and not add_number:
                parameters_one = F"""{work_day} > 0,"""
                condition_count = F"""IF((COUNTIFS('Dữ liệu công'!$A$5:$A${number_of_att_row},'Bảng tính công'!$C%s,'Dữ liệu công'!$D$5:$D${number_of_att_row},'Bảng tính công'!%s$4)-COUNTIFS('Dữ liệu công'!$A$5:$A${number_of_att_row},'Bảng tính công'!$C%s,'Dữ liệu công'!$D$5:$D${number_of_att_row},'Bảng tính công'!%s$4,'Dữ liệu công'!$G$5:$G${number_of_att_row}, 0))>1,1,0.5)"""
                for column_name in att_column_name_lst:
                    wfh_check_late = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({late_time / 480}, 2))" if not is_maternity else F"ROUND({late_time / 480}, 2)"
                    wfh_check_late_half = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({late_time / 960}, 2))" if not is_maternity else F"ROUND({late_time / 960}, 2)"
                    wfh_round = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({add_time / 480}, 2))" if not is_maternity else F"ROUND({add_time / 480}, 2)"
                    wfh_round_half = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({add_time / 960}, 2))" if not is_maternity else F"ROUND({add_time / 960}, 2)"

                    check_time_late = F"""{work_day % (start_row_index + 1, column_name)} + IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_check_late}, 0)"""
                    check_time_late_half_day = F"""{work_day % (start_row_index + 1, column_name)} + IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_check_late_half}, 0)"""
                    condition_round = F"""IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_round}, 0)"""
                    condition_round_half_day = F"""IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_round_half}, 0)"""
                    parameters_two = F"""IF(%s5 = "T7", MIN(IF({check_time_late_half_day} >=0.5, {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                         IF(%s5 = "CN", MIN(IF({check_time_late} >=0, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0),
                                         MIN(IF({check_time_late} >=1, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}),
                                         {condition_count % (start_row_index + 1, column_name, start_row_index + 1, column_name)})))"""

                    if column_name in col_wfl_day_sat_all:
                        parameters_two = F"""IF(%s5 = "CN", MIN(IF({check_time_late} >=0, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0),
                                             MIN(IF(({work_day % (start_row_index + 1, column_name)} + {condition_round}) >=1, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), {condition_count % (start_row_index + 1, column_name, start_row_index + 1, column_name)}))"""

                        work_days_fomula_extra = F"""=IF({parameters_one % (start_row_index + 1, column_name)} {parameters_two % (column_name)}, 0)"""

                    elif column_name in col_wfl_day_san:
                        parameters_two = F"""IF(%s5 = "T7", MIN(IF({check_time_late_half_day} >=0.5, {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                             IF(%s5 = "CN", MIN(IF({check_time_late_half_day} >=0.5, {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                             MIN(IF(({check_time_late}) >=1, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}),
                                             {condition_count % (start_row_index + 1, column_name, start_row_index + 1, column_name)})))"""

                        work_days_fomula_extra = F"""=IF({parameters_one % (start_row_index + 1, column_name)} {parameters_two % (column_name, column_name)}, 0)"""

                    elif column_name in col_wfl_day_san_all:
                        parameters_two = F"""IF(%s5 = "T7", MIN(IF({check_time_late_half_day} >=0.5, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                             MIN(IF(({check_time_late}) >=1, {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}),
                                             {condition_count % (start_row_index + 1, column_name, start_row_index + 1, column_name)}))"""

                        work_days_fomula_extra = F"""=IF({parameters_one % (start_row_index + 1, column_name)} {parameters_two % (column_name)}, 0)"""

                    else:
                        work_days_fomula_extra = F"""=IF({parameters_one % (start_row_index + 1, column_name)} {parameters_two % (column_name, column_name)}, 0)"""

                    worksheet.write_formula(F"{column_name}{start_row_index+1}", work_days_fomula_extra, work_day_format)

            elif add_time and add_number:
                parameters_one = F"""{work_day} <= 0, 0, """
                for column_name in att_column_name_lst:
                    wfh_check_late = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({late_time / 480}, 2))" if not is_maternity else F"ROUND({late_time / 480}, 2)"
                    wfh_check_late_half = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({late_time / 960}, 2))" if not is_maternity else F"ROUND({late_time / 960}, 2)"
                    wfh_round = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({add_time / 480}, 2))" if not is_maternity else F"ROUND({add_time / 480}, 2)"
                    wfh_round_half = F"IF({condition_wfh_fomula % (start_row_index + 1, column_name)} > 0, 0, ROUND({add_time / 960}, 2))" if not is_maternity else F"ROUND({add_time / 960}, 2)"

                    check_time_late = F"""{work_day % (start_row_index + 1, column_name)} + IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_check_late}, 0)"""
                    check_time_late_half_day = F"""{work_day % (start_row_index + 1, column_name)} + IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_check_late_half}, 0)"""
                    condition_round = F"""IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_round}, 0)"""
                    condition_round_half_day = F"""IF({condition_wfh_fomula1 % (start_row_index + 1, start_row_index + 1, start_row_index + 1, column_name, start_row_index + 1, column_name, column_name, start_row_index + 1)}, {wfh_round_half}, 0)"""
                    pregnancy_date = work_day % (start_row_index + 1, column_name) if late_time == add_time else f'{work_day % (start_row_index + 1, column_name)} + {condition_round}'

                    parameters_two = F"""IF( %s5 = "T7", MIN(IF({check_time_late_half_day} >= 0.5,
                                        {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                        IF( % s5 = "CN", MIN(IF({check_time_late} >= 0,
                                        {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0),
                                        
                                        IF({work_day % (start_row_index + 1, column_name,)} <= 0.5, {work_day % (start_row_index + 1, column_name)},
                                        IF(({check_time_late}) >= 1, 
                                        IF(({work_day % (start_row_index + 1, column_name)} + {condition_round})>=1, 1, ({work_day % (start_row_index + 1, column_name)} + {condition_round})),
                                        {work_day % (start_row_index + 1, column_name)}))))"""
                    work_days_fomula_extra_add = F""""""

                    if column_name in col_wfl_day_sat_all:
                        parameters_two = F"""IF( %s5 = "CN", MIN(IF({check_time_late} >= 0,
                                            {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0),
                                            IF({work_day % (start_row_index + 1, column_name,)} <= 0.5, {work_day % (start_row_index + 1, column_name)},
                                            IF(({check_time_late}) >= 1,
                                            IF(({work_day % (start_row_index + 1, column_name)} + {condition_round})>=1, 1,
                                            ({work_day % (start_row_index + 1, column_name)} + {condition_round})),
                                            {work_day % (start_row_index + 1, column_name)})))"""

                        work_days_fomula_extra_add = F"""=IF({parameters_one % (start_row_index + 1, column_name,)}{parameters_two % (column_name,)})"""

                    elif column_name in col_wfl_day_san:
                        parameters_two = F"""IF( %s5 = "T7", MIN(IF({check_time_late_half_day} >= 0.5,
                                        {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                        IF( % s5 = "CN", MIN(IF({check_time_late_half_day} >= 0.5,
                                        {work_day % (start_row_index + 1, column_name)} + {condition_round_half_day}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                        IF({work_day % (start_row_index + 1, column_name,)} <= 0.5, {work_day % (start_row_index + 1, column_name)},
                                        IF(({check_time_late}) >= 1,
                                        IF(({work_day % (start_row_index + 1, column_name)} + {condition_round})>=1, 1,
                                        ({work_day % (start_row_index + 1, column_name)} + {condition_round})),
                                        {work_day % (start_row_index + 1, column_name)}))))"""

                        work_days_fomula_extra_add = F"""=IF({parameters_one % (start_row_index + 1, column_name,)} {parameters_two % (column_name, column_name)})"""

                    elif column_name in col_wfl_day_san_all:
                        parameters_two = F"""IF( %s5 = "T7", MIN(IF({check_time_late_half_day} >= 0.5,
                                        {work_day % (start_row_index + 1, column_name)} + {condition_round}, {work_day % (start_row_index + 1, column_name)}), 0.5),
                                        IF({work_day % (start_row_index + 1, column_name,)} <= 0.5, {work_day % (start_row_index + 1, column_name)},
                                        IF(({check_time_late}) >= 1,
                                        IF(({work_day % (start_row_index + 1, column_name)} + {condition_round})>=1, 1,
                                        ({work_day % (start_row_index + 1, column_name)} + {condition_round})),
                                        {work_day % (start_row_index + 1, column_name)})))"""

                        work_days_fomula_extra_add = F"""=IF({parameters_one % (start_row_index + 1, column_name,)} {parameters_two % (column_name)})"""

                    else:
                        work_days_fomula_extra_add = F"""=IF({parameters_one % (start_row_index + 1, column_name,)}{parameters_two % (column_name, column_name)})"""

                    worksheet.write_formula(F"{column_name}{start_row_index + 1}", work_days_fomula_extra_add, work_day_format)
            else:
                for column_name in att_column_name_lst:
                    worksheet.write_formula(F"{column_name}{start_row_index+1}", work_days_fomula % (start_row_index+1, column_name), work_day_format)

            start_row_index += 1
            index += 1

        # Format Excel
        worksheet.set_row(4, 70)
        worksheet.set_column("A:A", 3.29)
        worksheet.set_column("B:C", 6.57)
        worksheet.set_column("D:E", 22)
        worksheet.set_column("F:F", 30)
        worksheet.set_column("G:G", 20)
        worksheet.set_column("H:P", 10)
        worksheet.set_column("S:S", 10)
        # worksheet.set_column("I:I", 15)
        worksheet.set_column("R:AX", 5)
        worksheet.set_column("AY:AY", 16)
        worksheet.set_column("BH:BH", 30)
        worksheet.freeze_panes("K6")
        worksheet.set_column('BK:BK', None, None, {'hidden': True})
        worksheet.set_column('BL:BL', None, None, {'hidden': True})


    def generate_attendance_request_sheet(self, workbook, data, partners, worksheet):
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy', 'right': 1, 'bottom': 3})
        time_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'hh:mm', 'right': 1, 'bottom': 3})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3})

        # Generate header
        worksheet.merge_range("A1:H1", "Chi tiết bù công", title_format)
        worksheet.merge_range("A2:H2", f"Tháng {partners.th_month} năm {partners.th_year}", title_format)

        worksheet.write(3, 0, 'Mã chấm công:', header_format)
        worksheet.write(3, 1, 'Tên N.Viên', header_format)
        worksheet.write(3, 2, 'Phòng ban', header_format)
        worksheet.write(3, 3, 'Loại điều chỉnh', header_format)
        worksheet.write(3, 4, 'Loại bù công', header_format)
        worksheet.write(3, 5, 'Ngày', header_format)
        worksheet.write(3, 6, 'Thời gian', header_format)
        worksheet.write(3, 7, 'Duyệt', header_format)

        # Generate data
        start_date = date(partners.th_year, int(partners.th_month), 1)
        end_date = start_date + relativedelta(months=1)
        start_row_index = 4
        adjustment_type = {'compensation': 'Bù công', 'excess_work': 'Thừa công',}
        request_type = {'morning_in': 'Vào sáng', 'morning_out': 'Ra sáng', 'afternoon_in': 'Vào chiều',
                        'afternoon_out': 'Ra chiều'}
        for request in self.sudo().env['th.attendance.request'].search(
                [('th_date_req', '>=', start_date), ('th_date_req', '<', end_date)], order='th_date_req asc'):
            employee = request.sudo().th_employee_id
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, adjustment_type.get(request.th_attendance_type) if adjustment_type.get(request.th_attendance_type) else "", normal_format)
            worksheet.write(start_row_index, 4, request_type.get(request.th_type) if request_type.get(request.th_type) else "", normal_format)
            worksheet.write(start_row_index, 5, request.th_date_req if request.th_date_req else "", date_format)
            worksheet.write(start_row_index, 6, float_to_time(request.th_time) if float_to_time(request.th_time) and request.th_attendance_type == 'compensation' else "", time_format)
            worksheet.write(start_row_index, 7, "Duyệt" if request.th_status == "confirm" else "", normal_format)
            start_row_index += 1

        # Format Excel
        worksheet.set_column("A:A", 15)
        worksheet.set_column("B:B", 25)
        worksheet.set_column("C:C", 41)
        worksheet.set_column("D:F", 16)
        worksheet.set_column("G:G", 8)

    def action_generate_excel_report(self):
        return self.env.ref('th_work_leave.th_employee_attendance_period_report_all_xlsx').report_action(self)

    def action_attendance_online(self, workbook, data, partners, worksheet):
        header_format = workbook.add_format({'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True, 'border': 1})
        title_format = workbook.add_format({'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter', 'text_wrap': True})
        normal_format = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3})
        date_format = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy hh:mm', 'right': 1, 'bottom': 3})
        number_format = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '#,##0.00', 'right': 1, 'bottom': 3})

        # Generate header
        worksheet.merge_range("A1:H1", "Chi tiết chấm công online", title_format)
        worksheet.merge_range("A2:H2", f"Tháng {partners.th_month} năm {partners.th_year}", title_format)
        worksheet.write(3, 0, 'Mã N.Viên:', header_format)
        worksheet.write(3, 1, 'Tên N.Viên', header_format)
        worksheet.write(3, 2, 'Phòng ban', header_format)
        worksheet.write(3, 3, 'Vào làm', header_format)
        worksheet.write(3, 4, 'Tan làm', header_format)
        worksheet.write(3, 5, 'Công', header_format)
        # worksheet.write(3, 6, 'Ghi chú', header_format)
        worksheet.write(3, 6, 'Duyệt', header_format)

        # Generate data online
        start_date = date(partners.th_year, int(partners.th_month), 1)
        end_date = start_date + relativedelta(months=1)
        start_row_index = 4
        time_format = workbook.add_format({'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'hh:mm', 'right': 1, 'bottom': 3})
        for request in self.sudo().env['hr.attendance'].search([('check_in', '>=', start_date), ('check_out', '<', end_date), ('th_att_code', '=', 'WFH')], order='check_in asc'):
            employee = request.sudo().employee_id
            worksheet.write(start_row_index, 0, employee.pin if employee.pin else "", normal_format)
            worksheet.write(start_row_index, 1, employee.name if employee.name else "", normal_format)
            worksheet.write(start_row_index, 2, employee.department_id.name if employee.department_id else "", normal_format)
            worksheet.write(start_row_index, 3, request.check_in + relativedelta(hours=7) if request.check_in else "", date_format)
            worksheet.write(start_row_index, 4, request.check_out + relativedelta(hours=7) if request.check_out else "", date_format)
            worksheet.write(start_row_index, 5, request.th_work_numbers if request.th_work_numbers else "", normal_format)
            worksheet.write(start_row_index, 6, "Duyệt" if request.state == 'approved' else "", normal_format)
            start_row_index += 1

        # Format Excel
        worksheet.set_column("A:A", 15)
        worksheet.set_column("B:B", 25)
        worksheet.set_column("C:C", 41)
        worksheet.set_column("D:E", 16)
        worksheet.set_column("F:F", 8)

        return start_row_index

    def _get_public_holiday(self, partners, ):
        wfl = 0
        first_day = date(partners.th_year, int(partners.th_month), 1)
        last_day = first_day + relativedelta(months=1, days=-1)
        public_leaves = self.env['resource.calendar.leaves'].sudo().search([
            ('resource_id', '=', False),
            '|', '|', '&', ('date_from', '>=', first_day), ('date_from', '<=', last_day),
            '&', ('date_to', '>=', first_day), ('date_to', '<=', last_day),
            '&', ('date_from', '<', first_day), ('date_to', '>', last_day)
        ])
        public_leaves_all = self.env['resource.calendar.leaves'].search(
            [('th_work_for_leave_state', '=', True)]).filtered(lambda d: d)
        wf_leave = self.env['th.work.for.leave'].search(
            [('th_calendar_leave_id', 'in', public_leaves_all.ids), ('th_wfl_date', '>=', first_day),
             ('th_wfl_date', '<=', last_day)])
        leave_len = 0
        from_date = False
        for leave in public_leaves:
            start_date = max(leave.date_from.date(), first_day)
            from_date = start_date
            end_date = min(leave.date_to.date(), last_day)
            num_of_sat = len(list(rrule(WEEKLY, byweekday=SA, dtstart=start_date, until=end_date)))
            num_of_sun = len(list(rrule(WEEKLY, byweekday=SU, dtstart=start_date, until=end_date)))

            for rec in leave.th_calendar_wfl_ids:
                wfl += rec.th_work_day

            leave_len += abs((start_date - end_date).days) + 1 - num_of_sun - num_of_sat / 2 - wfl
        wfl_day_sat_mor = [
            wfl.th_wfl_date.day if wfl.th_wfl_date.weekday() == 5 and wfl.th_wfl_select_session == 'am' else 0 for wfl
            in wf_leave]
        wfl_day_sat_all = [
            wfl.th_wfl_date.day if wfl.th_wfl_date.weekday() == 5 and wfl.th_wfl_select_session != 'am' else 0 for wfl
            in wf_leave]
        wfl_day_san = [
            wfl.th_wfl_date.day if wfl.th_wfl_date.weekday() == 6 and wfl.th_wfl_select_session != 'all' else 0 for wfl
            in wf_leave]
        wfl_day_san_all = [
            wfl.th_wfl_date.day if wfl.th_wfl_date.weekday() == 6 and wfl.th_wfl_select_session == 'all' else 0 for wfl
            in wf_leave]
        return leave_len, from_date, wfl_day_sat_mor, wfl_day_sat_all, wfl_day_san, wfl_day_san_all
