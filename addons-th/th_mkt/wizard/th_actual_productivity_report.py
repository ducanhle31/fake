from odoo import models, fields, api
from io import BytesIO
import base64
import xlsxwriter
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError



class ThActualProductivityReportWizard(models.TransientModel):
    _name = 'th.actual.productivity.report.wizard'
    _description = 'Báo cáo năng xuất thực đạt chương trình theo ngày'



    th_mkt_project_ids = fields.Many2many('th.mkt.project', string='Dự án', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True)
    th_deadline = fields.Date(string="Ngày kết thúc", required=True)

    # Hàm xuất báo cáo năng xuất thực đạt chương trình theo ngày
    def action_export_excel(self):
        origins = self.env["th.origin"].search([])
        lines = []

        l5b_stages = self.env['crm.stage'].search([
            ('name', 'ilike', 'L5B')
        ])
        l5b_stage_ids = l5b_stages.ids

        # Lấy tất cả leads trong khoảng ngày
        leads = self.env['crm.lead'].search([
            ('th_l5b_aof_date_getfly', '>=', self.th_start_date),
            ('th_l5b_aof_date_getfly', '<=', self.th_deadline),
            ('stage_id', 'in', l5b_stage_ids),
        ])
        leads = self.env['crm.lead'].search(
            [('th_l5b_aof_date_getfly', '>=', self.th_start_date), ('stage_id', 'in', l5b_stage_ids), ])
        # Group theo ngày + origin
        lead_map = {}
        for lead in leads:
            key = (lead.th_origin_id.id, lead.th_l5b_aof_date_getfly)
            lead_map[key] = lead_map.get(key, 0) + 1

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Report")

        # Định dạng
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#95C57E'
        })
        footer_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#FCF3CC', 'font_color': '#F30621'
        })

        # Header
        headers = ["CHƯƠNG TRÌNH"]
        current_date = self.th_start_date
        while current_date <= self.th_deadline:
            headers.append("NGÀY " + current_date.strftime("%d/%m"))
            current_date += timedelta(days=1)

        # Cột rộng
        col_widths = [15] + [15] * (len(headers) - 1)
        for i, w in enumerate(col_widths):
            worksheet.set_column(i, i, w)

        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)

        wrap_format = workbook.add_format({
            'text_wrap': True, 'align': 'center', 'valign': 'vcenter', 'border': 1
        })

        row = 1
        for origin in origins:
            worksheet.write(row, 0, origin.th_code, wrap_format)
            row += 1
        worksheet.write(row, 0, "TỔNG", footer_format)



        row = 1
        current_date = self.th_start_date
        while current_date <= self.th_deadline:
            col = 1
            day_total = []
            for origin in origins:
                total = lead_map.get((origin.id, current_date), 0)
                worksheet.write(col, row, total, wrap_format)
                col += 1
                day_total.append(total)
            worksheet.write(col, row, sum(day_total), footer_format)

            row += 1
            current_date += timedelta(days=1)

        workbook.close()
        output.seek(0)

        self.th_report_file = base64.b64encode(output.read())
        self.th_file_name = f"Báo cáo năng suất thực đạt chương trình theo ngày {self.th_start_date} - {self.th_deadline}.xlsx"

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
