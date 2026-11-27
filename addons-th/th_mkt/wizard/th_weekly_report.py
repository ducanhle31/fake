from odoo import models, fields, api
from io import BytesIO
import base64
import xlsxwriter
from odoo.exceptions import ValidationError



class ThWeeklyReportWizard(models.TransientModel):
    _name = 'th.weekly.report.wizard'
    _description = 'Báo cáo tiến độ theo tuần'



    th_mkt_project_ids = fields.Many2many('th.mkt.project', string='Dự án', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True)
    th_deadline = fields.Date(string="Ngày kết thúc", required=True)

    # Hàm xuất báo cáo tiến độ theo tuần
    def action_export_excel(self):
        module_ids = list(set(self.th_mkt_project_ids.mapped('th_module_ids').ids))
        origins = self.env["th.origin"].search([
            ('th_module_ids', 'in', module_ids)
        ])
        lines = []

        l5b_stages = self.env['crm.stage'].search([
            ('name', 'ilike', 'L5B')
        ])
        l5b_stage_ids = l5b_stages.ids

        for origin in origins:
            tasks = self.env["th.mkt.project.task"].search([
                ("th_origin_id", "=", origin.id),
                ("th_deadline", "<=", self.th_deadline),
                ("th_deadline", ">=", self.th_start_date),
            ])
            total_l5b = sum(tasks.mapped("th_l5b_new_target"))

            l5b_new = []
            for task in tasks:
                l5b_new_total = self.env['crm.lead'].search_count([
                    ('th_l5b_aof_date_getfly', "<=", task.th_deadline),
                    ('th_l5b_aof_date_getfly', ">=", task.th_start_date),
                    ('th_registration_date', "<=", task.th_deadline),
                    ('th_registration_date', ">=", task.th_start_date),
                    ('stage_id', 'in', l5b_stage_ids),

                ])
                l5b_new.append(l5b_new_total)

            # tồn
            l5b_old_real = []
            for task in tasks:
                l5b_old_total = self.env['crm.lead'].search_count([
                    ('th_l5b_aof_date_getfly', "<=", task.th_deadline),
                    ('th_l5b_aof_date_getfly', ">=", task.th_start_date),
                    # ('th_registration_date', ">", task.deadline),
                    ('th_registration_date', "<", task.th_start_date),
                    ('stage_id', 'in', l5b_stage_ids),

                ])
                l5b_old_real.append(l5b_old_total)

            tasks = self.env["th.mkt.project.task"].search([
                ("th_origin_id", "=", origin.id),
                ("th_deadline", "<", self.th_start_date),
                ("th_mkt_project_id", "in", self.th_mkt_project_ids.ids),
            ])
            total_l5b_expect = sum(tasks.mapped("th_l5b_new_target"))


            l5b_old = []
            for task in tasks:
                l5b_old_total = self.env['crm.lead'].search_count([
                    ('th_l5b_aof_date_getfly', "<=", task.th_deadline),
                    ('th_l5b_aof_date_getfly', ">=", task.th_start_date),
                    ('th_registration_date', "<=", task.th_deadline),
                    ('th_registration_date', ">=", task.th_start_date),
                ])
                l5b_old.append(l5b_old_total)

            lines.append({
                "origin_id": origin.id,
                "origin_name": origin.th_code,
                "total_l5b": total_l5b,
                "l5b_old": total_l5b_expect-sum(l5b_old),
                "l5b_new": sum(l5b_new),
                "l5b_old_real": sum(l5b_old_real),
            })

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Report")

        # Định dạng
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#F59B07'
        })
        header_format2 = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#FAE69A'
        })
        header_format3 = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#CDD9F8'
        })

        # Merge header
        worksheet.merge_range('A2:A3', "Chương trình", header_format)
        worksheet.merge_range('B2:D2', "KẾ HOẠCH THỰC HIỆN THEO TUẦN", header_format2)
        worksheet.merge_range('E2:H2', "THỰC ĐẠT L5B THEO TUẦN", header_format3)

        # Sub-headers (dòng 2)
        headers = [
            "", "TỔNG", "L5B MỚI", "L5B TỒN",
            "TỔNG", "L5B MỚI", "L5B TỒN", "% THỰC ĐẠT"
        ]
        col_widths = [15] + [12] * 6 + [24]
        for i, w in enumerate(col_widths):
            worksheet.set_column(i, i, w)

        for col, header in enumerate(headers):
            worksheet.write(2, col, header, header_format2 if col in range(1,4) else header_format3)



        wrap_format = workbook.add_format({'text_wrap': True, 'valign': 'top', 'border': 1})
        wrap_format2 = workbook.add_format({'text_wrap': True, 'valign': 'top', 'border': 1, 'bg_color': '#B7D8A8'})

        totals = [0 for _ in range(len(headers)-2)]

        for row in range(len(lines)):
            old_total = lines[row]['l5b_new'] + lines[row]['l5b_old']
            exp_total = lines[row]['total_l5b'] + lines[row]['l5b_old_real']
            percent = round((old_total / exp_total) * 100, 2) if exp_total else 0

            totals[0] += exp_total
            totals[1] += lines[row]["total_l5b"]
            totals[2] += lines[row]["l5b_old_real"]
            totals[3] += old_total
            totals[4] += lines[row]["l5b_new"]
            totals[5] += lines[row]["l5b_old"]

            worksheet.write(row+3, 0, (lines[row]["origin_name"]), wrap_format)
            worksheet.write(row+3, 1, (exp_total), wrap_format)
            worksheet.write(row+3, 2, (lines[row]["total_l5b"]), wrap_format)
            worksheet.write(row+3, 3, (lines[row]["l5b_old_real"]), wrap_format)
            worksheet.write(row+3, 4, (old_total), wrap_format)
            worksheet.write(row+3, 5, (lines[row]["l5b_new"]), wrap_format)
            worksheet.write(row+3, 6, (lines[row]["l5b_old"]), wrap_format)
            worksheet.write(row+3, 7, f"{percent} %", wrap_format)

        worksheet.write(len(lines)+3, 0, f"Tổng", wrap_format2)
        worksheet.write(len(lines)+3, 1, totals[0], wrap_format2)
        worksheet.write(len(lines)+3, 2, totals[1], wrap_format2)
        worksheet.write(len(lines)+3, 3, totals[2], wrap_format2)
        worksheet.write(len(lines)+3, 4, totals[3], wrap_format2)
        worksheet.write(len(lines)+3, 5, totals[4], wrap_format2)
        worksheet.write(len(lines)+3, 6, totals[5], wrap_format2)
        percent = round((totals[3] / totals[0]) * 100 if totals[0] > 0 else 0)
        worksheet.write(len(lines)+3, 7, f"{percent} %", wrap_format2)


        workbook.close()
        output.seek(0)

        self.th_report_file = base64.b64encode(output.read())
        self.th_file_name = f"Báo cáo tiến độ tuần {self.th_start_date} - {self.th_deadline}.xlsx"

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

