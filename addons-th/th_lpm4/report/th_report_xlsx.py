# -*- coding: utf-8 -*-
import pytz
from datetime import datetime, time
from odoo import models, fields, api, _

class ThLpm4ReportXlsx(models.AbstractModel):
    _name = 'report.th_lpm4.report_lpm4_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'Báo cáo XLSX Quản lý Hợp đồng & Thanh toán LPM4'

    def _get_security_domain(self, model_name):
        """Phân quyền dữ liệu theo Role LPM4 & Đội nhóm LPM3:
        - Admin & Quản lý trung tâm: Xem toàn bộ dữ liệu
        - Quản lý nhóm: Chỉ xem dữ liệu của nhân viên thuộc đội nhóm do mình quản lý tại LPM3
        - Khác: Không có quyền
        """
        user = self.env.user
        is_admin = (
            user.id == 1
            or user.has_group('base.group_system')
            or user.has_group('th_lpm4.group_lpm4_admin')
            or user.has_group('th_lpm3.group_lpm3_admin')
        )
        is_center_mgr = (
            (user.has_group('th_lpm4.group_lpm4_manager') and user.has_group('th_lpm4.group_lpm4_view_all'))
            or user.has_group('th_lpm3.group_lpm3_center_manager')
        )
        is_team_mgr = (
            user.has_group('th_lpm4.group_lpm4_manager')
            or user.has_group('th_lpm3.group_lpm3_team_manager')
        )

        if is_admin or is_center_mgr:
            return []
        elif is_team_mgr or ('th.lpm3.team' in self.env and self.env['th.lpm3.team'].sudo().search_count([('th_manager_id', '=', user.id)]) > 0):
            subordinate_ids = []
            if 'th.lpm3.team' in self.env:
                team_model = self.env['th.lpm3.team'].sudo()
                my_teams = team_model.search([('th_manager_id', '=', user.id)])
                if my_teams:
                    team_model.flush_model(['th_member_ids'])
                    self.env.cr.execute("SELECT DISTINCT user_id FROM th_lpm3_team_users_rel WHERE team_id IN %s", (tuple(my_teams.ids),))
                    raw_sub = [r[0] for r in self.env.cr.fetchall()]
                    all_manager_ids = set(team_model.search([('th_manager_id', '!=', False)]).mapped('th_manager_id').ids)
                    all_manager_ids.add(1)
                    subordinate_ids = [uid for uid in raw_sub if uid not in all_manager_ids]

            if model_name == 'th.lpm4.contract':
                return ['|', '|',
                        ('th_primary_assignee_id', 'in', subordinate_ids),
                        ('th_manager_id', '=', user.id),
                        ('th_assignee_1_ids', 'in', [user.id])]
            elif model_name == 'th.lpm4.payment':
                return ['|', '|',
                        ('th_primary_assignee_id', 'in', subordinate_ids),
                        ('th_manager_id', '=', user.id),
                        ('th_assignee_1_ids', 'in', [user.id])]
        return [('id', '=', -1)]

    def _get_utc_date_domain(self, wizard, field_name='create_date'):
        """Chuyển đổi khoảng ngày lọc (Date) từ múi giờ người dùng sang múi giờ UTC (Datetime)
        để truy vấn chính xác từ 00:00:00 của ngày bắt đầu đến 23:59:59 của ngày kết thúc theo giờ địa phương.
        """
        domain = []
        try:
            user_tz = pytz.timezone(self.env.user.tz or 'Asia/Ho_Chi_Minh')
        except Exception:
            user_tz = pytz.timezone('Asia/Ho_Chi_Minh')

        if wizard.th_date_from:
            dt_from = user_tz.localize(datetime.combine(wizard.th_date_from, time(0, 0, 0)))
            dt_from_utc = dt_from.astimezone(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S')
            domain.append((field_name, '>=', dt_from_utc))

        if wizard.th_date_to:
            dt_to = user_tz.localize(datetime.combine(wizard.th_date_to, time(23, 59, 59)))
            dt_to_utc = dt_to.astimezone(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S')
            domain.append((field_name, '<=', dt_to_utc))

        return domain

    def _get_lpm4_all_long_schools(self):
        """Lấy toàn bộ danh sách Trường (th.origin) hiện có trong LPM4 (Dài hạn),
        bao gồm cả các Vỏ dự án rỗng chưa có Hợp đồng / Phiếu thanh toán,
        không giới hạn theo phạm vi quản lý của người đăng nhập.
        """
        origin_ids = set()
        if 'th.lpm4.project' in self.env:
            projects = self.env['th.lpm4.project'].sudo().search([
                ('th_program_type', '=', 'long'),
                ('th_origin_id', '!=', False),
            ])
            origin_ids.update(projects.mapped('th_origin_id').ids)

        if 'th.lpm4.contract' in self.env:
            contracts = self.env['th.lpm4.contract'].sudo().search([
                ('th_contract_type', '=', 'long'),
                ('th_units_used_id', '!=', False),
            ])
            origin_ids.update(contracts.mapped('th_units_used_id').ids)

        if 'th.lpm4.payment' in self.env:
            payments = self.env['th.lpm4.payment'].sudo().search([
                ('th_units_used_id', '!=', False),
            ])
            origin_ids.update(payments.mapped('th_units_used_id').ids)

        if origin_ids:
            return self.env['th.origin'].sudo().browse(list(origin_ids))
        return self.env['th.origin'].browse()

    def generate_xlsx_report(self, workbook, data, objects):
        wizard = objects[0]

        # ==== BẢNG MÀU & ĐỊNH DẠNG CHUẨN AUM ====
        def create_fmt(**kw):
            base = {'border': 1, 'valign': 'vcenter', 'font_name': 'Calibri'}
            base.update(kw)
            return workbook.add_format(base)

        title_fmt = workbook.add_format({
            'font_name': 'Calibri', 'font_size': 14, 'bold': True, 'align': 'left', 'valign': 'vcenter'
        })

        header_peach = create_fmt(bold=True, align='center', fg_color='#FCE4D6', text_wrap=True, font_size=10)
        header_blue = create_fmt(bold=True, align='center', fg_color='#D9E1F2', text_wrap=True, font_size=10)
        header_cyan = create_fmt(bold=True, align='center', fg_color='#A0CFD5', text_wrap=True, font_size=10)
        header_gray = create_fmt(bold=True, align='center', fg_color='#E9EEF4', text_wrap=True, font_size=10)
        header_white = create_fmt(bold=True, align='center', fg_color='#FFFFFF', text_wrap=True, font_size=10)

        cell_text = create_fmt(align='left', font_size=10)
        cell_center = create_fmt(align='center', font_size=10)
        cell_center_level = create_fmt(align='center', valign='vcenter', font_size=10)
        cell_num = create_fmt(align='center', num_format='#,##0', font_size=10)

        subtotal_text = create_fmt(bold=True, align='left', fg_color='#F2F2F2', font_size=10)
        subtotal_num = create_fmt(bold=True, align='center', fg_color='#F2F2F2', num_format='#,##0', font_size=10)
        subtotal_cyan_text = create_fmt(bold=True, align='left', fg_color='#DAEDF1', font_size=10)
        subtotal_cyan_num = create_fmt(bold=True, align='center', fg_color='#DAEDF1', num_format='#,##0', font_size=10)

        total_text = create_fmt(bold=True, align='center', fg_color='#BDD7EE', font_size=10)
        total_num = create_fmt(bold=True, align='center', fg_color='#BDD7EE', num_format='#,##0', font_size=10)
        total_cyan_text = create_fmt(bold=True, align='left', fg_color='#A0CFD5', font_size=10)
        total_cyan_num = create_fmt(bold=True, align='center', fg_color='#A0CFD5', num_format='#,##0', font_size=10)

        formats = {
            'title': title_fmt,
            'header_peach': header_peach,
            'header_blue': header_blue,
            'header_cyan': header_cyan,
            'header_gray': header_gray,
            'header_white': header_white,
            'cell_text': cell_text,
            'cell_center': cell_center,
            'cell_center_level': cell_center_level,
            'cell_num': cell_num,
            'subtotal_text': subtotal_text,
            'subtotal_num': subtotal_num,
            'subtotal_cyan_text': subtotal_cyan_text,
            'subtotal_cyan_num': subtotal_cyan_num,
            'total_text': total_text,
            'total_num': total_num,
            'total_cyan_text': total_cyan_text,
            'total_cyan_num': total_cyan_num,
        }

        # Điều phối xuất theo mẫu đã chọn
        report_type = wizard.th_report_type
        if report_type in ('all', 'm01'):
            self._render_report_m01(workbook, wizard, formats)
        if report_type in ('all', 'm02'):
            self._render_report_m02(workbook, wizard, formats)
        if report_type in ('all', 'm03'):
            self._render_report_m03(workbook, wizard, formats)
        if report_type in ('all', 'm04'):
            self._render_report_m04(workbook, wizard, formats)
        if report_type in ('all', 'm05'):
            self._render_report_m05(workbook, wizard, formats)

    # -------------------------------------------------------------------------
    # MẪU 01: BÁO CÁO TỔNG QUAN HĐ DÀI HẠN THEO NHÂN SỰ PHỤ TRÁCH
    # -------------------------------------------------------------------------
    def _render_report_m01(self, workbook, wizard, fmt):
        sheet = workbook.add_worksheet('M01 - HĐ Dài hạn (Nhân sự)')
        sheet.set_column('A:A', 26)
        sheet.set_column('B:P', 10)

        # Tiêu đề
        sheet.set_row(0, 30)
        sheet.write('A1', 'Báo cáo tổng quan số lượng hợp đồng theo nhân sự phụ trách (Chương trình dài hạn)', fmt['title'])

        # Lấy danh sách Level Dài hạn (HĐ00 -> HĐ10)
        levels = self.env['th.lpm4.level'].search([('th_program_type', '=', 'long')], order='th_sequence')
        col_count = len(levels)

        # Dòng 2 & 3: Header
        sheet.set_row(1, 22)
        sheet.set_row(2, 22)
        sheet.merge_range(1, 0, 2, 0, 'Nhân sự phụ trách 01', fmt['header_peach'])
        sheet.merge_range(1, 1, 1, col_count, 'Hợp đồng', fmt['header_white'])
        sheet.merge_range(1, col_count + 1, 2, col_count + 1, 'Tổng', fmt['header_white'])

        for idx, lvl in enumerate(levels):
            sheet.write(2, idx + 1, lvl.th_name or lvl.th_code.upper(), fmt['header_white'])

        # Dữ liệu Hợp đồng Dài hạn
        domain = [('th_contract_type', '=', 'long')]
        domain += self._get_security_domain('th.lpm4.contract')
        domain += self._get_utc_date_domain(wizard)
        if wizard.th_origin_ids:
            domain.append(('th_units_used_id', 'in', wizard.th_origin_ids.ids))
        if wizard.th_user_ids:
            domain += ['|', ('th_primary_assignee_id', 'in', wizard.th_user_ids.ids), ('th_assignee_1_ids', 'in', wizard.th_user_ids.ids)]

        contracts = self.env['th.lpm4.contract'].search(domain)

        # Gom nhóm theo nhân sự phụ trách chính (bao gồm cả nhân sự có 0 hợp đồng)
        base_users = wizard.th_user_ids or wizard.th_allowed_user_ids
        if not base_users:
            allowed_ids = wizard._get_allowed_user_ids()
            if allowed_ids:
                base_users = self.env['res.users'].sudo().browse(allowed_ids)

        user_map = {u: [] for u in base_users}
        no_assignee_contracts = self.env['th.lpm4.contract']

        for c in contracts:
            u = c.th_primary_assignee_id or (c.th_assignee_1_ids and c.th_assignee_1_ids[0])
            if u:
                if wizard.th_user_ids and u not in wizard.th_user_ids:
                    continue
                if wizard.th_allowed_user_ids and u not in wizard.th_allowed_user_ids:
                    continue
                if u not in user_map:
                    user_map[u] = []
                user_map[u].append(c)
            else:
                no_assignee_contracts |= c

        # Danh sách người dùng để hiển thị
        sorted_users = sorted(user_map.keys(), key=lambda u: u.name or '')
        row = 3
        col_totals = [0] * col_count
        grand_total = 0

        for u in sorted_users:
            sheet.set_row(row, 20)
            u_contracts = user_map[u]
            sheet.write(row, 0, u.name, fmt['cell_text'])
            u_total = 0
            for idx, lvl in enumerate(levels):
                cnt = sum(1 for c in u_contracts if c.th_level_id == lvl)
                sheet.write(row, idx + 1, cnt or 0, fmt['cell_num'])
                col_totals[idx] += cnt
                u_total += cnt

            sheet.write(row, col_count + 1, u_total, fmt['cell_num'])
            grand_total += u_total
            row += 1

        if no_assignee_contracts:
            sheet.set_row(row, 20)
            sheet.write(row, 0, 'Chưa phân công', fmt['cell_text'])
            u_total = 0
            for idx, lvl in enumerate(levels):
                cnt = sum(1 for c in no_assignee_contracts if c.th_level_id == lvl)
                sheet.write(row, idx + 1, cnt or 0, fmt['cell_num'])
                col_totals[idx] += cnt
                u_total += cnt
            sheet.write(row, col_count + 1, u_total, fmt['cell_num'])
            grand_total += u_total
            row += 1

        # Dòng Tổng
        sheet.set_row(row, 22)
        sheet.write(row, 0, 'Tổng', fmt['total_text'])
        for idx in range(col_count):
            sheet.write(row, idx + 1, col_totals[idx], fmt['total_num'])
        sheet.write(row, col_count + 1, grand_total, fmt['total_num'])

    # -------------------------------------------------------------------------
    # MẪU 02: BÁO CÁO CHI TIẾT TRẠNG THÁI LEVEL HĐ DÀI HẠN THEO TRƯỜNG
    # -------------------------------------------------------------------------
    def _render_report_m02(self, workbook, wizard, fmt):
        sheet = workbook.add_worksheet('M02 - HĐ Dài hạn (Trường)')
        sheet.set_column('A:A', 12)
        sheet.set_column('B:B', 32)
        sheet.set_column('C:Z', 10)

        sheet.set_row(0, 30)
        sheet.write('A1', 'Báo cáo chi tiết trạng thái hợp đồng chương trình dài hạn', fmt['title'])

        # Danh sách Đơn vị sử dụng (Trường)
        domain = [('th_contract_type', '=', 'long')]
        domain += self._get_security_domain('th.lpm4.contract')
        domain += self._get_utc_date_domain(wizard)
        if wizard.th_origin_ids:
            domain.append(('th_units_used_id', 'in', wizard.th_origin_ids.ids))
        if wizard.th_user_ids:
            domain += ['|', ('th_primary_assignee_id', 'in', wizard.th_user_ids.ids), ('th_assignee_1_ids', 'in', wizard.th_user_ids.ids)]

        contracts = self.env['th.lpm4.contract'].search(domain)

        # Lấy danh sách Trường từ wizard.th_origin_ids hoặc toàn bộ Trường hiện có trong LPM4 (bao gồm Vỏ dự án rỗng)
        if wizard.th_origin_ids:
            schools = wizard.th_origin_ids
        else:
            schools = self._get_lpm4_all_long_schools() | contracts.mapped('th_units_used_id')
            if not schools:
                crm_mod = self.env.ref('th_setup_parameters.th_crm_module', raise_if_not_found=False)
                if crm_mod:
                    schools = self.env['th.origin'].search([('th_module_ids', 'in', crm_mod.ids)], order='name')

        schools = schools.sorted(key=lambda s: s.th_code or s.name or '')
        school_count = len(schools)
        sheet.set_column(2, school_count + 2, 10)

        # Header Dòng 2
        sheet.set_row(1, 24)
        sheet.write(1, 0, 'Level', fmt['header_cyan'])
        sheet.write(1, 1, 'Trạng thái', fmt['header_cyan'])
        for idx, sch in enumerate(schools):
            sheet.write(1, idx + 2, sch.th_code or sch.name, fmt['header_cyan'])
        sheet.write(1, school_count + 2, 'Tổng', fmt['header_cyan'])

        # Lấy danh sách Level Dài hạn
        levels = self.env['th.lpm4.level'].search([('th_program_type', '=', 'long')], order='th_sequence')
        row = 2
        col_totals = [0] * school_count
        grand_total = 0

        for lvl in levels:
            states = lvl.th_state_ids.sorted('sequence')
            if not states:
                continue

            lvl_name = lvl.th_name or lvl.th_code.upper()

            # Trường hợp Level chỉ có 1 trạng thái con (như HĐ00, HĐ02B...): Chỉ xuất 1 dòng Tổng duy nhất
            if len(states) <= 1:
                sheet.set_row(row, 20)
                sheet.write(row, 0, lvl_name, fmt['cell_center_level'])
                sheet.write(row, 1, f"Tổng {lvl_name}", fmt['subtotal_cyan_text'])
                st = states[0]
                lvl_row_sum = 0
                for idx, sch in enumerate(schools):
                    cnt = sum(1 for c in contracts if c.th_level_id == lvl and (c.th_level_state_id == st or not c.th_level_state_id) and c.th_units_used_id == sch)
                    sheet.write(row, idx + 2, cnt or 0, fmt['subtotal_cyan_num'])
                    lvl_row_sum += cnt
                    col_totals[idx] += cnt
                sheet.write(row, school_count + 2, lvl_row_sum, fmt['subtotal_cyan_num'])
                grand_total += lvl_row_sum
                row += 1
            else:
                # Level có nhiều trạng thái: Xuất từng trạng thái rồi đến dòng Tổng, merge Cột A
                lvl_start_row = row
                lvl_totals = [0] * school_count
                lvl_grand = 0

                for st in states:
                    sheet.set_row(row, 20)
                    sheet.write(row, 1, st.name, fmt['cell_text'])

                    row_sum = 0
                    for idx, sch in enumerate(schools):
                        cnt = sum(1 for c in contracts if c.th_level_id == lvl and c.th_level_state_id == st and c.th_units_used_id == sch)
                        sheet.write(row, idx + 2, cnt or 0, fmt['cell_num'])
                        row_sum += cnt
                        lvl_totals[idx] += cnt

                    sheet.write(row, school_count + 2, row_sum, fmt['cell_num'])
                    lvl_grand += row_sum
                    row += 1

                # Dòng Tổng cho Level
                sheet.set_row(row, 20)
                sheet.write(row, 1, f"Tổng {lvl_name}", fmt['subtotal_cyan_text'])
                for idx in range(school_count):
                    sheet.write(row, idx + 2, lvl_totals[idx], fmt['subtotal_cyan_num'])
                    col_totals[idx] += lvl_totals[idx]

                sheet.write(row, school_count + 2, lvl_grand, fmt['subtotal_cyan_num'])
                grand_total += lvl_grand

                # Merge Cột A (Level) từ dòng trạng thái đầu tiên đến hết dòng Tổng Level
                sheet.merge_range(lvl_start_row, 0, row, 0, lvl_name, fmt['cell_center_level'])
                row += 1

        # Dòng Tổng cộng
        sheet.set_row(row, 24)
        sheet.write(row, 0, 'Tổng cộng', fmt['total_cyan_text'])
        sheet.write(row, 1, '', fmt['total_cyan_text'])
        for idx in range(school_count):
            sheet.write(row, idx + 2, col_totals[idx], fmt['total_cyan_num'])
        sheet.write(row, school_count + 2, grand_total, fmt['total_cyan_num'])


    # -------------------------------------------------------------------------
    # MẪU 03: BÁO CÁO TỔNG QUAN HĐ NGẮN HẠN THEO NHÂN SỰ PHỤ TRÁCH
    # -------------------------------------------------------------------------
    def _render_report_m03(self, workbook, wizard, fmt):
        sheet = workbook.add_worksheet('M03 - HĐ Ngắn hạn (Nhân sự)')
        sheet.set_column('A:A', 26)
        sheet.set_column('B:P', 10)

        sheet.set_row(0, 30)
        sheet.write('A1', 'Báo cáo tổng quan số lượng hợp đồng theo nhân sự phụ trách (Chương trình ngắn hạn)', fmt['title'])

        levels = self.env['th.lpm4.level'].search([('th_program_type', '=', 'short')], order='th_sequence')
        col_count = len(levels)

        sheet.set_row(1, 22)
        sheet.set_row(2, 22)
        sheet.merge_range(1, 0, 2, 0, 'Nhân sự phụ trách 01', fmt['header_peach'])
        sheet.merge_range(1, 1, 1, col_count, 'Hợp đồng', fmt['header_white'])
        sheet.merge_range(1, col_count + 1, 2, col_count + 1, 'Tổng', fmt['header_white'])

        for idx, lvl in enumerate(levels):
            sheet.write(2, idx + 1, lvl.th_name or lvl.th_code.upper(), fmt['header_white'])

        domain = [('th_contract_type', '=', 'short')]
        domain += self._get_security_domain('th.lpm4.contract')
        domain += self._get_utc_date_domain(wizard)
        if wizard.th_user_ids:
            domain += ['|', ('th_primary_assignee_id', 'in', wizard.th_user_ids.ids), ('th_assignee_1_ids', 'in', wizard.th_user_ids.ids)]

        contracts = self.env['th.lpm4.contract'].search(domain)

        # Gom nhóm theo nhân sự phụ trách chính (bao gồm cả nhân sự có 0 hợp đồng)
        base_users = wizard.th_user_ids or wizard.th_allowed_user_ids
        if not base_users:
            allowed_ids = wizard._get_allowed_user_ids()
            if allowed_ids:
                base_users = self.env['res.users'].sudo().browse(allowed_ids)

        user_map = {u: [] for u in base_users}
        no_assignee_contracts = self.env['th.lpm4.contract']

        for c in contracts:
            u = c.th_primary_assignee_id or (c.th_assignee_1_ids and c.th_assignee_1_ids[0])
            if u:
                if wizard.th_user_ids and u not in wizard.th_user_ids:
                    continue
                if wizard.th_allowed_user_ids and u not in wizard.th_allowed_user_ids:
                    continue
                if u not in user_map:
                    user_map[u] = []
                user_map[u].append(c)
            else:
                no_assignee_contracts |= c

        sorted_users = sorted(user_map.keys(), key=lambda u: u.name or '')
        row = 3
        col_totals = [0] * col_count
        grand_total = 0

        for u in sorted_users:
            sheet.set_row(row, 20)
            u_contracts = user_map[u]
            sheet.write(row, 0, u.name, fmt['cell_text'])
            u_total = 0
            for idx, lvl in enumerate(levels):
                cnt = sum(1 for c in u_contracts if c.th_level_id == lvl)
                sheet.write(row, idx + 1, cnt or 0, fmt['cell_num'])
                col_totals[idx] += cnt
                u_total += cnt

            sheet.write(row, col_count + 1, u_total, fmt['cell_num'])
            grand_total += u_total
            row += 1

        if no_assignee_contracts:
            sheet.set_row(row, 20)
            sheet.write(row, 0, 'Chưa phân công', fmt['cell_text'])
            u_total = 0
            for idx, lvl in enumerate(levels):
                cnt = sum(1 for c in no_assignee_contracts if c.th_level_id == lvl)
                sheet.write(row, idx + 1, cnt or 0, fmt['cell_num'])
                col_totals[idx] += cnt
                u_total += cnt
            sheet.write(row, col_count + 1, u_total, fmt['cell_num'])
            grand_total += u_total
            row += 1

        sheet.set_row(row, 22)
        sheet.write(row, 0, 'Tổng', fmt['total_text'])
        for idx in range(col_count):
            sheet.write(row, idx + 1, col_totals[idx], fmt['total_num'])
        sheet.write(row, col_count + 1, grand_total, fmt['total_num'])

    # -------------------------------------------------------------------------
    # MẪU 04: BÁO CÁO CHI TIẾT TRẠNG THÁI HĐ THEO DÒNG GIẢI PHÁP (NGẮN HẠN)
    # -------------------------------------------------------------------------
    def _render_report_m04(self, workbook, wizard, fmt):
        sheet = workbook.add_worksheet('M04 - HĐ Ngắn hạn (Dòng GP)')
        sheet.set_column('A:A', 14)
        sheet.set_column('B:Z', 18)

        sheet.set_row(0, 30)
        sheet.write('A1', 'Báo cáo chi tiết trạng thái Hợp đồng từng Dòng giải pháp (Chương trình ngắn hạn)', fmt['title'])

        domain = [('th_contract_type', '=', 'short')]
        domain += self._get_security_domain('th.lpm4.contract')
        domain += self._get_utc_date_domain(wizard)
        if wizard.th_user_ids:
            domain += ['|', ('th_primary_assignee_id', 'in', wizard.th_user_ids.ids), ('th_assignee_1_ids', 'in', wizard.th_user_ids.ids)]

        contracts = self.env['th.lpm4.contract'].search(domain)

        # Lấy danh sách Dòng giải pháp động từ dữ liệu và cấu hình
        solution_lines_set = set()
        for c in contracts:
            val = (c.th_solution_line or '').strip()
            if val:
                solution_lines_set.add(val)

        # Bổ sung danh mục master từ th.lpm3.solution.line nếu có
        if 'th.lpm3.solution.line' in self.env:
            master_lines = self.env['th.lpm3.solution.line'].search([]).mapped('name')
            for ml in master_lines:
                if ml:
                    solution_lines_set.add(ml.strip())

        # Nếu vẫn rỗng, đưa vào danh mục mẫu chuẩn
        if not solution_lines_set:
            solution_lines_set = {'Dinh dưỡng', 'Hỗ trợ PHCN', 'Làm đẹp', 'Nghệ thuật - Sáng tạo', 'Spa - Massage', 'Tâm lý', 'Thú cưng', 'Vận động', 'YHCT', 'YHHĐ', 'Chăm sóc nhà'}

        sorted_lines = sorted(list(solution_lines_set))
        line_count = len(sorted_lines)

        # Header Dòng 2
        sheet.set_row(1, 24)
        sheet.write(1, 0, 'Level', fmt['header_peach'])
        for idx, sl in enumerate(sorted_lines):
            sheet.write(1, idx + 1, sl, fmt['header_peach'])
        sheet.write(1, line_count + 1, 'Tổng', fmt['header_peach'])

        # Lấy danh sách Level Ngắn hạn
        levels = self.env['th.lpm4.level'].search([('th_program_type', '=', 'short')], order='th_sequence')
        row = 2
        col_totals = [0] * line_count
        grand_total = 0

        for lvl in levels:
            sheet.set_row(row, 20)
            sheet.write(row, 0, lvl.th_name or lvl.th_code.upper(), fmt['cell_center'])
            lvl_contracts = contracts.filtered(lambda c: c.th_level_id == lvl)
            row_sum = 0

            for idx, sl in enumerate(sorted_lines):
                cnt = sum(1 for c in lvl_contracts if (c.th_solution_line or '').strip() == sl)
                sheet.write(row, idx + 1, cnt or 0, fmt['cell_num'])
                row_sum += cnt
                col_totals[idx] += cnt

            sheet.write(row, line_count + 1, row_sum, fmt['cell_num'])
            grand_total += row_sum
            row += 1

        # Dòng Tổng cộng
        sheet.set_row(row, 24)
        sheet.write(row, 0, 'Tổng cộng', fmt['total_text'])
        for idx in range(line_count):
            sheet.write(row, idx + 1, col_totals[idx], fmt['total_num'])
        sheet.write(row, line_count + 1, grand_total, fmt['total_num'])

    # -------------------------------------------------------------------------
    # MẪU 05: BÁO CÁO CHI TIẾT TRẠNG THÁI LEVEL THANH TOÁN THEO TRƯỜNG (DÀI HẠN)
    # -------------------------------------------------------------------------
    def _render_report_m05(self, workbook, wizard, fmt):
        sheet = workbook.add_worksheet('M05 - Thanh toán Dài hạn')
        sheet.set_column('A:A', 12)
        sheet.set_column('B:B', 32)
        sheet.set_column('C:Z', 10)

        sheet.set_row(0, 30)
        sheet.write('A1', 'Báo cáo chi tiết trạng thái thanh toán (Chương trình dài hạn)', fmt['title'])

        domain = [('th_level_id', '!=', False)]
        domain += self._get_security_domain('th.lpm4.payment')
        domain += self._get_utc_date_domain(wizard)
        if wizard.th_origin_ids:
            domain.append(('th_units_used_id', 'in', wizard.th_origin_ids.ids))
        if wizard.th_user_ids:
            domain += ['|', ('th_primary_assignee_id', 'in', wizard.th_user_ids.ids), ('th_assignee_1_ids', 'in', wizard.th_user_ids.ids)]

        payments = self.env['th.lpm4.payment'].search(domain)

        if wizard.th_origin_ids:
            schools = wizard.th_origin_ids
        else:
            schools = self._get_lpm4_all_long_schools() | payments.mapped('th_units_used_id')
            if not schools:
                crm_mod = self.env.ref('th_setup_parameters.th_crm_module', raise_if_not_found=False)
                if crm_mod:
                    schools = self.env['th.origin'].search([('th_module_ids', 'in', crm_mod.ids)], order='name')

        schools = schools.sorted(key=lambda s: s.th_code or s.name or '')
        school_count = len(schools)
        sheet.set_column(2, school_count + 2, 10)

        # Header Dòng 2
        sheet.set_row(1, 24)
        sheet.write(1, 0, 'Level', fmt['header_cyan'])
        sheet.write(1, 1, 'Trạng thái', fmt['header_cyan'])
        for idx, sch in enumerate(schools):
            sheet.write(1, idx + 2, sch.th_code or sch.name, fmt['header_cyan'])
        sheet.write(1, school_count + 2, 'Tổng', fmt['header_cyan'])

        # Lấy danh sách Level Thanh toán Dài hạn (TT00 -> TT08)
        levels = self.env['th.lpm4.level'].search([('th_program_type', '=', 'payment_long')], order='th_sequence')
        row = 2
        col_totals = [0] * school_count
        grand_total = 0

        for lvl in levels:
            states = lvl.th_state_ids.sorted('sequence')
            if not states:
                continue

            lvl_name = lvl.th_name or lvl.th_code.upper()

            # Trường hợp Level chỉ có 1 trạng thái con: Chỉ xuất 1 dòng Tổng duy nhất
            if len(states) <= 1:
                sheet.set_row(row, 20)
                sheet.write(row, 0, lvl_name, fmt['cell_center_level'])
                sheet.write(row, 1, f"Tổng {lvl_name}", fmt['subtotal_cyan_text'])
                st = states[0]
                lvl_row_sum = 0
                for idx, sch in enumerate(schools):
                    cnt = sum(1 for p in payments if p.th_level_id == lvl and (p.th_level_state_id == st or not p.th_level_state_id) and p.th_units_used_id == sch)
                    sheet.write(row, idx + 2, cnt or 0, fmt['subtotal_cyan_num'])
                    lvl_row_sum += cnt
                    col_totals[idx] += cnt
                sheet.write(row, school_count + 2, lvl_row_sum, fmt['subtotal_cyan_num'])
                grand_total += lvl_row_sum
                row += 1
            else:
                # Level có nhiều trạng thái: Xuất từng trạng thái rồi đến dòng Tổng, merge Cột A
                lvl_start_row = row
                lvl_totals = [0] * school_count
                lvl_grand = 0

                for st in states:
                    sheet.set_row(row, 20)
                    sheet.write(row, 1, st.name, fmt['cell_text'])

                    row_sum = 0
                    for idx, sch in enumerate(schools):
                        cnt = sum(1 for p in payments if p.th_level_id == lvl and p.th_level_state_id == st and p.th_units_used_id == sch)
                        sheet.write(row, idx + 2, cnt or 0, fmt['cell_num'])
                        row_sum += cnt
                        lvl_totals[idx] += cnt

                    sheet.write(row, school_count + 2, row_sum, fmt['cell_num'])
                    lvl_grand += row_sum
                    row += 1

                # Dòng Tổng Level
                sheet.set_row(row, 20)
                sheet.write(row, 1, f"Tổng {lvl_name}", fmt['subtotal_cyan_text'])
                for idx in range(school_count):
                    sheet.write(row, idx + 2, lvl_totals[idx], fmt['subtotal_cyan_num'])
                    col_totals[idx] += lvl_totals[idx]

                sheet.write(row, school_count + 2, lvl_grand, fmt['subtotal_cyan_num'])
                grand_total += lvl_grand

                # Merge Cột A (Level) từ dòng trạng thái đầu tiên đến hết dòng Tổng Level
                sheet.merge_range(lvl_start_row, 0, row, 0, lvl_name, fmt['cell_center_level'])
                row += 1

        # Dòng Tổng cộng
        sheet.set_row(row, 24)
        sheet.write(row, 0, 'Tổng cộng', fmt['total_cyan_text'])
        sheet.write(row, 1, '', fmt['total_cyan_text'])
        for idx in range(school_count):
            sheet.write(row, idx + 2, col_totals[idx], fmt['total_cyan_num'])
        sheet.write(row, school_count + 2, grand_total, fmt['total_cyan_num'])

