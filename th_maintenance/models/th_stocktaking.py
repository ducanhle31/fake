from datetime import timedelta

from odoo import fields, models, api
from odoo.exceptions import ValidationError
import io
import xlsxwriter


class ThStocktaking(models.Model):
    _name = 'th.stocktaking'
    _description = 'Kiểm kê'
    _inherit = ['mail.thread']

    name = fields.Char('Tên')
    th_category_id = fields.Many2one('maintenance.equipment.category', string="Nhóm thiết bị", required=True)
    th_report_template = fields.Selection('Mẫu báo cáo kiểm kê', related='th_category_id.th_report_template', readonly=True)
    th_stocktaking_date = fields.Date(string='Ngày kiểm kê', required=True)
    th_next_stocktaking_date = fields.Date(string='Ngày kiểm kê tiếp theo')
    th_equipment_in_stocktaking_ids = fields.One2many('th.equipment.in.stocktaking', 'th_stocktaking_id', string="Danh sách tài sản trong đợt kiểm kê")
    th_total_equipment_stocktaking = fields.Integer(string="Tổng tài sản kiểm kê")
    th_equipment_liquidation = fields.Integer(string="Tổng tài sản thanh lý")
    th_equipment_damaged = fields.Integer(string="Tổng tài sản hỏng")
    th_equipment_remaining = fields.Integer(string="Tổng tài sản còn lại")

    def compute_amount_of_assets(self):
        if self.th_category_id:
            """Query tổng tài sản kiểm kê"""
            self.env.cr.execute("""
                SELECT COUNT(*)
                FROM maintenance_equipment
                WHERE category_id = %s AND active = TRUE
            """, (self.th_category_id.id,))

            self.th_total_equipment_stocktaking = self.env.cr.fetchone()[0]

            """Query tổng tài sản thanh lý"""
            self.env.cr.execute("""
                SELECT COUNT(*)
                FROM maintenance_equipment
                WHERE category_id = %s AND th_equipment_states = %s AND active = TRUE
            """, (self.th_category_id.id, 'disposed'))

            self.th_equipment_liquidation = self.env.cr.fetchone()[0]

            """Query tổng tài sản hỏng"""
            self.env.cr.execute("""
                SELECT COUNT(*)
                FROM maintenance_equipment
                WHERE category_id = %s AND th_equipment_states = %s AND active = TRUE
            """, (self.th_category_id.id, 'damaged'))

            self.th_equipment_damaged = self.env.cr.fetchone()[0]

            """Tổng tài sản còn lại"""
            self.th_equipment_remaining = (
                    self.th_total_equipment_stocktaking -
                    self.th_equipment_liquidation -
                    self.th_equipment_damaged
            )

    def _update_equipment_in_stocktaking(self):
        """ Hàm kiểm tra các loại tài sản theo nhóm thiết bị """
        for rec in self:
            # Xóa các bản ghi cũ để tránh trùng lặp
            rec.th_equipment_in_stocktaking_ids.unlink()

            # Query danh sách thiết bị theo category_id và active = TRUE
            self.env.cr.execute("""
                SELECT id FROM maintenance_equipment 
                WHERE category_id = %s AND active = TRUE
            """, (rec.th_category_id.id,))

            equipment_ids = [row[0] for row in self.env.cr.fetchall()]  # Lấy danh sách ID thiết bị

            # Chuẩn bị dữ liệu để thêm vào m2m field
            equipment_data = [(0, 0, {
                'th_equipment': eq_id,
                'th_stocktaking_id': rec.id
            }) for eq_id in equipment_ids]

            # Gán dữ liệu mới vào m2m field
            rec.th_equipment_in_stocktaking_ids = equipment_data

    @api.model
    def create(self, vals_list):
        res = super().create(vals_list)
        res.name = 'Đợt kiểm kê ngày ' + vals_list.get('th_stocktaking_date', False)
        return res

    @api.constrains('th_stocktaking_date', 'th_next_stocktaking_date')
    def _check_next_stocktaking_date(self):
        for record in self:
            if record.th_next_stocktaking_date and record.th_next_stocktaking_date <= record.th_stocktaking_date:
                raise ValidationError("Ngày kiểm kê tiếp theo phải lớn hơn Ngày kiểm kê.")

    def action_compute_assets(self):
        """Button chạy 2 hàm kiểm kê tài sản và số lượng"""
        for rec in self:
            rec._update_equipment_in_stocktaking()
            rec.compute_amount_of_assets()

    @api.model
    def cron_send_stocktaking_reminder(self):
        #Cron job send mail
        today = fields.Date.today()
        #Send mail trước ngày kiem ke tiep theo 3 ngày
        date_stoking = today + timedelta(days=3)

        stocktakings = self.search([
            ('th_next_stocktaking_date', '=', date_stoking),
        ])

        template = self.env.ref('th_maintenance.email_template_stocktaking')

        for equip in stocktakings:
            if template:
                ctx = {
                    'email_to': equip.create_uid.partner_id.email,
                    'category_equip': equip.th_category_id.name,
                    'date' : equip.th_stocktaking_date,
                    'next_date': equip.th_next_stocktaking_date
                }
                template.with_context(ctx).send_mail(equip.id, force_send=True)

    def action_export_report(self):
        self.ensure_one()
        if not self.th_report_template:
            raise ValidationError("Nhóm thiết bị chưa cấu hình mẫu báo cáo.")
        elif self.th_report_template == 'computer':
            return self._export_computer_report()
        elif self.th_report_template == 'sim':
            return self._export_sim_report()
        elif self.th_report_template == 'other':
            return self._export_other_report()
        else:
            raise ValidationError("Mẫu báo cáo không hợp lệ.")

    ''' ===== EXPORT: COMPUTER ===== '''
    def _export_computer_report(self):
        self.ensure_one()
        if not self.th_equipment_in_stocktaking_ids:
            raise ValidationError("Danh sách tài sản trong đợt kiểm kê trống.")

        equipment_recs = self.th_equipment_in_stocktaking_ids.mapped('th_equipment').exists()

        # map label selection cho trạng thái
        st_field = self.env['maintenance.equipment']._fields.get('th_equipment_states')
        st_map = dict(st_field.selection) if st_field and st_field.selection else {}

        # Hàm viết Thông số kỹ thuật
        def _spec_text(eq):
            specs = getattr(eq, 'th_latest_update_specification_ids', self.env['th.equipment.update'])
            parts = []
            for s in specs:
                t = getattr(s, 'th_specification_type', False) or ""
                line = getattr(s, 'th_specification_line_id', False)
                type_name = t.name if t else ""
                line_name = line.name if line else ""
                if t or line_name:
                    parts.append(f"{type_name}: {line_name}".strip(": ").strip())
            return "; ".join([p for p in parts if p])

        # Hàm viết Tình trạng
        def _maintenance_text(eq):
            flags = []
            if getattr(eq, 'th_is_maintenanced', False):
                flags.append("Đang bảo trì")
            if getattr(eq, 'th_is_repaired', False):
                flags.append("Đang sửa chữa")
            return ", ".join(flags)

        # Hàm xử lý trường Many2many
        def _m2m_names(rec, field_name):
            rs = getattr(rec, field_name, self.env['ir.model'])
            try:
                return ", ".join(rs.mapped('name'))
            except Exception:
                return ""

        # ===== workbook =====
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Kiem ke may tinh')

        # widths (A..O)
        widths = [5, 20, 18, 5, 40, 14, 14, 14, 14, 14, 20, 18, 15, 18, 14]
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)

        # formats
        bold = wb.add_format({'bold': 1, 'valign': 'vcenter'})
        center_italic = wb.add_format({'italic': 1, 'align': 'center', 'valign': 'vcenter'})
        center_bold = wb.add_format({'bold': 1, 'align': 'center', 'valign': 'vcenter'})
        yellow_hdr = wb.add_format(
            {'bold': 1, 'bg_color': '#FFD966', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
        yellow_footer_num = wb.add_format(
            {'bold': True, 'bg_color': '#FFD966', 'border': 1, 'num_format': '#,##0', 'valign': 'vcenter'})
        yellow_footer = wb.add_format({'bold': True, 'bg_color': '#FFD966', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
        cell = wb.add_format({'border': 1, 'valign': 'vcenter', 'text_wrap': True})
        cell_center = wb.add_format({'border': 1, 'valign': 'vcenter', 'align': 'center'})
        money = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': '#,##0'})
        date_fmt = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': 'dd/mm/yyyy'})

        # ===== header top =====
        st_date = self.th_stocktaking_date
        st_date_str = st_date.strftime('%d/%m/%Y') if st_date else ""

        ws.write(1, 1, "CÔNG TY CỔ PHẦN TƯ VẤN DỊCH VỤ ĐÀO TẠO AUM VIỆT NAM", bold)
        ws.write(1, 12, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", center_bold)
        ws.write(2, 12, "Độc lập – Tự do – Hạnh phúc", center_bold)
        ws.write(4, 4, f"KIỂM KÊ ĐỊNH KỲ MÁY TÍNH - NGÀY KIỂM KÊ: {st_date_str}", bold)

        # ===== table header (row 8-9 => index 7-8) =====
        r1 = 7
        r2 = 8

        ws.set_row(r1, 22)
        ws.set_row(r2, 22)

        # merge groups
        ws.merge_range(r1, 0, r1, 2, "TÀI SẢN", yellow_hdr)
        ws.merge_range(r1, 3, r1, 6, "NHẬP", yellow_hdr)
        ws.merge_range(r1, 7, r1, 13, f"Hiện tại ngày {st_date_str}", yellow_hdr)
        ws.write(r1, 14, "", yellow_hdr)

        headers = [
            "STT", "Nhóm tài sản", "Mã tài sản", "SL", "Thông số kỹ thuật", "Ngày mua", "Giá vốn", "Ngày bàn giao",
            "Trạng thái", "Mã nhân viên", "Tên nhân viên", "Tình trạng", "Khu vực", "Phòng/ban", "Ghi chú"
        ]
        for c, t in enumerate(headers):
            ws.write(r2, c, t, yellow_hdr)

        # ===== body =====
        start_row = 9
        total_cost = 0
        for idx, eq in enumerate(equipment_recs, start=1):
            r = start_row + (idx - 1)

            # values
            group_name = self.th_category_id.name or ""
            default_code = getattr(eq, 'th_default_code', False) or ""
            purchase_date = getattr(eq, 'th_purchase_date', False)
            cost_val = getattr(eq, 'cost', 0) or 0
            assign_date = getattr(eq, 'assign_date', False)
            state_key = getattr(eq, 'th_equipment_states', False) or ""
            state_label = st_map.get(state_key, state_key)

            emp_code = getattr(eq, 'th_employee_code', False) or ""
            employee = getattr(eq, 'employee_id', False)
            emp_name = employee.name if employee else ""

            maint_txt = _maintenance_text(eq)
            location_txt = _m2m_names(eq, 'th_location_tag_ids')
            dept = getattr(eq, 'department_id', False)
            dept_name = dept.name if dept else ""

            # write cells
            ws.write_number(r, 0, idx, cell_center)  # STT
            ws.write(r, 1, group_name, cell)         # Nhóm TS
            ws.write(r, 2, default_code, cell)       # Mã TS
            ws.write_number(r, 3, 1, cell_center)    # SL
            ws.write(r, 4, _spec_text(eq), cell)     # Thông số

            # dates & money
            if purchase_date:
                ws.write_datetime(r, 5, fields.Date.to_date(purchase_date), date_fmt)
            else:
                ws.write(r, 5, "", cell)

            ws.write_number(r, 6, float(cost_val), money)  # Giá vốn

            if assign_date:
                ws.write_datetime(r, 7, fields.Date.to_date(assign_date), date_fmt)
            else:
                ws.write(r, 7, "", cell)

            ws.write(r, 8, state_label, cell)    # Trạng thái
            ws.write(r, 9, emp_code, cell)       # Mã NV
            ws.write(r, 10, emp_name, cell)      # Tên NV
            ws.write(r, 11, maint_txt, cell)     # Tình trạng
            ws.write(r, 12, location_txt, cell)  # Khu vực
            ws.write(r, 13, dept_name, cell)     # Phòng/ban
            ws.write(r, 14, "", cell)            # Ghi chú

            total_cost += float(cost_val)

        # ===== footer (tổng) =====
        footer_row = start_row + len(equipment_recs)
        ws.set_row(footer_row, 20)

        # tô nền vàng cả dòng footer để đúng yêu cầu
        for c in range(0, 15):
            ws.write(footer_row, c, "", yellow_footer)
        # D(x): tổng số lượng (= số dòng tài sản)
        ws.write_number(footer_row, 3, len(equipment_recs), yellow_footer)
        # G(x): tổng giá vốn
        ws.write_number(footer_row, 6, total_cost, yellow_footer_num)

        # ===== Ký kết =====
        sign_row = footer_row + 3
        ws.write(sign_row, 0, "XÁC NHẬN CỦA BLĐ CTY", bold)
        ws.write(sign_row, 5, "XÁC NHẬN CỦA CÁC CẤP QUẢN LÝ", center_bold)
        ws.merge_range(sign_row, 9, sign_row, 14, "XÁC NHẬN CỦA QUẢN LÝ HÀNH CHÍNH NHÂN SỰ", center_bold)
        ws.merge_range(sign_row - 1, 9, sign_row - 1, 14, "Hà Nội, ngày    tháng    năm 20    ", center_italic)
        ws.merge_range(sign_row + 1, 9, sign_row + 1, 10, "CB theo dõi", center_bold)
        ws.merge_range(sign_row + 1, 11, sign_row + 1, 12, "CB trưởng nhóm", center_bold)
        ws.merge_range(sign_row + 1, 13, sign_row + 1, 14, "Quản lý chung", center_bold)

        # ===== Xuất file =====
        wb.close()
        output.seek(0)
        date_filename = st_date.strftime('%d_%m_%Y') if st_date else fields.Date.today().strftime('%d_%m_%Y')
        filename = f"Kiem_ke_may_tinh_{date_filename}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=1',
            'target': 'self'
        }

    ''' ===== EXPORT: SIM ===== '''
    def _export_sim_report(self):
        self.ensure_one()
        if not self.th_equipment_in_stocktaking_ids:
            raise ValidationError("Danh sách tài sản trong đợt kiểm kê trống.")

        equipments = self.th_equipment_in_stocktaking_ids.mapped('th_equipment').exists()

        # map label selection cho trạng thái
        st_field = self.env['maintenance.equipment']._fields.get('th_equipment_states')
        st_map = dict(st_field.selection) if st_field and st_field.selection else {}

        def _normalize_str(val):
            if not val:
                return ""
            import unicodedata
            text = unicodedata.normalize('NFC', str(val))
            return " ".join(text.strip().lower().split())

        def _get_spec_val(eq, spec_names):
            if isinstance(spec_names, str):
                spec_names = [spec_names]
            spec_names_clean = {_normalize_str(s) for s in spec_names if s}

            specs = getattr(eq, 'th_latest_update_specification_ids', self.env['th.equipment.update'])
            for s in specs:
                t = getattr(s, 'th_specification_type', False)
                line = getattr(s, 'th_specification_line_id', False)
                t_name = _normalize_str(t.name) if t else ""
                if t_name in spec_names_clean and line:
                    return line.name or line.value or ""

            all_updates = getattr(eq, 'th_equipment_update_ids', self.env['th.equipment.update'])
            for u in all_updates:
                t = getattr(u, 'th_specification_type', False)
                line = getattr(u, 'th_specification_line_id', False)
                t_name = _normalize_str(t.name) if t else ""
                if t_name in spec_names_clean and line:
                    return line.name or line.value or ""

            if hasattr(eq, 'th_specification_private_ids'):
                for p in eq.th_specification_private_ids:
                    p_name = _normalize_str(p.specification_type_id.name) if p.specification_type_id else ""
                    if p_name in spec_names_clean:
                        return p.value or ""
            return ""

        # Hàm xử lý trường Many2many
        def _m2m_names(rec, field_name):
            rs = getattr(rec, field_name, self.env['ir.model'])
            try:
                return ", ".join(rs.mapped('name'))
            except Exception:
                return ""

        # ===== workbook =====
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Kiem ke SIM')

        # freeze header + phần đầu
        ws.freeze_panes(8, 0)  # cố định từ dòng 8 trở lên
        # column widths A–O
        widths = [5, 18, 14, 24, 18, 14, 18, 14, 20, 14, 24, 16, 15, 18, 15]
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)

        # formats
        bold = wb.add_format({'bold': 1, 'valign': 'vcenter'})
        center_bold = wb.add_format({'bold': 1, 'align': 'center', 'valign': 'vcenter'})
        center_italic = wb.add_format({'italic': 1, 'align': 'center', 'valign': 'vcenter'})
        hdr = wb.add_format({'bold': 1, 'bg_color': '#FFD966', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
        cell = wb.add_format({'border': 1, 'valign': 'vcenter', 'text_wrap': True})
        cell_center = wb.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        money = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': '#,##0'})
        date_fmt = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': 'dd/mm/yyyy'})

        # ===== phần đầu (giống mẫu computer) =====
        st_date = self.th_stocktaking_date
        date_display = st_date.strftime('%d/%m/%Y') if st_date else ''
        date_filename = st_date.strftime('%d_%m_%Y') if st_date else ''

        ws.write(1, 1, "CÔNG TY CỔ PHẦN TƯ VẤN DỊCH VỤ ĐÀO TẠO AUM VIỆT NAM", bold)
        ws.write(1, 12, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", center_bold)
        ws.write(2, 12, "Độc lập – Tự do – Hạnh phúc", center_bold)
        ws.write(
            4, 4,
            f"KIỂM KÊ ĐỊNH KỲ SIM BỘ PHẬN ..... - NGÀY KIỂM KÊ: {date_display}",
            bold
        )

        # ===== header bảng (row 7) =====
        headers = [
            "STT", "Số điện thoại", "Loại SIM", "Tính năng gói cước",
            "Trạng thái", "Ngày mua", "Ngày nhận bàn giao",
            "Giá trị", "Trạng thái chi tiết", "Mã nhân sự", "Người sử dụng",
            "Gọi/Hotline", "Khu vực", "Bộ phận", "Ký nhận"
        ]

        header_row = 7
        ws.set_row(header_row, 22)
        for col, h in enumerate(headers):
            ws.write(header_row, col, h, hdr)

        # ===== body =====
        start_row = header_row + 1
        for idx, eq in enumerate(equipments, start=1):
            r = start_row + idx - 1

            # values
            default_code = getattr(eq, 'th_default_code', False) or ""
            purchase_date = getattr(eq, 'th_purchase_date', False)
            cost_val = getattr(eq, 'cost', 0) or 0
            assign_date = getattr(eq, 'assign_date', False)
            state_key = getattr(eq, 'th_equipment_states', False) or ""
            state_label = st_map.get(state_key, state_key)

            emp_code = getattr(eq, 'th_employee_code', False) or ""
            employee = getattr(eq, 'employee_id', False)
            emp_name = employee.name if employee else ""
            location_txt = _m2m_names(eq, 'th_location_tag_ids')
            dept = getattr(eq, 'department_id', False)
            dept_name = dept.display_name if dept else ""

            ws.write_number(r, 0, idx, cell_center)                            # STT
            ws.write(r, 1, default_code, cell)                                 # SĐT
            ws.write(r, 2, _get_spec_val(eq, ["Nhà mạng", "Loại SIM"]), cell)  # Loại SIM
            ws.write(r, 3, _get_spec_val(eq, ["Tính năng gói cước", "Gói cước"]), cell)  # Tính năng gói cước
            ws.write(r, 4, state_label, cell)                                  # Trạng thái

            if purchase_date:
                ws.write_datetime(r, 5, fields.Date.to_date(purchase_date), date_fmt)  # Ngày mua
            else:
                ws.write(r, 5, "", cell)
            if assign_date:
                ws.write_datetime(r, 6, fields.Date.to_date(assign_date), date_fmt)  # Ngày bàn giao
            else:
                ws.write(r, 6, "", cell)

            ws.write_number(r, 7, float(cost_val), money)  # Giá vốn
            ws.write(
                r, 8,
                eq.th_equipment_state_selection.name if eq.th_equipment_state_selection else "",  # Trạng thái chi tiết
                cell
            )
            ws.write(r, 9, emp_code, cell)      # Mã nhân sự
            ws.write(r, 10, emp_name, cell)     # Người sử dụng
            ws.write(r, 11, _get_spec_val(eq, ["Hotline/Gọi", "Gọi/Hotline", "Hotline", "Gọi"]), cell)  # Hotline
            ws.write(r, 12, location_txt, cell) # Khu vực
            ws.write(r, 13, dept_name, cell)    # Bộ phận
            ws.write(r, 14, "", cell)           # Ký nhận

        # ===== ký kết (giống mẫu computer) =====
        sign_row = start_row + len(equipments) + 2

        ws.merge_range(sign_row - 1, 9, sign_row - 1, 14, "Hà Nội, ngày    tháng    năm 20    ", center_italic)
        ws.write(sign_row, 0, "XÁC NHẬN CỦA BLĐ CTY", bold)
        ws.write(sign_row, 6, "XÁC NHẬN CỦA CÁC CẤP QUẢN LÝ", center_bold)
        ws.merge_range(sign_row, 9, sign_row, 14, "XÁC NHẬN CỦA QUẢN LÝ HÀNH CHÍNH NHÂN SỰ", center_bold)
        role_row = sign_row + 1
        ws.merge_range(role_row, 9, role_row, 10, "CB theo dõi", center_bold)
        ws.merge_range(role_row, 11, role_row, 12, "CB trưởng nhóm", center_bold)
        ws.merge_range(role_row, 13, role_row, 14, "Quản lý chung", center_bold)
        # ws.set_row(role_row, 30)

        # ===== export =====
        wb.close()
        output.seek(0)
        filename = f"Kiem_ke_SIM_{date_filename}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    def _export_other_report(self):
        self.ensure_one()
        if not self.th_equipment_in_stocktaking_ids:
            raise ValidationError("Danh sách tài sản trong đợt kiểm kê trống.")

        equipments = self.th_equipment_in_stocktaking_ids.mapped('th_equipment').exists()

        # Hàm viết Thông số kỹ thuật
        def _spec_text(eq):
            specs = getattr(eq, 'th_latest_update_specification_ids', self.env['th.equipment.update'])
            parts = []
            for s in specs:
                t = getattr(s, 'th_specification_type', False) or ""
                line = getattr(s, 'th_specification_line_id', False)
                type_name = t.name if t else ""
                line_name = line.name if line else ""
                if t or line_name:
                    parts.append(f"{type_name}: {line_name}".strip(": ").strip())
            return "; ".join([p for p in parts if p])

        # ===== workbook =====
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {'in_memory': True})
        ws = wb.add_worksheet('Kiem ke tai san khac')

        # freeze phần đầu + header
        ws.freeze_panes(8, 0)

        # column widths A–T (20 cột)
        widths = [
            5, 16, 22, 38, 14, 12, 14,  # A–G
            8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8,  # H-R
            10, 8  # S–T
        ]
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)

        # formats
        bold = wb.add_format({'bold': 1, 'valign': 'vcenter'})
        center_bold = wb.add_format({'bold': 1, 'align': 'center', 'valign': 'vcenter'})
        center_italic = wb.add_format({'italic': 1, 'align': 'center', 'valign': 'vcenter'})
        hdr = wb.add_format({'bold': 1, 'bg_color': '#FFD966', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
        cell = wb.add_format({'border': 1, 'valign': 'vcenter', 'text_wrap': True})
        cell_center = wb.add_format({'border': 1, 'align': 'center', 'valign': 'vcenter'})
        money = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': '#,##0'})
        date_fmt = wb.add_format({'border': 1, 'valign': 'vcenter', 'num_format': 'dd/mm/yyyy'})
        footer_num = wb.add_format({'bold': 1, 'bg_color': '#FFD966', 'border': 1, 'align': 'center', 'valign': 'vcenter'})
        footer_money = wb.add_format({'bold': 1, 'bg_color': '#FFD966', 'border': 1, 'num_format': '#,##0', 'valign': 'vcenter'})

        # ===== phần đầu =====
        st_date = self.th_stocktaking_date
        date_display = st_date.strftime('%d/%m/%Y') if st_date else ''
        date_filename = st_date.strftime('%d_%m_%Y') if st_date else ''

        ws.write(1, 1, "CÔNG TY CỔ PHẦN TƯ VẤN DỊCH VỤ ĐÀO TẠO AUM VIỆT NAM", bold)
        ws.write(1, 12, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", center_bold)
        ws.write(2, 12, "Độc lập – Tự do – Hạnh phúc", center_bold)
        ws.write(4, 4, f"KIỂM KÊ ĐỊNH KỲ TÀI SẢN KHÁC - NGÀY KIỂM KÊ: {date_display}", bold)

        # ===== header (row 8) =====
        header_row = 7
        headers = [
            "STT", "Mã tài sản", "Tên tài sản", "Thông số kỹ thuật", "Giá vốn", "Ngày mua", "Ngày bàn giao",
            "Tầng 1", "Tầng 2", "Tầng 3", "Tầng 4", "Tầng 5", "Tầng 6", "Tầng 7", "Tầng 8",
            "Họp 1", "Họp 2", "Kho", "Số lượng", "Hỏng"
        ]
        ws.set_row(header_row, 22)
        for col, text in enumerate(headers):
            ws.write(header_row, col, text, hdr)

        # mapping used_room -> column
        room_cols = {
            't1': 7,
            't2': 8,
            't3': 9,
            't4': 10,
            't5': 11,
            't6': 12,
            't7': 13,
            't8': 14,
            'h1': 15,
            'h2': 16,
            'kho': 17,
        }

        # ===== body =====
        start_row = header_row + 1
        total_cost = 0

        for idx, eq in enumerate(equipments, start=1):
            r = start_row + idx - 1

            # values
            default_code = getattr(eq, 'th_default_code', False) or ""
            eq_name = getattr(eq, 'name', False) or ""
            purchase_date = getattr(eq, 'th_purchase_date', False)
            cost_val = getattr(eq, 'cost', 0) or 0
            assign_date = getattr(eq, 'assign_date', False)

            ws.write_number(r, 0, idx, cell_center)         # STT
            ws.write(r, 1, default_code, cell)              # Mã TS
            ws.write(r, 2, eq_name, cell)                   # Tên TS
            ws.write(r, 3, _spec_text(eq), cell)            # Thông số kỹ thuật
            ws.write_number(r, 4, float(cost_val), money)   # Giá vốn
            if purchase_date:
                ws.write_datetime(r, 5, fields.Date.to_date(purchase_date), date_fmt) # Ngày mua
            else:
                ws.write(r, 5, "", cell)
            if assign_date:
                ws.write_datetime(r, 6, fields.Date.to_date(assign_date), date_fmt)  # Ngày bàn giao
            else:
                ws.write(r, 6, "", cell)

            # clear room columns
            for c in room_cols.values():
                ws.write(r, c, "", cell_center)
            # đánh dấu X theo th_used_room
            if eq.th_used_room in room_cols:
                ws.write(r, room_cols[eq.th_used_room], "X", cell_center)   # Đánh dấu X tầng

            ws.write_number(r, 18, 1, cell_center)  # Số lượng
            ws.write(r, 19, "X" if eq.th_equipment_states == 'damaged' else "", cell_center) # Hỏng?

            total_cost += eq.cost or 0

        # ===== footer =====
        footer_row = start_row + len(equipments)
        for c in range(20):
            ws.write(footer_row, c, "", footer_num)

        ws.write_number(footer_row, 4, total_cost, footer_money)  # tổng giá vốn
        ws.write_number(footer_row, 18, len(equipments), footer_num)  # tổng SL

        # ===== ký kết =====
        sign_row = footer_row + 3

        ws.merge_range(sign_row - 1, 9, sign_row - 1, 19, "Hà Nội, ngày    tháng    năm 20    ", center_italic)
        ws.write(sign_row, 0, "XÁC NHẬN CỦA BLĐ CTY", bold)
        ws.write(sign_row, 5, "XÁC NHẬN CỦA CÁC CẤP QUẢN LÝ", center_bold)
        ws.merge_range(sign_row, 9, sign_row, 19, "XÁC NHẬN CỦA QUẢN LÝ HÀNH CHÍNH NHÂN SỰ", center_bold)
        role_row = sign_row + 1
        ws.merge_range(role_row, 9, role_row, 11, "CB theo dõi", center_bold)
        ws.merge_range(role_row, 12, role_row, 14, "CB trưởng nhóm", center_bold)
        ws.merge_range(role_row, 15, role_row, 19, "Quản lý chung", center_bold)

        # ===== export =====
        wb.close()
        output.seek(0)
        filename = f"Kiem_ke_tai_san_khac_{date_filename}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'res_model': self._name,
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }




class ThEquipment(models.Model):
    _name = 'th.equipment.in.stocktaking'
    _description = 'Tài sản trong bảng kiểm kê'
    _inherit = ['mail.thread']

    th_stocktaking_id = fields.Many2one('th.stocktaking', string="Đợt kiểm kê")
    th_equipment = fields.Many2one('maintenance.equipment', string="Tài sản")
    th_assign_date = fields.Date(related='th_equipment.assign_date', string="Ngày bàn giao")
    th_purchase_date = fields.Date(related='th_equipment.th_purchase_date', string="Ngày nhập")
    th_cost = fields.Float(related='th_equipment.cost', string="Giá mua")
    th_employee_id = fields.Many2one(related='th_equipment.employee_id', string="Nhân viên sử dụng")
    th_equipment_states = fields.Selection([
        ('stock', 'Tồn Kho'),
        ('borrowed', 'Cấp Mượn'),
        ('assigned', 'Bàn Giao SD'),
        ('damaged', 'Hỏng'),
        ('pending_disposal', 'Chờ Thanh Lý'),
        ('disposed', 'Thanh Lý'),
        ('canceled', 'Hủy')
    ], string="Trạng thái thiết bị", tracking=True, related='th_equipment.th_equipment_states')
    th_department_id = fields.Many2one(related='th_equipment.department_id', string="Phòng/ban sử dụng")
    # th_sim_type = fields.Selection([
    #     ('borrowed', 'SIM mượn'),
    #     ('used', 'SIM đã sử dụng')
    # ], string="Phân loại SIM", related='th_equipment.th_sim_type')


import base64
