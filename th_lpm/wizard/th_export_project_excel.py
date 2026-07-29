from odoo import models, fields, api
import base64
import io
import xlsxwriter


class ThExportProjectExcel(models.TransientModel):
    _name = 'th.export.project.excel'
    _description = 'Export Project to Excel'

    excel_file = fields.Binary('Excel File')
    file_name = fields.Char('File Name')

    def th_action_export_excel(self):
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet('Projects')

        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'bg_color': '#FFFF00',
            'border': 1
        })

        header_stat_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'bg_color': '#92D050',  # xanh lá nhạt
            'border': 1
        })

        header_end_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'bg_color': '#F4B183',
            'border': 1,
            'text_wrap': True,
        })

        cell_format = workbook.add_format({
            'align': 'left',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'border': 1
        })

        number_format = workbook.add_format({
            'align': 'right',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'border': 1
        })

        total_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'font_size': 10,
            'font_name': 'Arial',
            'border': 1,
            'bg_color': '#D9E1F2'
        })

        # Set column widths
        worksheet.set_column('A:A', 5)   # STT
        worksheet.set_column('B:B', 15)  # Chương trình
        worksheet.set_column('C:C', 15)  # Nhóm phụ trách
        worksheet.set_column('D:D', 20)  # Thành viên dự án
        worksheet.set_column('E:E', 15)  # Tình trạng
        worksheet.set_column('F:F', 15)  # Mã dự án
        worksheet.set_column('G:G', 40)  # Tên dự án
        worksheet.set_column('H:H', 12)  # Ngày bắt đầu
        worksheet.set_column('I:I', 12)  # Ngày kết thúc
        worksheet.set_column('J:P', 12)  # Thống kê

        # Headers
        headers = [
            'STT', 'Chương trình', 'Nhóm phụ trách', 'Thành viên dự án',
            'Tình trạng dự án', 'Mã dự án', 'Tên dự án',
            'Ngày bắt đầu', 'Ngày kết thúc',
            'Tổng ngành', 'Tổng môn',
            'Số dự án đã duyệt', 'Số môn đã duyệt trong dự án',
            'Số môn còn lại cần làm dự án', 'Tổng tín chỉ', 'Chi phí đề xuất'
        ]

        for col, header in enumerate(headers):
            if 9 <= col <= 13:
                worksheet.write(0, col, header, header_stat_format)
            elif 14 <= col <= 15:
                worksheet.write(0, col, header, header_end_format)
            else:
                worksheet.write(0, col, header, header_format)
        worksheet.set_row(0, 35)

        # Sort projects by customer name
        th_customer = self.env['th.origin'].search([('th_module_ids.name', '=', 'CRM')]).ids
        th_project_ids = self.env['th.approve.project'].search([('th_customers', 'in', th_customer)])
        projects_sorted = th_project_ids.sorted(lambda p: p.th_customers.name or '')

        row = 1
        stt = 1

        # Tổng cộng toàn bảng
        total_row = {
            'total_majors': 0,
            'total_subjects': 0,
            'total_approved_projects': 0,
            'total_approved_subjects': 0,
            'total_remaining_subjects': 0,
            'total_credits': 0,
            'total_cost': 0,
        }
        # Track để merge "Chương trình"
        merge_groups = []
        current_program = None
        start_merge_row = None

        for project in projects_sorted:
            program_name = project.th_customers.name or ''

            # Kiểm tra khi đổi sang chương trình mới
            if program_name != current_program:
                # Nếu có block cũ → add vào danh sách merge
                if current_program is not None:
                    merge_groups.append((start_merge_row, row - 1, current_program))
                # Bắt đầu block mới
                current_program = program_name
                start_merge_row = row

            majors = len(project.th_product_manufacturing_ids.th_major_ids)
            subjects = project.th_production_number
            approved_projects = 1 if project.state == 'approved' else 0
            approved_subjects = subjects if subjects and approved_projects == 1 else 0
            remaining_subjects = subjects if subjects and approved_projects == 0 else 0
            credits = sum(project.th_product_manufacturing_ids.mapped('th_number_of_credits'))
            cost = project.th_total_object_costs

            team_names = ', '.join(project.th_team_ids.mapped('name')) if project.th_team_ids else ''
            member_names = ', '.join(project.th_project_members.mapped('name')) if project.th_project_members else ''

            worksheet.write(row, 0, stt, cell_format)
            worksheet.write(row, 1, program_name or '', cell_format)
            worksheet.write(row, 2, team_names, cell_format)
            worksheet.write(row, 3, member_names, cell_format)
            worksheet.write(row, 4, dict(project._fields['state'].selection).get(project.state, ''), cell_format)
            worksheet.write(row, 5, project.th_project_lpm_code or '', cell_format)
            worksheet.write(row, 6, project.th_project_lpm_id.display_name if project.th_project_lpm_id else '', cell_format)
            worksheet.write(row, 7, str(project.th_start_date or ''), cell_format)
            worksheet.write(row, 8, str(project.th_end_date or ''), cell_format)

            worksheet.write(row, 9, majors, number_format)
            worksheet.write(row, 10, subjects, number_format)
            worksheet.write(row, 11, approved_projects, number_format)
            worksheet.write(row, 12, approved_subjects, number_format)
            worksheet.write(row, 13, remaining_subjects, number_format)
            worksheet.write(row, 14, credits, number_format)
            worksheet.write(row, 15, cost, number_format)

            # Cộng dồn
            total_row['total_majors'] += majors
            total_row['total_subjects'] += subjects
            total_row['total_approved_projects'] += approved_projects
            total_row['total_approved_subjects'] += approved_subjects
            total_row['total_remaining_subjects'] += remaining_subjects
            total_row['total_credits'] += credits
            total_row['total_cost'] += cost

            stt += 1
            row += 1
        # Add block cuối
        merge_groups.append((start_merge_row, row - 1, current_program))
        # Merge các nhóm "Chương trình"
        for start_row, end_row, program in merge_groups:
            if start_row == end_row:
                # Chỉ 1 dòng → không cần merge
                continue
            worksheet.merge_range(start_row, 1, end_row, 1, program, cell_format)

        # Dòng tổng cuối bảng
        worksheet.write(row, 0, 'Tổng', total_format)
        worksheet.merge_range(row, 1, row, 8, '', total_format)
        worksheet.write(row, 9, total_row['total_majors'], total_format)
        worksheet.write(row, 10, total_row['total_subjects'], total_format)
        worksheet.write(row, 11, total_row['total_approved_projects'], total_format)
        worksheet.write(row, 12, total_row['total_approved_subjects'], total_format)
        worksheet.write(row, 13, total_row['total_remaining_subjects'], total_format)
        worksheet.write(row, 14, total_row['total_credits'], total_format)
        worksheet.write(row, 15, total_row['total_cost'], total_format)

        workbook.close()
        output.seek(0)

        self.file_name = 'Project_Report.xlsx'
        self.excel_file = base64.b64encode(output.read())

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/?model={}&id={}&field=excel_file&filename_field=file_name&download=true'.format(
                self._name, self.id),
            'target': 'self',
        }
