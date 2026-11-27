# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict
from odoo import api, fields, models
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime, date
from dateutil.relativedelta import relativedelta
from odoo.addons.resource.models.resource import float_to_time
from decimal import Decimal, ROUND_HALF_UP

class ThProjectExportWizard(models.TransientModel):
    _name = 'report.th.testcase.report'
    _description = 'Xuất file báo cáo testcase'
    _inherit = 'report.report_xlsx.abstract'

    th_project_ids = fields.Many2many("th.project.project", string="Tên dự án", relation='th_project_testcase_ref')
    th_date_from = fields.Date("Từ ngày", default=lambda self: fields.Datetime.today().replace(day=1))
    th_date_to = fields.Date("Đến ngày", default=lambda self: fields.Datetime.today().replace(day=1)+relativedelta(months=1, days=-1))
    th_user_id = fields.Many2one("res.users", "Nhân viên", domain=lambda self: [('id', 'in', self.env.ref("th_project_itc.th_group_project_user").users.ids)])
    th_export_type = fields.Selection(selection=[('team', 'Đội'), ('user', 'Nhân viên')], string="Loại", default="team")
    th_project_team_id = fields.Many2one(comodel_name="th.project.team", string=" Đội")

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_to and rec.th_date_from and rec.th_date_to < rec.th_date_from:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_from or not rec.th_date_to:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    def action_export_report_testcase(self):
        data = {
            "th_project_team_id": self.th_project_team_id,
            "th_project_ids": self.th_project_ids.ids,
            "date_from": self.th_date_from,
            "date_to": self.th_date_to
        }
        action = self.sudo().env.ref('th_project_itc.th_testcase_report_user_xlsx')
        action['name'] = "Báo cáo testcase của dự án %s" % (', '.join(self.th_project_ids.mapped('name')))
        # if self.th_export_type == 'user':
        #     action['name'] = "Báo cáo nhiệm vụ của nhân viên %s" %(self.th_user_id.name)
        return action.report_action(self, data=data)

    def generate_xlsx_report(self, workbook, data, project_export):
        task_report = workbook.add_worksheet('Báo cáo kiểm định')
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        header_format.set_text_wrap()
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter','text_wrap': True, 'border': 1})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3,'text_wrap': True, 'border': 1})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy', 'right': 1, 'bottom': 3})
        format2 = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter', 'right': 1, 'bottom': 3})

        # Tiêu đề trong excel
        task_report.write("A1", "Loại", header_format)
        task_report.write("B1", "Cá nhân", header_format)
        task_report.write("A2", "Nhân viên:", header_format)
        task_report.write("B2", project_export.th_user_id.name, header_format)
        task_report.write("A3", "Dự án:", header_format)
        task_report.write("B3", ', '.join(project_export.th_project_ids.mapped('name')), header_format)
        task_report.write("A4", "Thời gian:", header_format)
        task_report.write("B4", f"{project_export.th_date_from} - {project_export.th_date_to}", header_format)
        task_report.merge_range("C6:H6", "BÁO CÁO KIỂM ĐỊNH", title_format)

        # Tiêu đề bảng
        headers = ["STT", "Dự án", "Tên task", "Số lượng testcase", "Số lượng pass", "Số lượng fail"]
        task_report.set_column("A:A", 20)
        task_report.set_column("B:B", 25)
        task_report.set_column("C:C", 10)
        task_report.set_column("D:D", 20)
        task_report.set_column("E:E", 30)
        task_report.set_column("F:H", 20)

        for col, header in enumerate(headers):
            task_report.write(6, col+2, header, header_format)

        # Dữ liệu bảng
        row = 7
        stt = 1

        def _get_values_row(stt, partner, project, task):
            testcases = self.env['th.testcase'].search([('th_project_task_id', '=', task.id)]).sudo()

            # Đếm tổng số lượng test case (phân biệt pass, fail)
            total_testcase = len(testcases)
            passed_testcase = len(testcases.filtered(lambda tc: tc.stage == 'passed'))
            failed_testcase = len(testcases.filtered(lambda tc: tc.stage == 'failed'))

            # Ghi dữ liệu vào file
            task_report.write(row, 2, stt, normal_format)
            task_report.write(row, 3, project.name if project.name else '', normal_format)
            task_report.write(row, 4, task.name if task.name else '', normal_format)
            task_report.write(row, 5, total_testcase, normal_format)
            task_report.write(row, 6, passed_testcase, normal_format)
            task_report.write(row, 7, failed_testcase, normal_format)

        domain = []
        team_member_ids = project_export.th_project_team_id.th_manager_id
        team_member_ids |= project_export.th_project_team_id.th_member_ids
        if project_export.th_export_type == 'team':
            task_report.write("B1", "Đội", header_format)
            task_report.write("A2", "Đội:", header_format)
            task_report.write("B2", project_export.th_project_team_id.name, header_format)
            if project_export and project_export.th_project_team_id.th_team_type == 'qc':
                domain = [('th_date_test', '>=', project_export.th_date_from),
                          ('th_date_test', '<=', project_export.th_date_to),
                          ('th_date_complete_test', '>=', project_export.th_date_from),
                          ('th_date_complete_test', '<=', project_export.th_date_to),
                          ('th_user_test_ids', 'in', team_member_ids.ids),
                          ('th_testcase_ids', '!=', False)]
        else:
            task_report.write("B1", "Cá nhân", header_format)
            task_report.write("A2", "Nhân viên:", header_format)
            task_report.write("B2", project_export.th_user_id.name, header_format)
            team_member_ids = project_export.th_user_id
            team_user = self.env['th.project.team'].sudo().search([]).filtered(
                lambda team: team.th_manager_id.id == project_export.th_user_id.id
                             or project_export.th_user_id.id in team.th_member_ids.ids)
            if any(team_user.filtered(lambda team: team.th_team_type == 'qc')) and any(
                    team_user.filtered(lambda team: team.th_team_type != 'qc')):
                domain = ['|', '&', '&', '&', ('th_date_program', '>=', project_export.th_date_from),
                      ('th_date_program', '<=', project_export.th_date_to),
                      ('th_date_complete_program', '>=', project_export.th_date_from),
                      ('th_date_complete_program', '<=', project_export.th_date_to),
                      '&', '&', '&', ('th_date_test', '>=', project_export.th_date_from),
                      ('th_date_test', '<=', project_export.th_date_to),
                      ('th_date_complete_test', '>=', project_export.th_date_from),
                      ('th_date_complete_test', '<=', project_export.th_date_to),
                      '|', '|', ('create_uid', 'in', project_export.th_user_id.ids),
                      ('user_ids', 'in', project_export.th_user_id.ids),
                      ('th_user_test_ids', 'in', project_export.th_user_id.ids)]
        # domain.append(('stage_id', 'in', project_export.th_task_stage_ids.ids))
        th_project_task_ids = self.env['th.project.task'].search(domain)
        for rec in team_member_ids:
            row_user = row
            task_exported = set()
            total_testcase = 0
            passed_testcase = 0
            failed_testcase = 0

            task_user_project = th_project_task_ids.filtered(lambda t: rec.id in (t.user_ids.ids + t.th_user_test_ids.ids)
                                                                and t.th_date_test
                                                                and project_export.th_date_from <= t.th_date_test <= project_export.th_date_to)

            if not task_user_project:
                continue

            projects = task_user_project.mapped('project_id')
            for proj in projects:
                project_tasks = task_user_project.filtered(lambda t: t.project_id.id == proj.id)
                parent_tasks = project_tasks.filtered(lambda t: not t.parent_id)
                child_tasks = project_tasks - parent_tasks
                task_to_export = parent_tasks | child_tasks.filtered(lambda t: t.id not in task_exported)

                for task in task_to_export:
                    _get_values_row(stt, rec, proj, task)
                    row += 1
                    stt += 1
                    task_exported.add(task.id)

            if task_user_project:
                testcase_summary = self.env['th.testcase'].read_group(
                    [('create_date', '>=', project_export.th_date_from),
                     ('create_date', '<=', project_export.th_date_to),
                     ('th_project_task_id', 'in', task_user_project.ids)],
                    ['stage'],
                    ['stage']
                )

                stage_count = defaultdict(int)
                for record in testcase_summary:
                    stage_count[record['stage']] = record['stage_count']

                total_testcase = sum(stage_count.values())
                passed_testcase = stage_count['passed']
                failed_testcase = stage_count['failed']

            # Tổng kết theo từng nhân viên
            task_report.merge_range(f"C{row + 1}:E{row + 1}", f"Tổng: {rec.name}", header_format)
            task_report.write(row, 5, total_testcase, header_format)
            task_report.write(row, 6, passed_testcase, header_format)
            task_report.write(row, 7, failed_testcase, header_format)
            row += 2

        task_report.merge_range(f"C{row+1}:E{row+1}", "Tổng tất cả", header_format)
        task_report.write(row, 5, f"=SUMIF(C7:C{row - 1}, \"Tổng:*\", F7:F{row - 1})", header_format)
        task_report.write(row, 6, f"=SUMIF(C7:C{row - 1}, \"Tổng:*\", G7:G{row - 1})", header_format)
        task_report.write(row, 7, f"=SUMIF(C7:C{row - 1}, \"Tổng:*\", H7:H{row - 1})", header_format)


