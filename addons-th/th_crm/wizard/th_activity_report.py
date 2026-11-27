from odoo import models, fields, api
from io import BytesIO
import base64
import xlsxwriter
from odoo.exceptions import ValidationError



class SummaryActivityReportWizard(models.TransientModel):
    _name = 'th.summary.activity.report.wizard'
    _description = 'Báo cáo tổng hợp lịch làm việc'

    th_responsible_user_id = fields.Many2one('res.users', string='Người phụ trách cơ hội')
    user_id = fields.Many2one('res.users', string='Người được phân công')
    state = fields.Selection([('pending', 'Chưa hoàn thành'), ('done', 'Đã hoàn thành')], string='Trạng thái')
    th_activity_type_id = fields.Many2one('mail.activity.type', string='Kiểu hoạt động')
    th_progress_state = fields.Selection([
        ('early', 'Nhanh'),
        ('on_time', 'Đúng tiến độ'),
        ('late', 'Chậm')
    ], string='Tiến độ')
    th_date_start = fields.Date(string='Từ ngày', required=True)
    th_date_end = fields.Date(string='Đến ngày', required=True)

    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)

    th_filter = fields.Boolean(string='Bộ lọc')

    @api.onchange('th_filter')
    def onchange_th_filter(self):
        if not self.th_filter:
            self.th_responsible_user_id = False
            self.user_id = False
            self.state = False
            self.th_activity_type_id = False
            self.th_progress_state = False



    @api.constrains('th_date_start', 'th_date_end')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_end and rec.th_date_start and rec.th_date_end < rec.th_date_start:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_start or not rec.th_date_end:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    @api.model
    def _get_th_progress_state(self, log):
        if log.state != 'done' or not log.th_datetime_done or not log.th_datetime_deadline:
            return None
        if log.th_datetime_done <= log.th_datetime_deadline:
            if log.th_datetime_done.date() < log.th_datetime_deadline.date():
                return 'early'
            else:
                return 'on_time'
        return 'late'

    def th_action_generate_report(self):
        domain = [
            ('th_datetime_deadline', '>=', self.th_date_start),
            ('th_datetime_deadline', '<=', self.th_date_end),
        ]

        if self.user_id:
            domain.append(('user_id', '=', self.user_id.id))
        if self.th_responsible_user_id:
            domain.append(('create_uid', '=', self.th_responsible_user_id.id))
        if self.state:
            domain.append(('state', '=', self.state))
        if self.th_activity_type_id:
            domain.append(('th_activity_type_id', '=', self.th_activity_type_id.id))

        logs = self.env['th.summary.activity'].search(domain)

        # Áp dụng tiến độ nếu có chọn
        if self.th_progress_state:
            logs = logs.filtered(lambda l: self._get_th_progress_state(l) == self.th_progress_state)

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet("Báo cáo lịch làm việc")

        # Định dạng
        wrap_format = workbook.add_format({'text_wrap': True, 'valign': 'top'})
        header_format = workbook.add_format({'bold': True, 'bg_color': '#CCCCCC', 'valign': 'vcenter'})
        pending_format = workbook.add_format({
            'bg_color': '#F8CBAD',
            'text_wrap': True,
            'valign': 'top'
        })

        # Header
        headers = ['Cơ hội', 'Kiểu hoạt động', 'Người phân công', 'Hạn hoàn thành',
                   'Ngày hoàn thành', 'Ghi chú', 'Trạng thái', 'Tiến độ']
        col_widths = [25, 20, 20, 20, 20, 40, 15, 20]

        for col_num, (header, width) in enumerate(zip(headers, col_widths)):
            sheet.write(0, col_num, header, header_format)
            sheet.set_column(col_num, col_num, width)

        # Dữ liệu
        for row_num, log in enumerate(logs, start=1):
            row_format = pending_format if log.state == 'pending' else wrap_format
            progress = self._get_th_progress_state(log)

            sheet.write(row_num, 0, log.th_res_name or '', row_format)
            sheet.write(row_num, 1, log.th_activity_type_id.name or '', row_format)
            sheet.write(row_num, 2, log.user_id.name or '', row_format)
            sheet.write(row_num, 3, log.th_datetime_deadline.strftime('%Y-%m-%d %H:%M') if log.th_datetime_deadline else '', row_format)
            sheet.write(row_num, 4, log.th_datetime_done.strftime('%Y-%m-%d %H:%M') if log.th_datetime_done else '', row_format)
            sheet.write(row_num, 5, log.th_note or '', row_format)
            sheet.write(row_num, 6, dict(log._fields['state'].selection).get(log.state, ''), row_format)
            sheet.write(row_num, 7, dict(self._fields['th_progress_state'].selection).get(progress, ''), row_format)
            sheet.set_row(row_num, 40)

        # Tổng
        sheet.write(len(logs) + 2, 0, 'Tổng số lịch hẹn:', header_format)
        sheet.write(len(logs) + 2, 1, len(logs), wrap_format)

        workbook.close()
        output.seek(0)
        data = output.read()

        self.th_report_file = base64.b64encode(data)
        self.th_file_name = f'Bao_cao_activity_{self.th_date_start}_{self.th_date_end}.xlsx'

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'th.summary.activity.report.wizard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
