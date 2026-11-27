import base64
import io

import xlsxwriter

from odoo import api, fields, models


class ThMktExportChannelReportWizard(models.TransientModel):
    _name = 'th.mkt.user.channel.report.wizard'
    _description = 'Xuất báo cáo nhân sự triển khai theo tất cả kênh'

    th_date_from = fields.Date('Từ ngày', required=True)
    th_date_to = fields.Date('Đến ngày', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)

    @api.onchange('th_date_from', 'th_date_to')
    def _onchange_report_filters(self):
        self.th_report_file = False
        self.th_file_name = False

    def action_export_excel(self):
        is_manager = self.env.is_admin() or \
                     self.user_has_groups('base.group_system') or \
                     self.user_has_groups('th_mkt.group_mkt_admin') or \
                     self.user_has_groups('th_mkt.group_mkt_leader')

        managed_teams = self.env['th.mkt.team'].sudo().search([('th_manager_id', '=', self.env.user.id)])
        subordinate_ids = managed_teams.mapped('th_member_ids').ids

        channel_ids = self.env['th.info.channel'].search([])
        result = {}

        for channel in channel_ids:
            expense_channel_lines = self.env['th.mkt.task.channel'].sudo().search([
                ('th_channel_id', '=', channel.id)
            ])
            expense_records = self.env['th.mkt.target.expense'].sudo().search([
                ('th_channel_id', '=', channel.id)
            ])
            task_ids = expense_channel_lines.mapped('th_project_task_id').filtered(
                lambda task: self.th_date_from <= task.create_date.date() <= self.th_date_to
            )

            for task in task_ids.sudo():
                task_user_ids = task.th_user_ids.ids
                is_member = self.env.user.id in task.th_leader_ids.ids or self.env.user.id in task_user_ids
                has_subordinate = any(uid in subordinate_ids for uid in task_user_ids)

                if not (is_manager or is_member or has_subordinate):
                    continue

                channel_lines = expense_channel_lines.filtered(lambda line: line.th_project_task_id.id == task.id)
                cost_actual = sum(
                    rec.th_expense_cost or 0 for rec in expense_records if rec.th_project_task_id.id == task.id
                )

                task_l0 = sum(line.th_l0 or 0 for line in channel_lines)
                task_l2 = sum(line.th_l2 or 0 for line in channel_lines)
                task_l5b_new = sum(line.th_new_l5b or 0 for line in channel_lines)
                task_l5b_cum = sum(line.th_cumulative_l5b or 0 for line in channel_lines)
                task_budget_plan = sum(line.th_budget_plan or 0 for line in channel_lines)

                for user in task.th_user_ids:
                    can_see = is_manager or \
                              (self.env.user.id in task.th_leader_ids.ids) or \
                              (user.id == self.env.user.id) or \
                              (user.id in subordinate_ids)
                    
                    if not can_see:
                        continue

                    key = (channel.id, user.id)
                    if key not in result:
                        result[key] = {
                            'channel': channel.name,
                            'user': user.name,
                            'L0_plan': 0, 'L2_plan': 0, 'L5B_plan': 0, 'L5B_cum_plan': 0, 'L5B_total_plan': 0,
                            'budget_plan': 0,
                            'L0_crm': 0, 'L2_crm': 0, 'L5B_new_crm': 0, 'L5B_cum_crm': 0, 'L5B_total_crm': 0,
                            'cost_actual': 0,
                        }
                    result[key]['L0_plan'] += task_l0
                    result[key]['L2_plan'] += task_l2
                    result[key]['L5B_plan'] += task_l5b_new
                    result[key]['L5B_cum_plan'] += task_l5b_cum
                    result[key]['L5B_total_plan'] += (task_l5b_new + task_l5b_cum)
                    result[key]['budget_plan'] += task_budget_plan
                    result[key]['cost_actual'] += cost_actual

        for (channel_id, user_id), row in result.items():
            crm_data = self._get_data_from_crm(user_id, channel_id, self.th_date_from, self.th_date_to)
            row.update(crm_data)

        data = list(result.values())
        for row in data:
            row['L0_rate'] = (row['L0_crm'] / row['L0_plan'] * 100) if row['L0_plan'] else 0
            row['L2_rate'] = (row['L2_crm'] / row['L2_plan'] * 100) if row['L2_plan'] else 0
            row['L5B_rate'] = (row['L5B_new_crm'] / row['L5B_plan'] * 100) if row['L5B_plan'] else 0
            row['L5B_cum_rate'] = (row['L5B_cum_crm'] / row['L5B_cum_plan'] * 100) if row['L5B_cum_plan'] else 0
            row['L5B_total_rate'] = (row['L5B_total_crm'] / row['L5B_total_plan'] * 100) if row['L5B_total_plan'] else 0
            row['budget_rate'] = (row['cost_actual'] / row['budget_plan'] * 100) if row['budget_plan'] else 0

        return self.export_excel(data)

    def _get_data_from_crm(self, user_id, channel_id, th_date_from, th_date_to):
        base_domain = [
            ('user_id', '=', user_id),
            ('th_channel_id', '=', channel_id),
            ('th_is_a_duplicate_opportunity', '=', False),
        ]
        leads = self.env['crm.lead'].sudo().search(base_domain)
        stage_l0 = self.env.ref('th_crm.th_stage_lead1')
        stage_l2 = self.env.ref('th_crm.th_stage_lead3')
        l5b_stages = [
            self.env.ref('th_crm.th_stage_lead8'),
            self.env.ref('th_crm.th_stage_lead9'),
            self.env.ref('th_crm.th_stage_lead10'),
            self.env.ref('th_crm.th_stage_lead11'),
            self.env.ref('th_crm.th_stage_lead12'),
            self.env.ref('th_crm.th_stage_lead13'),
            self.env.ref('th_crm.th_stage_lead14'),
            self.env.ref('th_crm.th_stage_lead15'),
            self.env.ref('th_crm.th_stage_lead16'),
        ]
        l0 = leads.filtered(
            lambda lead: lead.stage_id == stage_l0
            and lead.create_date
            and th_date_from <= lead.create_date.date() <= th_date_to
        )
        l2 = leads.filtered(
            lambda lead: lead.stage_id == stage_l2
            and lead.create_date
            and th_date_from <= lead.create_date.date() <= th_date_to
        )
        l5b_leads = leads.filtered(
            lambda lead: lead.stage_id in l5b_stages
            and lead.th_l5b_aof_date_getfly
            and th_date_from <= lead.th_l5b_aof_date_getfly <= th_date_to
        )

        l5b_new = 0
        l5b_cum = 0
        for lead in l5b_leads:
            date_to_l5b = lead.th_l5b_aof_date_getfly
            date_registration = lead.th_registration_date
            if (
                date_to_l5b and date_registration
                and th_date_from <= date_to_l5b <= th_date_to
                and th_date_from <= date_registration <= th_date_to
            ):
                l5b_new += 1
            elif (
                date_to_l5b and date_registration
                and th_date_from <= date_to_l5b <= th_date_to
                and date_registration < th_date_from
            ):
                l5b_cum += 1
        return {
            'L0_crm': len(l0),
            'L2_crm': len(l2),
            'L5B_new_crm': l5b_new,
            'L5B_cum_crm': l5b_cum,
            'L5B_total_crm': l5b_new + l5b_cum,
        }

    def export_excel(self, data):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        ws = workbook.add_worksheet('Báo cáo')

        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#B7E8ED', 'text_wrap': True})
        normal = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        total_format = workbook.add_format({'bg_color': '#FFDB99', 'border': 1, 'align': 'center', 'valign': 'vcenter'})

        ws.set_column('A:A', 18)
        ws.set_column('B:B', 18)
        for col in range(2, 20):
            ws.set_column(col, col, 10)

        ws.merge_range('A1:A2', 'KÊNH TRIỂN KHAI', bold)
        ws.merge_range('B1:B2', 'NHÂN SỰ PHỤ TRÁCH', bold)
        ws.merge_range('C1:H1', 'KẾ HOẠCH TRIỂN KHAI', bold)
        ws.merge_range('I1:N1', 'THỰC ĐẠT KẾ HOẠCH', bold)
        ws.merge_range('O1:T1', 'TIẾN ĐỘ THỰC HIỆN', bold)

        headers = [
            '', '',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', 'NGÂN SÁCH',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', 'CHI PHÍ',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', '% NGÂN SÁCH ĐÃ CHI TIÊU',
        ]
        ws.write_row(1, 0, headers, bold)

        data = sorted(data, key=lambda row: row['channel'])
        current_channel = None
        channel_start_row = None
        row_index = 2

        for row in data:
            if row['channel'] != current_channel:
                if channel_start_row is not None and row_index - channel_start_row > 1:
                    ws.merge_range(channel_start_row, 0, row_index - 1, 0, current_channel, normal)
                current_channel = row['channel']
                channel_start_row = row_index
            ws.write(row_index, 0, '' if row_index != channel_start_row else row['channel'], normal)
            ws.write(row_index, 1, row['user'], normal)
            ws.write(row_index, 2, row['L0_plan'], normal)
            ws.write(row_index, 3, row['L2_plan'], normal)
            ws.write(row_index, 4, row['L5B_plan'], normal)
            ws.write(row_index, 5, row['L5B_cum_plan'], normal)
            ws.write(row_index, 6, row['L5B_total_plan'], normal)
            ws.write(row_index, 7, row['budget_plan'], normal)
            ws.write(row_index, 8, row['L0_crm'], normal)
            ws.write(row_index, 9, row['L2_crm'], normal)
            ws.write(row_index, 10, row['L5B_new_crm'], normal)
            ws.write(row_index, 11, row['L5B_cum_crm'], normal)
            ws.write(row_index, 12, row['L5B_total_crm'], normal)
            ws.write(row_index, 13, row['cost_actual'], normal)
            ws.write(row_index, 14, f"{round(row['L0_rate'], 2)} %", normal)
            ws.write(row_index, 15, f"{round(row['L2_rate'], 2)} %", normal)
            ws.write(row_index, 16, f"{round(row['L5B_rate'], 2)} %", normal)
            ws.write(row_index, 17, f"{round(row['L5B_cum_rate'], 2)} %", normal)
            ws.write(row_index, 18, f"{round(row['L5B_total_rate'], 2)} %", normal)
            ws.write(row_index, 19, f"{round(row['budget_rate'], 2)} %", normal)
            row_index += 1

        if channel_start_row is not None and row_index - channel_start_row > 1:
            ws.merge_range(channel_start_row, 0, row_index - 1, 0, current_channel, normal)

        if data:
            total = {}
            for key in data[0].keys():
                if key in ['channel', 'user']:
                    total[key] = 'TỔNG'
                else:
                    total[key] = sum(item.get(key, 0) or 0 for item in data)
            ws.write(row_index, 0, total['channel'], total_format)
            ws.write(row_index, 1, total['user'], total_format)
            ws.write(row_index, 2, total['L0_plan'], total_format)
            ws.write(row_index, 3, total['L2_plan'], total_format)
            ws.write(row_index, 4, total['L5B_plan'], total_format)
            ws.write(row_index, 5, total['L5B_cum_plan'], total_format)
            ws.write(row_index, 6, total['L5B_total_plan'], total_format)
            ws.write(row_index, 7, total['budget_plan'], total_format)
            ws.write(row_index, 8, total['L0_crm'], total_format)
            ws.write(row_index, 9, total['L2_crm'], total_format)
            ws.write(row_index, 10, total['L5B_new_crm'], total_format)
            ws.write(row_index, 11, total['L5B_cum_crm'], total_format)
            ws.write(row_index, 12, total['L5B_total_crm'], total_format)
            ws.write(row_index, 13, total['cost_actual'], total_format)
            ws.write(row_index, 14, f"{round(total['L0_rate'], 2)} %", total_format)
            ws.write(row_index, 15, f"{round(total['L2_rate'], 2)} %", total_format)
            ws.write(row_index, 16, f"{round(total['L5B_rate'], 2)} %", total_format)
            ws.write(row_index, 17, f"{round(total['L5B_cum_rate'], 2)} %", total_format)
            ws.write(row_index, 18, f"{round(total['L5B_total_rate'], 2)} %", total_format)
            ws.write(row_index, 19, f"{round(total['budget_rate'], 2)} %", total_format)

        workbook.close()
        output.seek(0)
        filecontent = output.read()
        output.close()
        file_name = "Báo cáo nhân sự các kênh.xlsx"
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
