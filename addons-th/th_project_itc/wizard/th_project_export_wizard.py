# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime, date
from dateutil.relativedelta import relativedelta
from odoo.addons.resource.models.resource import float_to_time
from decimal import Decimal, ROUND_HALF_UP

class ThProjectExportWizard(models.TransientModel):
    _name = 'report.th.project.export.wizard'
    _description = 'Xuất file báo cáo task'
    _inherit = 'report.report_xlsx.abstract'

    th_project_id = fields.Many2one("th.project.project", "Tên dự án")
    th_export_type = fields.Selection(selection=[('team', 'Đội'), ('user', 'Nhân viên')], string="Loại", default="team")
    th_user_id = fields.Many2one("res.users", "Nhân viên", domain=lambda self: [('id', 'in', self.env.ref("th_project_itc.th_group_project_user").users.ids)])
    th_date_from = fields.Date("Từ ngày", default=lambda self: fields.Datetime.today().replace(day=1))
    th_date_to = fields.Date("Đến ngày", default=lambda self: fields.Datetime.today().replace(day=1)+relativedelta(months=1, days=-1))
    th_project_team_id = fields.Many2one(comodel_name="th.project.team", string=" Đội")
    th_task_stage_ids = fields.Many2many(comodel_name="th.project.task.type", string="Giai đoạn", domain="[('user_id', '=', False)]")
    th_number_working_day = fields.Integer(string="Số ngày làm việc")

    @api.onchange('th_export_type')
    def onchange_th_export_type(self):
        if self.th_export_type and self.th_export_type == 'team':
            self.th_user_id = False
        if self.th_export_type and self.th_export_type == 'user':
            self.th_project_team_id = False

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_to and rec.th_date_from and rec.th_date_to < rec.th_date_from:
                raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu.")
            if not rec.th_date_from or not rec.th_date_to:
                raise ValidationError("Vui lòng điền vào cả hai trường 'Từ ngày' và 'Đến ngày'.")

    def th_action_task_analysis(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_project_itc.th_action_project_task_user_report")
        view_pivot = self.env.ref('th_project_itc.th_view_project_task_pivot').id
        domain_task = []
        if self.th_project_team_id:
            domain_task = ['|', ("user_ids", "in", self.th_project_team_id.th_member_ids.ids),("user_ids", "=", False)]
            if self.th_project_team_id.th_team_type == 'qc':
                action = self.env["ir.actions.actions"]._for_xml_id("th_project_itc.th_action_project_task_user_test_report")
                view_pivot = self.env.ref('th_project_itc.th_view_project_task_pivot_user_test').id
                domain_task = ['|', ("th_user_test_ids", "in", self.th_project_team_id.th_member_ids.ids), ("th_user_test_ids", "=", False)]
        if self.th_project_id:
            domain_task.append(('project_id', 'in', self.th_project_id.ids))

        action['view_id'] = view_pivot,
        action['domain'] = ('id', 'in', self.env['th.project.task'].search(domain_task).ids),
        return action

    def action_export_member_task(self):
        data = {
            "th_project_team_id": self.th_project_team_id,
            "date_from": self.th_date_from,
            "date_to": self.th_date_to
        }
        action = self.sudo().env.ref('th_project_itc.th_project_tasks_report_xlsx')
        action['name'] = "Báo cáo nhiệm vụ của đội %s" %(self.th_project_team_id.name)
        if self.th_export_type == 'user':
            action['name'] = "Báo cáo nhiệm vụ của nhân viên %s" %(self.th_user_id.name)
        return action.report_action(self, data=data)

    def generate_xlsx_report(self, workbook, data, project_export):
        task_report = workbook.add_worksheet('Báo cáo nhiệm vụ')
        header_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True, 'border': 1})
        header_format.set_text_wrap()
        title_format = workbook.add_format(
            {'bold': True, 'font_name': 'Times New Roman', 'font_size': 12, 'align': 'center', 'valign': 'vcenter',
             'text_wrap': True})
        normal_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': '@', 'right': 1, 'bottom': 3, 'text_wrap': True})
        date_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'dd/mm/yyyy', 'right': 1,
             'bottom': 3})
        format2 = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'align': 'center', 'valign': 'vcenter', 'right': 1, 'bottom': 3})

        # Generate header
        task_report.merge_range("A1:L1", f"Báo cáo nhiệm vụ của {f'đội {project_export.th_project_team_id.name}' if project_export.th_export_type == 'team' else project_export.th_user_id.name}", title_format)
        task_report.merge_range\
            ("A2:L2", f"{project_export.th_date_from.strftime('%d/%m/%Y')} đến {project_export.th_date_to.strftime('%d/%m/%Y')}",
             title_format)
        task_report.merge_range("A3:L3", "Số ngày làm việc: " f"{project_export.th_number_working_day}", title_format)
        task_report.write(4, 0, 'STT', header_format)
        task_report.write(4, 1, 'Người được phân công', header_format)
        task_report.write(4, 2, 'Dự án', header_format)
        task_report.write(4, 3, 'Tag nhiệm vụ', header_format)
        task_report.write(4, 4, 'Tên nhiệm vụ', header_format)
        task_report.write(4, 5, 'Viết task', header_format)
        task_report.write(4, 6, 'Thực hiện', header_format)
        task_report.write(4, 7, 'Bug', header_format)
        task_report.write(4, 8, 'Đánh giá', header_format)
        task_report.write(4, 9, 'Deadline', header_format)
        task_report.write(4, 10, 'Ngày hoàn thành thực tế', header_format)
        task_report.write(4, 11, 'Thời gian thực hiện', header_format)
        task_report.write(4, 12, "Độ khó", header_format)

        # Generate data online
        time_format = workbook.add_format(
            {'font_name': 'Times New Roman', 'font_size': 11, 'num_format': 'hh:mm', 'right': 1, 'bottom': 3})
        def _get_values_row(stt, partner, project, task):
            th_execution_time = task.th_execution_time if task.th_execution_time else sum(
                task.th_timesheet_task_ids.filtered(lambda time: time.th_user_id.id == partner.id).mapped('th_time_spent'))
            th_date_deadline_evaluate = ''
            th_date_deadline = self.env['th.date.deadline'].search([("th_project_task_id", "=", task.id)]).mapped('th_deadline_end')
            if th_date_deadline:
                th_date_deadline_last = max(th_date_deadline)
                th_date_deadline_id = self.env['th.date.deadline'].search([("th_deadline_end", "=", th_date_deadline_last),
                                                                           ("th_project_task_id", "=", task.id)],limit=1)
                th_date_deadline_evaluate = th_date_deadline_id.get_th_evaluate_type_value()
            else:
                th_date_deadline_last = False
            task_report.write(start_row_rq, 0, stt, normal_format)
            task_report.write(start_row_rq, 1, partner.name, normal_format)
            task_report.write(start_row_rq, 2, project.name if project.name else '', normal_format)
            task_report.write(start_row_rq, 3, ', '.join(task.mapped('tag_ids').mapped('name')) if task.tag_ids else '', normal_format)
            task_report.write(start_row_rq, 4, task.name if task.name else '', normal_format)
            task_report.write(start_row_rq, 5, 'x' if task.create_uid.id == partner.id and not task.th_is_bug else '', normal_format)
            task_report.write(start_row_rq, 6, (
                'x' if partner.id in task.user_ids.ids else '') if project_export.th_project_team_id.th_team_type != 'qc' else (
                'x' if partner.id in task.th_user_test_ids.ids or partner.id in task.user_ids.ids else ''), normal_format)
            task_report.write(start_row_rq, 7, 'x' if task.th_is_bug else '', normal_format)
            task_report.write(start_row_rq, 8, th_date_deadline_evaluate if th_date_deadline_evaluate else '', normal_format)
            task_report.write(start_row_rq, 9, th_date_deadline_last if th_date_deadline_last else '', date_format)
            task_report.write(start_row_rq, 10, (
                task.th_date_complete_program if task.th_date_complete_program else '') if project_export.th_project_team_id.th_team_type != 'qc' else (
                task.th_date_complete_test if task.th_date_complete_test else ''), date_format)
            task_report.write(start_row_rq, 11, float(th_execution_time) if th_execution_time else '',
                              normal_format)
            task_report.write(start_row_rq, 12, task.th_difficulty_id.name if task.th_difficulty_id else '', normal_format)

        domain = []
        team_member_ids = project_export.th_project_team_id.th_manager_id
        team_member_ids |= project_export.th_project_team_id.th_member_ids

        if project_export.th_export_type == 'team':
            # Lọc theo ngày hoàn thành lập trình
            if project_export and project_export.th_project_team_id.th_team_type == 'qc':
                domain = ['|', '&', '&', '&',('th_date_program', '>=', project_export.th_date_from),
                          ('th_date_program', '<=', project_export.th_date_to),
                          ('th_date_complete_program', '>=', project_export.th_date_from),
                          ('th_date_complete_program', '<=', project_export.th_date_to),
                          '&', '&', '&',('th_date_test', '>=', project_export.th_date_from),
                          ('th_date_test', '<=', project_export.th_date_to),
                          ('th_date_complete_test', '>=', project_export.th_date_from),
                          ('th_date_complete_test', '<=', project_export.th_date_to),
                          '|', ('create_uid', 'in', team_member_ids.ids), ('th_user_test_ids', 'in', team_member_ids.ids)]
            else:
                domain = [('th_date_complete_program', '>=', project_export.th_date_from),
                          ('th_date_complete_program', '<=', project_export.th_date_to),
                          ('user_ids', 'in', team_member_ids.ids)]
        else:
            team_member_ids = project_export.th_user_id
            team_user = self.env['th.project.team'].sudo().search([]).filtered(lambda team: team.th_manager_id.id == project_export.th_user_id.id
                                                                                            or project_export.th_user_id.id in team.th_member_ids.ids)
            # Lọc theo ngày hoàn thành lập trình
            if any(team_user.filtered(lambda team: team.th_team_type == 'qc')) and any(team_user.filtered(lambda team: team.th_team_type != 'qc')):
                domain = ['&', '&', '&',('th_date_complete_program', '>=', project_export.th_date_from),
                          ('th_date_complete_program', '<=', project_export.th_date_to),
                          '&', '&', '&',('th_date_test', '>=', project_export.th_date_from),
                          ('th_date_test', '<=', project_export.th_date_to),
                          ('th_date_complete_test', '>=', project_export.th_date_from),
                          ('th_date_complete_test', '<=', project_export.th_date_to),
                          '|', '|', ('create_uid', 'in', project_export.th_user_id.ids),
                          ('user_ids', 'in', project_export.th_user_id.ids),
                          ('th_user_test_ids', 'in', project_export.th_user_id.ids)]
            elif any(team_user.filtered(lambda team: team.th_team_type == 'qc')):
                domain = [('th_date_test', '>=', project_export.th_date_from), ('th_date_test', '<=', project_export.th_date_to),
                          ('th_date_complete_test', '>=', project_export.th_date_from), ('th_date_complete_test', '<=', project_export.th_date_to),
                          '|', ('create_uid', 'in', project_export.th_user_id.ids), ('th_user_test_ids', 'in', project_export.th_user_id.ids)]
            else:
                domain = [('th_date_complete_program', '>=', project_export.th_date_from),
                          ('th_date_complete_program', '<=', project_export.th_date_to),
                          ('user_ids', 'in', project_export.th_user_id.ids)]
        # domain.append(('stage_id', 'in', project_export.th_task_stage_ids.ids))
        th_project_task_ids = self.env['th.project.task'].search(domain)
        start_row_rq = 5
        stt = 1
        for rec in team_member_ids:
            row_user = start_row_rq
            task_number = 0
            create_task_number = 0
            program_task_number = 0
            bug_task_number = 0
            task_exported = []
            for proj in th_project_task_ids.mapped('project_id'):
                task_user_project = self.env['th.project.task']
                if project_export.th_project_team_id.th_team_type == 'qc':
                    task_user_project |= th_project_task_ids.filtered(lambda task: task.project_id.id == proj.id and (rec.id in task.th_user_test_ids.ids or rec.id == task.create_uid.id))
                else:
                    task_user_project |= th_project_task_ids.filtered(lambda task: task.project_id.id == proj.id and (rec.id in task.user_ids.ids))
                if project_export.th_user_id:
                    task_user_project = th_project_task_ids.filtered(lambda task: task.project_id.id == proj.id)
                parent_task = task_user_project.filtered(lambda task: not task.parent_id)
                if task_exported:
                    not_export_task = list(set(task_user_project.ids) - set(task_exported))
                    task_user_project = self.env['th.project.task'].search([('id', 'in', not_export_task)])
                for task in parent_task:
                    if not task_number and project_export.th_export_type == 'team':
                        start_row_rq += 1
                    _get_values_row(stt, rec, proj, task)
                    start_row_rq += 1
                    stt += 1
                    if task.create_uid.id == rec.id and not task.th_is_bug:
                        create_task_number += 1
                    if rec.id in task.user_ids.ids or rec.id in task.th_user_test_ids.ids:
                        program_task_number += 1
                    if task.th_is_bug:
                        bug_task_number += 1
                    task_number += 1
                    task_user_project -= task
                    task_exported.append(task.id)
                    if task.child_ids:
                        for task_child in self.env['th.project.task'].search(domain + [('parent_id', '=', task.id),('id', 'not in', task_exported)])\
                                .filtered(lambda task: rec.id in task.user_ids.ids or rec.id in task.create_uid.ids):
                            _get_values_row(stt, rec, proj, task_child)
                            start_row_rq += 1
                            stt += 1
                            if task_child.create_uid.id == rec.id and not task_child.th_is_bug:
                                create_task_number += 1
                            if rec.id in task_child.user_ids.ids or rec.id in task_child.th_user_test_ids.ids:
                                program_task_number += 1
                            if task_child.th_is_bug:
                                bug_task_number += 1
                            task_number += 1
                            task_user_project -= task_child
                            task_exported.append(task_child.id)
                for task_other in task_user_project:
                    if not task_number and project_export.th_export_type == 'team':
                        start_row_rq += 1
                    _get_values_row(stt, rec, proj, task_other)
                    start_row_rq += 1
                    stt += 1
                    if task_other.create_uid.id == rec.id and not task_other.th_is_bug:
                        create_task_number += 1
                    if rec.id in task_other.user_ids.ids or rec.id in task_other.th_user_test_ids.ids:
                        program_task_number += 1
                    if task_other.th_is_bug:
                        bug_task_number += 1
                    task_number += 1
                    task_exported.append(task_other.id)
                    for task_child in self.env['th.project.task'].search(
                            domain + [('parent_id', '=', task_other.id),('id', 'not in', task_exported)])\
                            .filtered(lambda task: rec.id in task.user_ids.ids or rec.id in task.create_uid.ids):
                        _get_values_row(stt, rec, proj, task_child)
                        start_row_rq += 1
                        stt += 1
                        if task_child.create_uid.id == rec.id and not task_child.th_is_bug:
                            create_task_number += 1
                        if rec.id in task_child.user_ids.ids or rec.id in task_child.th_user_test_ids.ids:
                            program_task_number += 1
                        if task_child.th_is_bug:
                            bug_task_number += 1
                        task_number += 1
                        task_user_project -= task_child
                        task_exported.append(task_child.id)
            if task_number:
                if project_export.th_export_type == 'team':
                    task_report.write(row_user, 0, '', normal_format)
                    task_report.write(row_user, 1, rec.name, normal_format)
                    for i in range(2,13):
                        task_report.write(row_user, i, '', normal_format)

                task_report.write(start_row_rq, 0, 'Tổng', header_format)
                task_report.write(start_row_rq, 1, '', header_format)
                task_report.write(start_row_rq, 2, '', header_format)
                task_report.write(start_row_rq, 3, '', header_format)
                task_report.write(start_row_rq, 4, task_number if task_number else '', header_format)
                task_report.write(start_row_rq, 5, create_task_number if create_task_number else 0, header_format)
                task_report.write(start_row_rq, 6, program_task_number if program_task_number else 0, header_format)
                task_report.write(start_row_rq, 7, bug_task_number if bug_task_number else 0, header_format)
                task_report.write(start_row_rq, 8, '', header_format)
                task_report.write(start_row_rq, 9, '', header_format)
                task_report.write(start_row_rq, 10, '', header_format)
                task_report.write(start_row_rq, 11, '', header_format)
                task_report.write(start_row_rq, 12, '', header_format)
                start_row_rq += 1
                if project_export.th_export_type == 'team':
                    for row in range(row_user+1, start_row_rq-1):
                        task_report.set_row(row, None, None, {'level': 1, 'hidden': True})

        # Format Excel
        task_report.set_column("A:A", 5)
        task_report.set_column("B:B", 20, None, {'hidden': project_export.th_export_type == 'user'})
        task_report.set_column("C:C", 20)
        task_report.set_column("D:D", 15)
        task_report.set_column("E:E", 50)
        task_report.set_column("F:F", 0 if project_export.th_project_team_id.th_team_type == 'dev' else 10)
        task_report.set_column("G:G", 10)
        task_report.set_column("H:H", 10)
        task_report.set_column("I:I", 11)
        task_report.set_column("J:J", 15)
        task_report.set_column("K:K", 12)
        task_report.set_column("L:L", 10)
        task_report.set_column("M:M", 10)



