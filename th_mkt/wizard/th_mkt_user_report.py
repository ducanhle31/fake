import base64
import io

import xlsxwriter

from odoo import api, fields, models


class ThMktExportReportWizard(models.TransientModel):
    _name = 'th.mkt.user.report.wizard'
    _description = 'Xuất báo cáo nhân sự theo kênh'

    th_channel_id = fields.Many2one('th.info.channel', 'Kênh', required=True)
    th_date_from = fields.Date('Từ ngày', required=True)
    th_date_to = fields.Date('Đến ngày', required=True)
    th_report_file = fields.Binary(string="File Excel", readonly=True)
    th_file_name = fields.Char(string="Tên file", readonly=True)

    @api.onchange('th_channel_id', 'th_date_from', 'th_date_to')
    def _onchange_report_filters(self):
        self.th_report_file = False
        self.th_file_name = False

    def action_export_excel(self):
        expense_channel_lines = self.env['th.mkt.task.channel'].sudo().search([
            ('th_channel_id', '=', self.th_channel_id.id)
        ])
        expense_records = self.env['th.mkt.target.expense'].sudo().search([
            ('th_channel_id', '=', self.th_channel_id.id)
        ])
        project_task_ids = expense_channel_lines.mapped('th_project_task_id')

        accessible_tasks = []
        for task in project_task_ids:
            if self.env.user.id in task.th_leader_ids.ids:
                accessible_tasks.append(task)
            elif self.env.user.id in task.th_user_ids.ids:
                accessible_tasks.append(task)
        task_ids = [t for t in accessible_tasks if self.th_date_from <= t.create_date.date() <= self.th_date_to]

        result = {}

        for task in task_ids:
            channel_lines = expense_channel_lines.filtered(
                lambda line: line.th_project_task_id.id == task.id
            )
            budget_plan = sum(
                line.th_budget_plan
                for line in channel_lines
            )
            cost_actual = sum(
                rec.th_expense_cost
                for rec in expense_records
                if rec.th_project_task_id.id == task.id
            )
            task_l0 = sum(line.th_l0 or 0 for line in channel_lines)
            task_l2 = sum(line.th_l2 or 0 for line in channel_lines)
            task_l5b_new = sum(line.th_new_l5b or 0 for line in channel_lines)
            task_l5b_cum = sum(line.th_cumulative_l5b or 0 for line in channel_lines)

            for user_in_task in task.th_user_ids:
                if (self.env.user.id not in task.th_leader_ids.ids) and (self.env.user.id != user_in_task.id):
                    continue
                key = user_in_task.id
                if key not in result:
                    result[key] = {
                        'user': user_in_task.name,
                        'channel': self.th_channel_id.name,
                        'L0_plan': 0, 'L2_plan': 0, 'L5B_plan': 0, 'L5B_cum_plan': 0, 'L5B_total_plan': 0,
                        'budget_plan': 0,
                        'L0_crm': 0, 'L2_crm': 0, 'L5B_new_crm': 0, 'L5B_cum_crm': 0, 'L5B_total_crm': 0,
                        'cost_actual': 0,
                    }
                result[key]['L0_plan'] += task_l0
                result[key]['L2_plan'] += task_l2
                result[key]['L5B_plan'] += task_l5b_new
                result[key]['L5B_cum_plan'] += task_l5b_cum
                result[key]['L5B_total_plan'] += task_l5b_new + task_l5b_cum
                result[key]['budget_plan'] += budget_plan
                result[key]['cost_actual'] += cost_actual

        for key in result:
            crm_data = self._get_data_from_crm(key, self.th_channel_id.id, self.th_date_from, self.th_date_to)
            result[key]['L0_crm'] = crm_data.get('L0_crm', 0)
            result[key]['L2_crm'] = crm_data.get('L2_crm', 0)
            result[key]['L5B_new_crm'] = crm_data.get('L5B_new_crm', 0)
            result[key]['L5B_cum_crm'] = crm_data.get('L5B_cum_crm', 0)
            result[key]['L5B_total_crm'] = crm_data.get('L5B_total_crm', 0)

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
        leads = self.env['crm.lead'].search(base_domain)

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

        bold = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter', 'border': 1, 'bg_color': '#B7E8ED', 'text_wrap': True
        })
        normal = workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        total_format = workbook.add_format({'bg_color': '#FFDB99', 'border': 1, 'align': 'center', 'valign': 'vcenter'})

        ws.set_column('A:A', 20)
        ws.set_column('B:B', 8)
        ws.set_column('C:C', 8)
        ws.set_column('D:D', 10)
        ws.set_column('E:E', 12)
        ws.set_column('F:F', 10)
        ws.set_column('G:G', 12)
        ws.set_column('H:H', 8)
        ws.set_column('I:I', 8)
        ws.set_column('J:J', 10)
        ws.set_column('K:K', 12)
        ws.set_column('L:L', 10)
        ws.set_column('M:M', 12)
        ws.set_column('N:N', 8)
        ws.set_column('O:O', 8)
        ws.set_column('P:P', 10)
        ws.set_column('Q:Q', 12)
        ws.set_column('R:R', 10)
        ws.set_column('S:S', 15)

        channel_name = self.th_channel_id.name if self.th_channel_id else 'TẤT CẢ KÊNH'
        ws.merge_range('A1:A2', channel_name, bold)
        ws.merge_range('B1:G1', 'KẾ HOẠCH TRIỂN KHAI', bold)
        ws.merge_range('H1:M1', 'THỰC ĐẠT KẾ HOẠCH', bold)
        ws.merge_range('N1:S1', 'TIẾN ĐỘ THỰC HIỆN', bold)

        headers = [
            '',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', 'NGÂN SÁCH',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', 'CHI PHÍ',
            'L0', 'L2', 'L5B MỚI', 'L5B LŨY KẾ', 'L5B TỔNG', '% NGÂN SÁCH ĐÃ CHI TIÊU',
        ]
        ws.write_row(1, 0, headers, bold)

        row_index = 2
        for row in data:
            ws.write(row_index, 0, row['user'], normal)
            ws.write(row_index, 1, row['L0_plan'], normal)
            ws.write(row_index, 2, row['L2_plan'], normal)
            ws.write(row_index, 3, row['L5B_plan'], normal)
            ws.write(row_index, 4, row['L5B_cum_plan'], normal)
            ws.write(row_index, 5, row['L5B_total_plan'], normal)
            ws.write(row_index, 6, row['budget_plan'], normal)
            ws.write(row_index, 7, row['L0_crm'], normal)
            ws.write(row_index, 8, row['L2_crm'], normal)
            ws.write(row_index, 9, row['L5B_new_crm'], normal)
            ws.write(row_index, 10, row['L5B_cum_crm'], normal)
            ws.write(row_index, 11, row['L5B_total_crm'], normal)
            ws.write(row_index, 12, row['cost_actual'], normal)
            ws.write(row_index, 13, f"{round(row['L0_rate'], 2)} %", normal)
            ws.write(row_index, 14, f"{round(row['L2_rate'], 2)} %", normal)
            ws.write(row_index, 15, f"{round(row['L5B_rate'], 2)} %", normal)
            ws.write(row_index, 16, f"{round(row['L5B_cum_rate'], 2)} %", normal)
            ws.write(row_index, 17, f"{round(row['L5B_total_rate'], 2)} %", normal)
            percent = (row['cost_actual'] / row['budget_plan'] * 100) if row['budget_plan'] else 0
            ws.write(row_index, 18, f"{round(percent, 2)} %", normal)
            row_index += 1

        if data:
            total = {key: ('' if key in ['user', 'channel'] else 0) for key in next(iter(data)).keys()}
            total['user'] = 'TỔNG'
            total['channel'] = ''

            for row in data:
                for key in total.keys():
                    if key not in ['user', 'channel']:
                        total[key] += row.get(key, 0)

            ws.write(row_index, 0, total['user'], total_format)
            for col, key in enumerate([
                'L0_plan', 'L2_plan', 'L5B_plan', 'L5B_cum_plan', 'L5B_total_plan', 'budget_plan',
                'L0_crm', 'L2_crm', 'L5B_new_crm', 'L5B_cum_crm', 'L5B_total_crm', 'cost_actual',
                'L0_rate', 'L2_rate', 'L5B_rate', 'L5B_cum_rate', 'L5B_total_rate', 'budget_rate',
            ]):
                ws.write(row_index, col + 1, total.get(key, 0), total_format)

        workbook.close()
        output.seek(0)
        filecontent = output.read()
        output.close()
        file_name = f"Báo cáo nhân sự kênh {channel_name}.xlsx"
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
