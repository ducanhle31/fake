import base64
import io
from calendar import monthrange
from datetime import date

import xlsxwriter

from odoo import api, fields, models
from odoo.exceptions import UserError


class ThMktExportProgramReportWizard(models.TransientModel):
    _name = 'th.mkt.program.report.wizard'
    _description = 'Xuất báo cáo năng suất theo chương trình'

    th_date_y = fields.Date('Ngày thống kê', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)

    @api.onchange('th_date_y')
    def _onchange_report_filters(self):
        self.th_report_file = False
        self.th_file_name = False

    def _get_l5b_stage_ids(self):
        return [
            self.env.ref('th_crm.th_stage_lead8').id,
            self.env.ref('th_crm.th_stage_lead9').id,
            self.env.ref('th_crm.th_stage_lead10').id,
            self.env.ref('th_crm.th_stage_lead11').id,
            self.env.ref('th_crm.th_stage_lead12').id,
            self.env.ref('th_crm.th_stage_lead13').id,
        ]

    def get_stage_change_date(self, lead_id, l5b_stage_ids):
        tracking_domain = [
            ('field', '=', 'stage_id'),
            ('record_id', '=', lead_id),
            ('new_value_integer', 'in', l5b_stage_ids),
        ]
        track = self.env['mail.tracking.value'].search(tracking_domain, order='create_date asc', limit=1)
        return track.create_date.date() if track else None

    def get_program_report(self, date_y):
        program_lines = []
        selected_month = date_y.month
        selected_year = date_y.year
        first_day = date_y.replace(day=1)
        last_day = date(selected_year, selected_month, monthrange(selected_year, selected_month)[1])

        l5b_stage_ids = self._get_l5b_stage_ids()

        th_origin_ids = self.env['th.origin'].search([])
        for origin in th_origin_ids:
            task_ids = self.env['th.mkt.project.task'].search([
                ('th_origin_id', '=', origin.id),
                ('create_date', '>=', first_day),
                ('create_date', '<=', last_day),
            ])
            th_l5b = sum(task.th_l5b_new_target or 0 for task in task_ids)

            l5b_in_day = self._count_l5b_in_day(origin, date_y, l5b_stage_ids)
            l5b_aof_in_day = self._count_l5b_aof_in_day(origin, date_y, l5b_stage_ids)
            l5b_in_month = self._count_l5b_in_month(origin, first_day, last_day, l5b_stage_ids)
            l5b_aof_in_month = self._count_l5b_aof_in_month(origin, first_day, last_day, l5b_stage_ids)

            percent = (l5b_in_month / th_l5b * 100) if th_l5b else 0

            program_lines.append({
                'program': origin.name,
                'th_l5b': th_l5b,
                'l5b_in_day': l5b_in_day,
                'l5b_aof_in_day': l5b_aof_in_day,
                'l5b_in_month': l5b_in_month,
                'l5b_aof_in_month': l5b_aof_in_month,
                'percent': percent,
            })
        return program_lines

    def _count_l5b_in_day(self, origin_id, date_y, l5b_stage_ids):
        domain = [
            ('th_origin_id', '=', origin_id.id),
            ('stage_id', 'in', l5b_stage_ids),
            ('create_date', '>=', date_y.strftime('%Y-%m-%d') + ' 00:00:00'),
            ('create_date', '<=', date_y.strftime('%Y-%m-%d') + ' 23:59:59'),
            ('th_is_a_duplicate_opportunity', '=', False),
        ]
        return self.env['crm.lead'].search_count(domain)

    def _count_l5b_aof_in_day(self, origin_id, date_y, l5b_stage_ids):
        domain = [
            ('th_origin_id', '=', origin_id.id),
            ('stage_id', 'in', l5b_stage_ids),
            ('th_l5b_aof_date_getfly', '=', date_y),
            ('create_date', '>=', date_y.strftime('%Y-%m-%d') + ' 00:00:00'),
            ('create_date', '<=', date_y.strftime('%Y-%m-%d') + ' 23:59:59'),
            ('th_is_a_duplicate_opportunity', '=', False),
        ]
        return self.env['crm.lead'].search_count(domain)

    def _count_l5b_in_month(self, origin_id, first_day, last_day, l5b_stage_ids):
        domain = [
            ('th_origin_id', '=', origin_id.id),
            ('stage_id', 'in', l5b_stage_ids),
            ('create_date', '>=', first_day.strftime('%Y-%m-%d') + ' 00:00:00'),
            ('create_date', '<=', last_day.strftime('%Y-%m-%d') + ' 23:59:59'),
            ('th_is_a_duplicate_opportunity', '=', False),
        ]
        return self.env['crm.lead'].search_count(domain)

    def _count_l5b_aof_in_month(self, origin_id, first_day, last_day, l5b_stage_ids):
        domain = [
            ('th_origin_id', '=', origin_id.id),
            ('stage_id', 'in', l5b_stage_ids),
            ('th_l5b_aof_date_getfly', '>=', first_day),
            ('th_l5b_aof_date_getfly', '<=', last_day),
            ('create_date', '>=', first_day.strftime('%Y-%m-%d') + ' 00:00:00'),
            ('create_date', '<=', last_day.strftime('%Y-%m-%d') + ' 23:59:59'),
            ('th_is_a_duplicate_opportunity', '=', False),
        ]
        return self.env['crm.lead'].search_count(domain)

    def export_excel_program_report(self, program_lines):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        ws = workbook.add_worksheet('Báo cáo trường')

        header = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#B7E8ED', 'border': 1})
        total = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#f7d386', 'border': 1})
        normal = workbook.add_format({'align': 'center', 'border': 1})

        ws.set_column('A:A', 40)
        ws.set_column('B:B', 20)
        for col in range(2, 7):
            ws.set_column(col, col, 20)

        ws.merge_range('A1:A2', 'CHƯƠNG TRÌNH', header)
        ws.merge_range('B1:B2', 'KẾ HOẠCH L5B', header)
        ws.merge_range('C1:D1', 'THỰC ĐẠT THEO NGÀY', header)
        ws.merge_range('E1:F1', f'THỰC ĐẠT THÁNG {self.th_date_y.strftime("%m/%Y")}', header)
        ws.merge_range('G1:G2', 'TIẾN ĐỘ THỰC HIỆN', header)
        ws.write('C2', 'L5B/NGÀY', header)
        ws.write('D2', 'L5B AOF/NGÀY', header)
        ws.write('E2', 'Thực đạt L5B', header)
        ws.write('F2', 'Thực đạt L5B AOF', header)

        row_index = 2
        for line in program_lines:
            ws.write(row_index, 0, line['program'], normal)
            ws.write(row_index, 1, line['th_l5b'], normal)
            ws.write(row_index, 2, line['l5b_in_day'], normal)
            ws.write(row_index, 3, line['l5b_aof_in_day'], normal)
            ws.write(row_index, 4, line['l5b_in_month'], normal)
            ws.write(row_index, 5, line['l5b_aof_in_month'], normal)
            ws.write(row_index, 6, f"{round(line['percent'], 2)}%", normal)
            row_index += 1

        ws.write(row_index, 0, "TỔNG", total)
        ws.write(row_index, 1, sum(line['th_l5b'] for line in program_lines), total)
        ws.write(row_index, 2, sum(line['l5b_in_day'] for line in program_lines), total)
        ws.write(row_index, 3, sum(line['l5b_aof_in_day'] for line in program_lines), total)
        ws.write(row_index, 4, sum(line['l5b_in_month'] for line in program_lines), total)
        ws.write(row_index, 5, sum(line['l5b_aof_in_month'] for line in program_lines), total)
        ws.write(row_index, 6, f"{round(sum(line['percent'] for line in program_lines), 2)}%", total)

        workbook.close()
        output.seek(0)
        filecontent = output.read()
        output.close()
        file_name = "Báo cáo theo chương trình.xlsx"
        report_id = self.env['ir.attachment'].create({
            'name': file_name,
            'type': 'binary',
            'datas': base64.b64encode(filecontent),
            'res_model': self._name,
            'res_id': self.id,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{report_id.id}?download=true',
            'target': 'new',
        }

    def action_export_school_report(self):
        if not self.th_date_y:
            raise UserError("Bạn phải chọn ngày báo cáo!")
        program_lines = self.get_program_report(self.th_date_y)
        return self.export_excel_program_report(program_lines)
