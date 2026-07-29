from datetime import datetime

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ThChannelProgramWizard(models.TransientModel):
    _name = "report.th.channel.program"
    _description = "Xuất báo cáo dự án theo kênh triển khai theo chương trình"
    _inherit = 'report.report_xlsx.abstract'

    th_mkt_project_id = fields.Many2one(comodel_name="th.mkt.project", string="Dự án", required=True)
    th_mkt_channel_ids = fields.Many2many(
        related='th_mkt_project_id.th_mkt_channel_ids',
        string="Các kênh triển khai",
        readonly=True,
    )
    th_university_id = fields.Many2one(comodel_name="th.origin", string="Chương trình", required=True)
    th_date_from = fields.Date("Từ ngày", default=lambda self: fields.Date.today().replace(day=1))
    th_date_to = fields.Date("Đến ngày", default=lambda self: fields.Date.today().replace(day=1) + relativedelta(months=1, days=-1))

    @api.constrains("th_date_from", "th_date_to")
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_from and rec.th_date_to:
                if rec.th_date_to < rec.th_date_from:
                    raise ValidationError("Ngày kết thúc không thể nhỏ hơn ngày bắt đầu!")
            else:
                raise ValidationError("Không được để trống ngày bắt đầu/ ngày kết thúc!")

    def action_export_report_channel_program(self):
        data = {
            "th_mkt_project_id": self.th_mkt_project_id.id,
            "th_mkt_channel_ids": self.th_mkt_channel_ids.mapped("id") if self.th_mkt_channel_ids else [],
            "th_university_id": self.th_university_id.id,
            "th_university_name": self.th_university_id.name.upper() if self.th_university_id.name else "",
            "th_date_from": self.th_date_from.strftime('%Y-%m-%d'),
            "th_date_to": self.th_date_to.strftime('%Y-%m-%d'),
        }
        action = self.sudo().env.ref('th_mkt.th_channel_program_xlsx_action')
        return action.report_action(self, data=data)
    
    def _get_l5b_stage_ids(self):
        return [
            self.env.ref('th_crm.th_stage_lead8').id,
            self.env.ref('th_crm.th_stage_lead9').id,
            self.env.ref('th_crm.th_stage_lead10').id,
            self.env.ref('th_crm.th_stage_lead11').id,
            self.env.ref('th_crm.th_stage_lead12').id,
            self.env.ref('th_crm.th_stage_lead13').id,
        ]

    def _get_project_program_crm_scope(self, project_id, university_id):
        project_tasks = self.env["th.mkt.project.task"].search([
            ("th_mkt_project_id", "=", project_id),
            ("th_origin_id", "=", university_id),
        ])
        return {
            "task_ids": project_tasks.ids,
            "user_ids": project_tasks.mapped("th_user_ids").ids,
            "origin_ids": project_tasks.mapped("th_origin_id").ids,
        }

    def _build_program_lead_domain(self, scope, channel_id, th_date_from, th_date_to, stage_name=None, l5b_mode=None):
        l5b_stage_ids = self._get_l5b_stage_ids()
        l0_stage_id = self.env.ref('th_crm.th_stage_lead1').id
        l2_stage_id = self.env.ref('th_crm.th_stage_lead3').id
        
        if not scope["task_ids"]:
            return [("id", "=", 0)]

        domain = [
            ("th_channel_id", "=", channel_id),
            ("th_is_a_duplicate_opportunity", "=", False),
        ]

        if scope["user_ids"]:
            domain.append(("user_id", "in", scope["user_ids"]))
        if scope["origin_ids"]:
            domain.append(("th_origin_id", "in", scope["origin_ids"]))

        if stage_name == 'L0' :
                domain.extend([
                    ('stage_id', '=', l0_stage_id),
                    ("th_registration_date", ">=", th_date_from),
                    ("th_registration_date", "<=", th_date_to),
                ])

        if stage_name == 'L2' :
                domain.extend([
                    ('stage_id', '=', l2_stage_id),
                    ("th_registration_date", ">=", th_date_from),
                    ("th_registration_date", "<=", th_date_to),
                ])

        if l5b_mode == "new":
            domain.extend([
                ('stage_id', 'in', l5b_stage_ids),
                ("th_l5b_aof_date_getfly", ">=", th_date_from),
                ("th_l5b_aof_date_getfly", "<=", th_date_to),
                ("th_registration_date", ">=", th_date_from),
                ("th_registration_date", "<=", th_date_to),
            ])
        elif l5b_mode == "cum":
            domain.extend([
                ('stage_id', 'in', l5b_stage_ids),
                ("th_l5b_aof_date_getfly", ">=", th_date_from),
                ("th_l5b_aof_date_getfly", "<=", th_date_to),
                ("th_registration_date", "<", th_date_from),
            ])
        return domain

    def generate_xlsx_report(self, workbook, data, testcase):
        sheet = workbook.add_worksheet("Báo cáo dự án theo kênh triển khai theo chương trình")

        title_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#7BFFFF',
            'border': 1,
        })
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
        })
        actual_headers_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#CFDAF7',
        })
        actual_items_format = workbook.add_format({
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#CFDAF7',
        })
        normal_format = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        total_format = workbook.add_format({'align': 'center', 'border': 1, 'bg_color': '#FBF2CE'})

        sheet.merge_range("A1:S1", f"MẪU BÁO CÁO THEO KÊNH TRIỂN KHAI THEO CHƯƠNG TRÌNH {data.get('th_university_name')}", title_format)
        sheet.merge_range("A2:A3", "KÊNH TRIỂN KHAI", header_format)
        sheet.merge_range("B2:G2", "KẾ HOẠCH TRIỂN KHAI", header_format)
        sheet.merge_range("H2:M2", "THỰC ĐẠT KẾ HOẠCH", actual_headers_format)
        sheet.merge_range("N2:S2", "TIẾN ĐỘ THỰC HIỆN", header_format)

        plan_headers = ["L0", "L2", "L5B MỚI", "L5B LŨY KẾ", "L5B TỔNG", "NGÂN SÁCH"]
        actual_headers = ["L0", "L2", "L5B MỚI", "L5B LŨY KẾ", "L5B TỔNG", "CHI PHÍ"]
        progress_headers = ["L0", "L2", "L5B MỚI", "L5B LŨY KẾ", "L5B TỔNG", "% NGÂN SÁCH ĐÃ CHI TIÊU"]

        col = 1
        for header in plan_headers:
            sheet.write(2, col, header, header_format)
            col += 1
        for header in actual_headers:
            sheet.write(2, col, header, actual_headers_format)
            col += 1
        for header in progress_headers:
            sheet.write(2, col, header, header_format)
            col += 1

        sheet.set_column("A:A", 20)
        sheet.set_column("B:R", 15)
        sheet.set_column("S:S", 30)
        sheet.set_row(2, 30)
        for row_index in range(4, 13):
            sheet.set_row(row_index, 15)

        channel_ids = data.get("th_mkt_channel_ids")
        project_id = data.get("th_mkt_project_id")
        university_id = data.get("th_university_id")
        th_date_from = datetime.strptime(data.get("th_date_from"), "%Y-%m-%d").date()
        th_date_to = datetime.strptime(data.get("th_date_to"), "%Y-%m-%d").date()
        crm_scope = self._get_project_program_crm_scope(project_id, university_id)

        if len(channel_ids) > 0:
            total_channels = [0] * 18
            row = 3
            for channel_id in channel_ids:
                channel = self.env["th.info.channel"].browse(channel_id)
                sheet.write(row, 0, channel.name, normal_format)

                data_channels = [0] * 18
                project_tasks = self.env["th.mkt.project.task"].search([
                    ("th_mkt_project_id", "=", project_id),
                    ("th_origin_id", "=", university_id),
                ])
                if project_tasks:
                    for task in project_tasks:
                        if not task.th_start_time:
                            continue
                        if th_date_from <= task.th_start_time.date() <= th_date_to:
                            task_channel = task.th_task_channel_ids.filtered(lambda line: line.th_channel_id.id == channel_id)
                            data_channels[0] += task_channel.th_l0
                            data_channels[1] += task_channel.th_l2
                            data_channels[2] += task_channel.th_new_l5b
                            data_channels[3] += task_channel.th_cumulative_l5b
                            data_channels[4] += task_channel.th_total_l5b
                            data_channels[5] += task_channel.th_budget_plan

                            targets_expense_by_channel = task.th_mkt_target_expense_ids.filtered(
                                lambda expense: expense.th_channel_id.id == channel_id
                                and expense.th_expense_date
                                and th_date_from <= expense.th_expense_date <= th_date_to
                            )
                            if targets_expense_by_channel:
                                for target_expense in targets_expense_by_channel:
                                    data_channels[11] += target_expense.th_expense_cost

                for index in range(1, 7):
                    sheet.write(row, index, data_channels[index - 1], normal_format)

                data_channels[6] = self.env["crm.lead"].search_count(
                    domain=self._build_program_lead_domain(crm_scope, channel_id, th_date_from, th_date_to, stage_name="L0")
                )
                data_channels[7] = self.env["crm.lead"].search_count(
                    domain=self._build_program_lead_domain(crm_scope, channel_id, th_date_from, th_date_to, stage_name="L2")
                )
                data_channels[8] = self.env["crm.lead"].search_count(
                    domain=self._build_program_lead_domain(crm_scope, channel_id, th_date_from, th_date_to, l5b_mode="new")
                )
                data_channels[9] = self.env["crm.lead"].search_count(
                    domain=self._build_program_lead_domain(crm_scope, channel_id, th_date_from, th_date_to, l5b_mode="cum")
                )
                data_channels[10] = data_channels[8] + data_channels[9]

                for index in range(7, 13):
                    sheet.write(row, index, data_channels[index - 1], actual_items_format)

                data_channels[12] = round((data_channels[6] / data_channels[0]) * 100, 2) if data_channels[0] != 0 else 0
                data_channels[13] = round((data_channels[7] / data_channels[1]) * 100, 2) if data_channels[1] != 0 else 0
                data_channels[14] = round((data_channels[8] / data_channels[2]) * 100, 2) if data_channels[2] != 0 else 0
                data_channels[15] = round((data_channels[9] / data_channels[3]) * 100, 2) if data_channels[3] != 0 else 0
                data_channels[16] = round((data_channels[10] / data_channels[4]) * 100, 2) if data_channels[4] != 0 else 0
                data_channels[17] = round((data_channels[11] / data_channels[5]) * 100, 2) if data_channels[5] != 0 else 0
                for index in range(13, 19):
                    sheet.write(row, index, f"{round(data_channels[index - 1], 2)}%", normal_format)

                for index in range(len(data_channels)):
                    total_channels[index] += data_channels[index]
                row += 1

            sheet.write(row, 0, "TỔNG", total_format)
            for index in range(1, 13):
                sheet.write(row, index, total_channels[index - 1], total_format)
            for index in range(13, 19):
                sheet.write(row, index, f"{round(total_channels[index - 1], 2)}%", total_format)
