from odoo import models

class LpmSummaryReportXlsx(models.AbstractModel):
    _name = 'report.th_lpm2.report_lpm_summary_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'LPM Summary Report XLSX'

    def generate_xlsx_report(self, workbook, data, objects):
        sheet = workbook.add_worksheet('LPM Summary')

        # ==== FORMAT ====
        def fmt(**kw):
            return workbook.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter', **kw})

        header = fmt(bold=True, text_wrap=True, fg_color='#FFFF00')
        sub_green = fmt(bold=True, fg_color='#92D050')
        sub_blue = fmt(bold=True, fg_color='#00B0F0')
        sub_orange = fmt(bold=True, fg_color='#F4B084')
        sub_yellow = fmt(bold=True, fg_color='#FFD966')
        cell = fmt()
        cell_left = fmt(align='left')
        percent = fmt(num_format='0%', align='center')

        # Định dạng Tổng đơn vị - Tỷ lệ (có màu nền và chữ đỏ)
        total_unit_percent = fmt(bold=True, italic=True, fg_color='#FFF2CC', font_color='red', num_format='0%',
                                 align='center')

        total_unit_left = fmt(bold=True, italic=True, fg_color='#FFF2CC', font_color='red', align='left')
        total_unit_center = fmt(bold=True, italic=True, fg_color='#FFF2CC', font_color='red', align='center')

        # Định dạng Tổng cộng cuối cùng (màu xanh đậm)
        total_sum = fmt(bold=True, fg_color='#305496', font_color='white')
        # Định dạng mới: Tổng cộng cuối cùng - Tỷ lệ (có màu nền xanh đậm)
        total_sum_percent = fmt(bold=True, fg_color='#305496', font_color='white', num_format='0%', align='center')

        # ==== HEADER ====
        sheet.set_column('A:A', 15)
        sheet.set_column('B:B', 30)
        sheet.set_column('C:O', 12)

        sheet.merge_range('A1:A2', 'Đơn vị sử dụng', header)
        sheet.merge_range('B1:B2', 'Ngành học', header)
        sheet.merge_range('C1:C2', 'Tổng học phần', header)
        sheet.merge_range('D1:E1', 'Tình trạng giảng viên', sub_green)
        sheet.write_row('D2', ['Đã có', 'Chưa có'], sub_green)
        sheet.merge_range('F1:G1', 'Tỷ lệ Tình trạng giảng viên', sub_blue)
        sheet.write_row('F2', ['Đã có', 'Chưa có'], sub_blue)
        sheet.merge_range('H1:K1', 'Tình trạng sản xuất', sub_orange)
        sheet.write_row('H2', ['Đã sản xuất', 'Đang sản xuất', 'Chưa sản xuất', 'SX/Tổng'], sub_orange)
        sheet.merge_range('L1:O1', 'Tình trạng thẩm định', sub_yellow)
        sheet.write_row('L2', ['Đã duyệt', 'Đã gửi', 'Chưa gửi', 'Duyệt/Tổng'], sub_yellow)

        row = 1
        Origin = self.env['th.origin']
        Course = self.env['th.course.lpm2']

        grand = {k: 0 for k in [
            'total', 'lecturer', 'no_lect', 'done', 'doing', 'not',
            'approved', 'sent', 'not_eval'
        ]}

        for origin in Origin.search([('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_crm_module').ids)]):
            start_row = row + 1
            subtotal = {k: 0 for k in grand.keys()}

            project = self.env['th.project.lpm2'].search([('th_origin_id', '=', origin.id)])
            courses = Course.search([('th_project_id', 'in', project.ids)])
            if not courses:
                continue

            majors = courses.mapped('th_major_ids')
            common_courses = courses.filtered(lambda c: len(c.th_major_ids) >= 2)

            # --- ngành riêng ---
            for major in majors:
                c = courses.filtered(lambda x: len(x.th_major_ids) == 1 and major in x.th_major_ids)
                if not c:
                    continue

                total = len(c)
                lec = len(c.filtered('th_user_id'))
                done = len(c.filtered(lambda x: x.th_production_status == 'done'))
                doing = len(c.filtered(lambda x: x.th_production_status == 'in_progress'))
                approved = len(c.filtered(lambda x: x.th_evaluation_status == 'approved'))
                sent = len(c.filtered(lambda x: x.th_evaluation_status == 'sent'))

                no_lec = total - lec
                not_prod = total - done - doing
                not_eval = total - approved - sent

                row += 1

                # Kiểm tra chia cho 0 trước khi thực hiện
                lec_ratio = lec / total if total != 0 else 0
                no_lec_ratio = no_lec / total if total != 0 else 0
                done_ratio = done / total if total != 0 else 0
                approved_ratio = approved / total if total != 0 else 0

                data = [
                    major.name, total, lec, no_lec,
                    lec_ratio, no_lec_ratio,
                    done, doing, not_prod, done_ratio,
                    approved, sent, not_eval, approved_ratio
                ]

                sheet.write(row, 1, data[0], cell_left)
                for i, val in enumerate(data[1:]):
                    col = i + 2
                    fmt_use = percent if col in [5, 6, 10, 14] else cell
                    sheet.write(row, col, val, fmt_use)

                # cộng subtotal
                subtotal['total'] += total
                subtotal['lecturer'] += lec
                subtotal['no_lect'] += no_lec
                subtotal['done'] += done
                subtotal['doing'] += doing
                subtotal['not'] += not_prod
                subtotal['approved'] += approved
                subtotal['sent'] += sent
                subtotal['not_eval'] += not_eval

            if common_courses:
                total = len(common_courses)
                lec = len(common_courses.filtered('th_user_id'))
                done = len(common_courses.filtered(lambda x: x.th_production_status == 'done'))
                doing = len(common_courses.filtered(lambda x: x.th_production_status == 'in_progress'))
                approved = len(common_courses.filtered(lambda x: x.th_evaluation_status == 'approved'))
                sent = len(common_courses.filtered(lambda x: x.th_evaluation_status == 'sent'))

                no_lec = total - lec
                not_prod = total - done - doing
                not_eval = total - approved - sent

                row += 1

                # Kiểm tra chia cho 0 trước khi thực hiện
                lec_ratio = lec / total if total != 0 else 0
                no_lec_ratio = no_lec / total if total != 0 else 0
                done_ratio = done / total if total != 0 else 0
                approved_ratio = approved / total if total != 0 else 0

                data = [
                    'Môn chung', total, lec, no_lec,
                    lec_ratio, no_lec_ratio,
                    done, doing, not_prod, done_ratio,
                    approved, sent, not_eval, approved_ratio
                ]

                sheet.write(row, 1, data[0], cell_left)
                for i, val in enumerate(data[1:]):
                    col = i + 2
                    fmt_use = percent if col in [5, 6, 10, 14] else cell
                    sheet.write(row, col, val, fmt_use)

                subtotal['total'] += total
                subtotal['lecturer'] += lec
                subtotal['no_lect'] += no_lec
                subtotal['done'] += done
                subtotal['doing'] += doing
                subtotal['not'] += not_prod
                subtotal['approved'] += approved
                subtotal['sent'] += sent
                subtotal['not_eval'] += not_eval

            # --- tổng mỗi origin ---
            if subtotal['total']:
                row += 1
                sheet.merge_range(start_row, 0, row, 0, origin.name, cell)
                t = subtotal

                # Kiểm tra chia cho 0 trước khi thực hiện
                lecturer_ratio = t['lecturer'] / t['total'] if t['total'] != 0 else 0
                no_lect_ratio = t['no_lect'] / t['total'] if t['total'] != 0 else 0
                done_ratio = t['done'] / t['total'] if t['total'] != 0 else 0
                approved_ratio = t['approved'] / t['total'] if t['total'] != 0 else 0

                total_data = [
                    f"Tổng {origin.name}", t['total'], t['lecturer'], t['no_lect'],
                    lecturer_ratio, no_lect_ratio,
                    t['done'], t['doing'], t['not'], done_ratio,
                    t['approved'], t['sent'], t['not_eval'], approved_ratio
                ]

                sheet.write(row, 1, total_data[0], total_unit_left)
                for i, val in enumerate(total_data[1:]):
                    col = i + 2
                    # Sử dụng total_unit_percent cho các cột tỷ lệ (F, G, K, O)
                    if col in [5, 6, 10, 14]:
                        fmt_use = total_unit_percent
                    else:
                        fmt_use = total_unit_center

                    sheet.write(row, col, val, fmt_use)

                for k in grand:
                    grand[k] += t[k]

        # ==== SUM ====
        row += 1
        g = grand

        # Kiểm tra chia cho 0 trước khi thực hiện
        lecturer_ratio = g['lecturer'] / g['total'] if g['total'] != 0 else 0
        no_lect_ratio = g['no_lect'] / g['total'] if g['total'] != 0 else 0
        done_ratio = g['done'] / g['total'] if g['total'] != 0 else 0
        approved_ratio = g['approved'] / g['total'] if g['total'] != 0 else 0

        sum_data = [
            g['total'], g['lecturer'], g['no_lect'],
            lecturer_ratio, no_lect_ratio,
            g['done'], g['doing'], g['not'], done_ratio,
            g['approved'], g['sent'], g['not_eval'], approved_ratio
        ]

        sheet.merge_range(row, 0, row, 1, 'SUM', total_sum)
        for col in range(2, 15):
            val = sum_data[col - 2]
            if col in [5, 6, 10, 14]:
                fmt_use = total_sum_percent
            else:
                fmt_use = total_sum

            sheet.write(row, col, val, fmt_use)
