from odoo import models, fields, api
from io import BytesIO
import base64
import xlsxwriter
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError



class ThDaysAndOriginsReportWizard(models.TransientModel):
    _name = 'th.days.and.origins.report.wizard'
    _description = 'Báo cáo kênh triển khai theo ngày'



    th_mkt_project_ids = fields.Many2many('th.mkt.project', string='Dự án', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True)
    th_deadline = fields.Date(string="Ngày kết thúc", required=True)

    # Hàm xuất báo cáo kênh triển khai theo ngày
    def action_export_excel(self):
        current_user_id = self.env.user.id
        is_manager = self.env.is_admin() or \
                     self.user_has_groups('base.group_system') or \
                     self.user_has_groups('th_mkt.group_mkt_admin') or \
                     self.user_has_groups('th_mkt.group_mkt_leader')

        managed_teams = self.env['th.mkt.team'].sudo().search([('th_manager_id', '=', self.env.user.id)])
        subordinate_ids = managed_teams.mapped('th_member_ids').ids
        
        orphan_expenses = self.env["th.mkt.target.expense"].search([
            ("th_project_task_id", "=", False)
        ])

        orphan_expenses.unlink()

        # Lấy stage L0 và L2
        stages = self.env['crm.stage'].search([
            '|',
            ('name', 'ilike', 'L0'),
            ('name', 'ilike', 'L2'),
        ])
        stage_ids = stages.ids
        stage_map = {s.name: s.id for s in stages}

        # Lấy toàn bộ leads trong khoảng ngày theo phân quyền
        lead_domain = [
            ('th_registration_date', '>=', self.th_start_date),
            ('th_registration_date', '<=', self.th_deadline),
            ('th_is_a_duplicate_opportunity', '=', False),
            ('stage_id', 'in', stage_ids),
        ]

        # Admin => xem tất cả
        if (
            self.env.is_admin()
            or self.user_has_groups('base.group_system')
            or self.user_has_groups('th_mkt.group_mkt_admin')
        ):
            pass

        # Leader => xem lead của team
        elif self.user_has_groups('th_mkt.group_mkt_leader'):
            allowed_user_ids = subordinate_ids + [current_user_id]

            lead_domain.append(
                ('user_id', 'in', allowed_user_ids)
            )

        # Nhân viên => chỉ xem lead của chính nó
        else:
            lead_domain.append(
                ('user_id', '=', current_user_id)
            )

        leads = self.env['crm.lead'].search(lead_domain)

        # Gom nhóm theo (channel, date, stage)
        lead_map = {}
        for lead in leads:
            key = (lead.th_channel_id.id, lead.th_registration_date, lead.stage_id.id)
            lead_map[key] = lead_map.get(key, 0) + 1

        expenses = self.env['th.mkt.target.expense'].search([
            ('th_expense_date', '>=', self.th_start_date),
            ('th_expense_date', '<=', self.th_deadline),
        ])
        expense_map = {}
        for expense in expenses:
            #check quyền xem thông tin chi tiêu theo user
            leader_ids = expense.th_project_task_id.th_leader_ids.ids
            expense_user_ids = expense.th_user_ids.ids

            is_member = (
                current_user_id in leader_ids
                or current_user_id in expense_user_ids
            )

            if(not (is_member )):
                continue
            key = (expense.th_channel_id.id, expense.th_expense_date)
            if key not in expense_map:
                expense_map[key] = { "l0_cost": 0, "l2_cost": 0}
            expense_map[key]["l0_cost"] += expense.th_expense_cost if expense.th_expense_cost and (expense.th_expense_type == 'l0') else 0
            expense_map[key]["l2_cost"] += expense.th_expense_cost if expense.th_expense_cost and (expense.th_expense_type == 'l2') else 0


        # Lấy stage L5B
        l5b_stage_ids = self.env['crm.stage'].search([
            ('name', 'like', 'L5B')
        ]).ids

        # Tasks trong khoảng ngày
        tasks = self.env['th.mkt.project.task'].search([
            ('create_date', '>=', self.th_start_date),
            ('create_date', '<=', self.th_deadline),
        ])

        # Leads L5B trong khoảng
        l5b_leads = self.env['crm.lead'].search([
            ('th_l5b_aof_date_getfly', '>=', self.th_start_date),
            ('th_l5b_aof_date_getfly', '<=', self.th_deadline),
            ('stage_id', 'in', l5b_stage_ids),
        ])


        l5b_map = {}
        for lead in l5b_leads:
            if not lead.th_channel_id or not lead.th_l5b_aof_date_getfly:
                continue
            key = (lead.th_channel_id.id, lead.th_l5b_aof_date_getfly)
            if key not in l5b_map:
                l5b_map[key] = {"new": 0, "old": 0, "id": 0}


            for task in tasks:
                task_date = task.create_date.date()
                if lead.th_registration_date:
                    if lead.th_registration_date >= task_date:
                        l5b_map[key]["new"] += 1
                    else:
                        l5b_map[key]["old"] += 1
                    break

        channel_ids = list({key[0] for key in lead_map.keys()} | {key[0] for key in expense_map.keys()}  | {key[0] for key in l5b_map.keys()})
        channels = self.env['th.info.channel'].search([
            ('id', 'in', channel_ids),
        ])

        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Report")

        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'border': 1, 'bg_color': '#B7D8A8'
        })
        wrap_format = workbook.add_format({
            'text_wrap': True, 'valign': 'vcenter', 'align': 'center', 'border': 1
        })

        headers = ["NGÀY", "Kênh", "L0", "L2", "TỶ LỆ L2/L0", "CHI PHÍ NGÀY", "CHI PHÍ L0", "CHI PHÍ L2", "L5B MỚI", "L5B TỒN"]
        col_widths = [15, 15, 10, 10, 10, 15, 10, 10]
        for i, w in enumerate(col_widths):
            worksheet.set_column(i, i, w)
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)

        row = 1
        current_date = self.th_start_date
        while current_date <= self.th_deadline:
            start_row = row
            total = [0 if i not in [2, 4, 5] else "-" for i in range(len(headers)-2)]
            for channel in channels:
                worksheet.write(row, 1, channel.name, wrap_format)

                l0_count = lead_map.get((channel.id, current_date, stage_map.get("L0")), 0)
                l2_count = lead_map.get((channel.id, current_date, stage_map.get("L2")), 0)
                l2_l0 = round((l2_count / l0_count) * 100, 2) if l0_count else 0
                expense = expense_map.get((channel.id, current_date), {"l0_cost": 0, "l2_cost": 0})
                l5b_data = l5b_map.get((channel.id, current_date), {"new": 0, "old": 0})
                l0_cost = expense["l0_cost"]
                l2_cost = expense["l2_cost"]
                total_expense = l0_cost + l2_cost


                total[0] += l0_count
                total[1] += l2_count
                total[3] += total_expense
                total[6] += l5b_data["new"]
                total[7] += l5b_data["old"]

                worksheet.write(row, 2, l0_count, wrap_format)
                worksheet.write(row, 3, l2_count, wrap_format)
                worksheet.write(row, 4, f"{l2_l0}%", wrap_format)
                worksheet.write(row, 5, total_expense, wrap_format)
                worksheet.write(row, 6, l0_cost, wrap_format)
                worksheet.write(row, 7, l2_cost, wrap_format)
                worksheet.write(row, 8, l5b_data["new"], wrap_format)
                worksheet.write(row, 9, l5b_data["old"], wrap_format)
                row += 1

            worksheet.write(row, 1, "Tổng", header_format)
            for i in range(len(total)):
                worksheet.write(row, i + 2, total[i], header_format)
            row += 1

            if start_row < row - 1 :
                worksheet.merge_range(start_row, 0, row - 1, 0,
                                      "NGÀY " + current_date.strftime("%d/%m/%y"),
                                      wrap_format)
            else:
                worksheet.write(start_row, 0, "NGÀY " + current_date.strftime("%d/%m/%y"),
                                      wrap_format)



            current_date += timedelta(days=1)

        workbook.close()
        output.seek(0)

        self.th_report_file = base64.b64encode(output.read())
        self.th_file_name = f"Báo cáo kênh triển khai theo ngày {self.th_start_date} - {self.th_deadline}.xlsx"

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
