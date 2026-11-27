# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models
import io
from odoo.exceptions import ValidationError
import base64
from datetime import datetime
from odoo.tools import html2plaintext
from odoo.tools.misc import xlsxwriter


class ThTestcaseReportWizard(models.TransientModel):
    _name = 'report.th.testcase.report.detail'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Xuất Báo Cáo Chi Tiết Testcase'

    th_export_type = fields.Selection([
        ('team', 'Đội'),
        ('user', 'Nhân viên')
    ], string="Loại báo cáo", required=True, default='team')

    th_project_ids = fields.Many2many("th.project.project", string="Tên dự án")
    th_project_team_id = fields.Many2one("th.project.team", string="Chọn Đội")
    th_user_id = fields.Many2one("res.users", "Nhân viên", domain=lambda self: [
        ('id', 'in', self.env.ref("th_project_itc.th_group_project_user").users.ids)])
    th_date_from = fields.Date("Từ ngày", default=lambda self: fields.Datetime.today().replace(day=1))
    th_date_to = fields.Date("Đến ngày", default=lambda self: fields.Datetime.today().replace(day=1) + relativedelta(months=1, days=-1))

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_to and rec.th_date_from and rec.th_date_to < rec.th_date_from:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_from or not rec.th_date_to:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    def action_export_report_detail(self):
        data = {
            "th_export_type": self.th_export_type,
            "th_project_team_id": self.th_project_team_id,
            "th_project_ids": self.th_project_ids.ids if self.th_project_ids else [],
            "th_user_id": self.th_user_id.id if self.th_user_id else None,
            "th_date_from": self.th_date_from.strftime('%Y-%m-%d'),
            "th_date_to": self.th_date_to.strftime('%Y-%m-%d')
        }
        action = self.sudo().env.ref('th_project_itc.th_testcase_report_detail_xlsx_action')

        return action.report_action(self, data=data)

    def generate_xlsx_report(self, workbook, data, testcase):
        sheet = workbook.add_worksheet("Báo cáo kiểm định chi tiết")

        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter', 'bg_color': '#4472C4', 'color': 'white', 'border': 1})
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1})
        normal_format = workbook.add_format({'border': 1})
        total_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1})

        sheet.merge_range("A1:K1",f"Báo cáo nhiệm vụ {testcase.th_project_team_id.name if testcase.th_export_type == 'team' else testcase.th_user_id.name}", title_format)
        sheet.merge_range("A2:K2", f"{testcase.th_date_from} đến {testcase.th_date_to}", title_format)

        headers = ["ID", "Người thực hiện", "Mô tả kiểm tra", "Các bước thực hiện", "Kết quả mong đợi",
                   "Kết quả thực tế (Lần 1)", "Kết quả thực tế (Lần 2)", "Kết quả thực tế (Lần 3)", "Dữ liệu kiểm tra",
                   "Trạng thái", "Task gốc"]
        sheet.set_column(0, len(headers) - 1, 20)
        sheet.set_column("C:C", 30)

        for col, header in enumerate(headers):
            sheet.write(3, col, header, header_format)
        row = 4

        domain = [('create_date', '>=', data.get('th_date_from')), ('create_date', '<=', data.get('th_date_to'))]
        if testcase.th_export_type == 'team':
            if testcase.th_project_team_id.th_team_type == 'qc':
                team_member_ids = testcase.th_project_team_id.th_member_ids
                domain += [('th_user_test_id', 'in', team_member_ids.ids)]
        else:
            domain += [('th_user_test_id', 'in', [testcase.th_user_id.id])]

        testcases = self.env['th.testcase'].search(domain)

        testcase_data = defaultdict(list)
        for case in testcases:
            if case.th_user_test_id:
                user_name = ', '.join(case.th_user_test_id.mapped('name'))
            else:
                user_name = "Không xác định"
            testcase_data[user_name].append(case)

        for user, cases in testcase_data.items():
            start_row = row
            sheet.merge_range(row, 1, row, 9, user, normal_format)
            row += 1

            for case in cases:
                sheet.write(row, 0, case.name, normal_format)
                sheet.write(row, 1, user, normal_format)
                sheet.write(row, 2, html2plaintext(case.th_description) or "", normal_format)
                sheet.write(row, 3, case.th_steps or "", normal_format)
                sheet.write(row, 4, case.th_expect_result or "", normal_format)
                sheet.write(row, 5, case.th_result_1 or "", normal_format)
                sheet.write(row, 6, case.th_result_2 or "", normal_format)
                sheet.write(row, 7, case.th_result_3 or "", normal_format)
                sheet.write(row, 8, case.th_test_data or "", normal_format)
                sheet.write(row, 9, case.stage, normal_format)
                sheet.write(row, 10, case.th_project_task_id.name or "", normal_format)
                sheet.set_row(row, None, None, {'level': 1, 'hidden': True})
                row += 1

            sheet.write(row, 0, "Tổng", total_format)
            sheet.merge_range(row, 1, row, 10, len(cases), total_format)
            row += 1

        sheet.merge_range(row, 0, row, 10, f"Tổng tất cả testcase: {len(testcases)}", title_format)

        sheet.outline_settings(True, True, False, True)