from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json
import io
import base64
from datetime import datetime, timedelta

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class ThRecruitmentReportWizard(models.TransientModel):
    _name = 'th.recruitment.report.wizard'
    _description = 'Xuất Báo cáo Tuyển dụng'

    date_from = fields.Date(string='Từ ngày',
                            required=True,
                            default=fields.Date.context_today)
    date_to = fields.Date(string='Đến ngày',
                          required=True,
                          default=fields.Date.context_today)
    report_type = fields.Selection([('cv_quantity', 'Báo cáo Số lượng CV theo ngày'),
                                    ('mail_sent', 'Báo cáo Gửi Mail mời phỏng vấn')],
                                   string='Loại báo cáo',
                                   required=True,
                                   default='cv_quantity')
    file_data = fields.Binary(string='File Báo cáo',
                              readonly=True)
    file_name = fields.Char(string='Tên file',
                            readonly=True)

    def action_export_report(self):
        if not xlsxwriter:
            raise ValidationError("Thư viện 'xlsxwriter' chưa được cài đặt trên hệ thống.")
        if self.date_from > self.date_to:
            raise ValidationError("Ngày bắt đầu không được lớn hơn ngày kết thúc.")
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        if self.report_type == 'cv_quantity':
            self._generate_cv_quantity_report(workbook)
            filename = 'Bao_cao_CV_theo_ngay.xlsx'
        else:
            self._generate_mail_sent_report(workbook)
            filename = 'Bao_cao_gui_mail.xlsx'
        workbook.close()
        output.seek(0)
        self.write({
            'file_data': base64.b64encode(output.read()),
            'file_name': filename
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'th.recruitment.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    # Hàm tạo danh sách ngày từ date_from đến date_to
    def _get_date_list(self):
        start = self.date_from
        end = self.date_to
        date_list = []
        delta = end - start
        for i in range(delta.days + 1):
            day = start + timedelta(days=i)
            date_list.append(day)
        return date_list

    def _generate_cv_quantity_report(self, workbook):
        sheet = workbook.add_worksheet("Số lượng CV")
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#FFC000'})
        cell_format = workbook.add_format({'border': 1})
        date_format = workbook.add_format({'border': 1, 'num_format': 'dd/mm/yyyy', 'align': 'center', 'bg_color': '#FFC000'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        area_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#b5e6a2'})
        percent_format = workbook.add_format({'border': 1, 'num_format': '0%', 'align': 'center'})
        percent_area_format = workbook.add_format({'bold': True, 'border': 1, 'num_format': '0%', 'align': 'center', 'bg_color': '#b5e6a2'})
        percent_header_format = workbook.add_format({'bold': True, 'border': 1, 'num_format': '0%', 'align': 'center', 'bg_color': '#FFC000'})
        # Tiêu đề cột ngày
        date_list = self._get_date_list()
        sheet.set_column(0, 0, 35)
        sheet.set_column(1, len(date_list) + 1, 16)
        sheet.set_column(len(date_list) + 2, len(date_list) + 2, 18)
        sheet.write(0, 0, "BÁO CÁO SỐ LƯỢNG CV THEO NGÀY", bold_format)
        sheet.write(1, 0, "Khu vực/Nguồn", header_format)
        col = 1
        for d in date_list:
            sheet.write_datetime(1, col, d, date_format)
            col += 1
        sheet.write(1, col, "Grand Total", header_format)
        sheet.write(1, len(date_list) + 2, "Tỷ lệ CV", header_format)
        applicants = self.env['hr.applicant'].search([('create_date', '>=', self.date_from),
                                                      ('create_date', '<=', self.date_to)])
        data = {}
        for app in applicants:
            area_key = (app.th_area_id.id, app.th_area_id.name or 'Chưa xác định')
            channel_key = (app.th_channel_id.id, app.th_channel_id.name or 'Chưa xác định')
            date_key = app.create_date.date()
            if area_key not in data:
                data[area_key] = {}
            if channel_key not in data[area_key]:
                data[area_key][channel_key] = {}
            data[area_key][channel_key][date_key] = data[area_key][channel_key].get(date_key, 0) + 1
        # Ghi dữ liệu ra Excel
        from xlsxwriter.utility import xl_rowcol_to_cell
        row = 2
        grand_total_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#FFC000'})
        grand_total_row = [0] * len(date_list)
        # Tính trước vị trí dòng Tổng để dùng trong công thức tỉ lệ CV
        tong_row_idx = 2
        for _, channels in data.items():
            tong_row_idx += 1 + len(channels)
        tong_grand_total_cell = xl_rowcol_to_cell(tong_row_idx, len(date_list) + 1, row_abs=True, col_abs=True)
        for area, channels in data.items():
            # Ghi dòng Khu vực ứng tuyển
            sheet.write(row, 0, area[1], area_format)  # Tên khu vực
            # Tính tổng khu vực theo ngày
            area_total_by_date = [0] * len(date_list)
            # Lưu lại vị trí dòng khu vực để điền tổng sau nếu muốn hoặc điền luôn
            area_row_idx = row
            row += 1
            for channel, dates in channels.items():
                sheet.write(row, 0, channel[1], cell_format)  # Tên nguồn
                channel_total = 0
                for idx, d in enumerate(date_list):
                    count = dates.get(d, 0)
                    sheet.write(row, idx + 1, count if count > 0 else '', cell_format)
                    channel_total += count
                    area_total_by_date[idx] += count
                    grand_total_row[idx] += count
                sheet.write(row, len(date_list) + 1, channel_total, bold_format)
                # Công thức tỉ lệ CV cho dòng nguồn
                channel_total_cell = xl_rowcol_to_cell(row, len(date_list) + 1)
                sheet.write_formula(row, len(date_list) + 2, f'=IFERROR({channel_total_cell}/{tong_grand_total_cell},0)', percent_format)
                row += 1
                
            # Điền tổng số liệu cho dòng Khu vực ứng tuyển
            area_grand_total = sum(area_total_by_date)
            for idx, count in enumerate(area_total_by_date):
                sheet.write(area_row_idx, idx + 1, count if count > 0 else '', area_format)
            sheet.write(area_row_idx, len(date_list) + 1, area_grand_total, area_format)

            # Công thức tỉ lệ CV cho dòng khu vực
            area_total_cell = xl_rowcol_to_cell(area_row_idx, len(date_list) + 1)
            sheet.write_formula(area_row_idx, len(date_list) + 2, f'=IFERROR({area_total_cell}/{tong_grand_total_cell},0)', percent_area_format)

        sheet.write(row, 0, "Grand Total", grand_total_format)
        for idx, count in enumerate(grand_total_row):
            sheet.write(row, idx + 1, count if count > 0 else '', grand_total_format)
        sheet.write(row, len(date_list) + 1, sum(grand_total_row), grand_total_format)
        sheet.write(row, len(date_list) + 2, 1 if sum(grand_total_row) > 0 else 0, percent_header_format)

    def _generate_mail_sent_report(self, workbook):
        sheet = workbook.add_worksheet("Mail đã gửi")
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#FFC000'})
        cell_format = workbook.add_format({'border': 1})
        date_format = workbook.add_format({'border': 1, 'num_format': 'dd/mm/yyyy', 'align': 'center', 'bg_color': '#FFC000'})
        bold_format = workbook.add_format({'bold': True, 'border': 1})
        area_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#b5e6a2'})
        
        percent_format = workbook.add_format({'border': 1, 'num_format': '0%', 'align': 'center'})
        percent_area_format = workbook.add_format({'bold': True, 'border': 1, 'num_format': '0%', 'align': 'center', 'bg_color': '#b5e6a2'})
        percent_header_format = workbook.add_format({'bold': True, 'border': 1, 'num_format': '0%', 'align': 'center', 'bg_color': '#FFC000'})
        # Tiêu đề cột ngày
        date_list = self._get_date_list()
        sheet.set_column(0, 0, 35)
        sheet.set_column(1, len(date_list) + 1, 16)
        sheet.set_column(len(date_list) + 2, len(date_list) + 2, 18)
        sheet.write(0, 0, "BÁO CÁO GỬI MAIL MỜI PHỎNG VẤN", bold_format)
        sheet.write(1, 0, "Khu vực/BP/Nguồn", header_format)
        col = 1
        for d in date_list:
            sheet.write_datetime(1, col, d, date_format)
            col += 1
        sheet.write(1, col, "Grand Total", header_format)
        sheet.write(1, len(date_list) + 2, "Tỉ lệ đạt được", header_format)
        # Tìm mail đã gửi
        sent_mails = self.env['th.applicant.mail.sent'].search([
            ('date', '>=', datetime.combine(self.date_from, datetime.min.time())),
            ('date', '<=', datetime.combine(self.date_to, datetime.max.time())),
            ('state', '=', 'sent')
        ])
        data = {}
        for mail in sent_mails:
            applicant = mail.th_applicant_id
            if not applicant:
                continue
            area_key = (applicant.th_area_id.id, applicant.th_area_id.name or 'Chưa xác định')
            job_key = (applicant.department_id.id, applicant.department_id.name or 'Chưa xác định')
            mail_date = mail.date.date()
            if area_key not in data:
                data[area_key] = {}
            if job_key not in data[area_key]:
                data[area_key][job_key] = {}
            data[area_key][job_key][mail_date] = data[area_key][job_key].get(mail_date, 0) + 1
        # Ghi dữ liệu ra Excel
        from xlsxwriter.utility import xl_rowcol_to_cell
        row = 2
        grand_total_format = workbook.add_format({'bold': True, 'border': 1, 'bg_color': '#FFC000'})
        grand_total_row = [0] * len(date_list)
        # Tính trước vị trí dòng Tổng để dùng trong công thức tỉ lệ đạt được
        tong_row_idx = 2
        for _, jobs in data.items():
            tong_row_idx += 1 + len(jobs)
        tong_grand_total_cell = xl_rowcol_to_cell(tong_row_idx, len(date_list) + 1, row_abs=True, col_abs=True)
        for area, jobs in data.items():
            sheet.write(row, 0, area[1], area_format)
            area_total_by_date = [0] * len(date_list)
            area_row_idx = row
            row += 1
            for job, dates in jobs.items():
                sheet.write(row, 0, job[1], cell_format)
                job_total = 0
                for idx, d in enumerate(date_list):
                    count = dates.get(d, 0)
                    sheet.write(row, idx + 1, count if count > 0 else '', cell_format)
                    job_total += count
                    area_total_by_date[idx] += count
                    grand_total_row[idx] += count
                sheet.write(row, len(date_list) + 1, job_total, bold_format)
                # Công thức tỉ lệ đạt được cho dòng phòng ban
                job_total_cell = xl_rowcol_to_cell(row, len(date_list) + 1)
                sheet.write_formula(row, len(date_list) + 2, f'=IFERROR({job_total_cell}/{tong_grand_total_cell},0)', percent_format)
                row += 1
            
            total_area = sum(area_total_by_date)
            for idx, count in enumerate(area_total_by_date):
                sheet.write(area_row_idx, idx + 1, count if count > 0 else '', area_format)
            sheet.write(area_row_idx, len(date_list) + 1, total_area, area_format)
            # Công thức tỉ lệ đạt được cho dòng khu vực
            area_total_cell = xl_rowcol_to_cell(area_row_idx, len(date_list) + 1)
            sheet.write_formula(area_row_idx, len(date_list) + 2, f'=IFERROR({area_total_cell}/{tong_grand_total_cell},0)', percent_area_format)

        sheet.write(row, 0, "Tổng", grand_total_format)
        for idx, count in enumerate(grand_total_row):
            sheet.write(row, idx + 1, count if count > 0 else '', grand_total_format)
        sheet.write(row, len(date_list) + 1, sum(grand_total_row), grand_total_format)
        # Tỉ lệ đạt được của dòng Tổng luôn là 100% nếu có dữ liệu
        sheet.write(row, len(date_list) + 2, 1 if sum(grand_total_row) > 0 else 0, percent_header_format)
