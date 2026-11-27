from odoo import fields, models, _, api
from odoo.exceptions import ValidationError
import base64
import json
import io
import re


def _read_excel_data(file_bytes):
    """
    Hỗ trợ đọc file Excel đa định dạng (.xlsx bằng openpyxl, .xls bằng xlrd)
    Trả về danh sách các dòng dữ liệu (mỗi dòng là list)
    """
    rows = []
    # 1. Thử đọc .xlsx bằng openpyxl trước
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        sheet = wb.active
        for row in sheet.iter_rows(values_only=True):
            if row and any(cell is not None and str(cell).strip() != '' for cell in row):
                rows.append(list(row))
        if rows:
            return rows
    except Exception:
        pass

    # 2. Thử đọc .xls bằng xlrd
    try:
        import xlrd
        wb = xlrd.open_workbook(file_contents=file_bytes)
        sheet = wb.sheet_by_index(0)
        for i in range(sheet.nrows):
            row = sheet.row_values(i)
            if row and any(cell is not None and str(cell).strip() != '' for cell in row):
                rows.append(row)
        return rows
    except Exception as e:
        raise ValidationError(_('Không thể đọc file Excel (vui lòng kiểm tra định dạng .xlsx hoặc .xls): %s') % str(e))


def _find_lead_code_column(headers, sample_rows=None):
    """
    Tự động nhận diện cột chứa mã cơ hội (bắt buộc định dạng Cxxxxxxx)
    Trả về -1 nếu không tìm thấy cột mã cơ hội hợp lệ
    """
    for idx, h in enumerate(headers):
        if not h:
            continue
        h_norm = str(h).strip().lower()
        if any(ex in h_norm for ex in ['mã kh', 'ma kh', 'khách hàng', 'khach hang', 'mã sv', 'ma sv', 'sinh viên', 'sinh vien']):
            continue
        if 'mã cơ hội' in h_norm or 'ma co hoi' in h_norm or 'mã lead' in h_norm or 'ma lead' in h_norm or h_norm in ('cơ hội', 'co hoi', 'lead'):
            return idx

    for idx, h in enumerate(headers):
        if not h:
            continue
        h_norm = str(h).strip().lower()
        if any(ex in h_norm for ex in ['mã kh', 'ma kh', 'khách hàng', 'khach hang', 'mã sv', 'ma sv']):
            continue
        if 'cơ hội' in h_norm or 'co hoi' in h_norm or 'lead' in h_norm:
            return idx

    if sample_rows:
        lead_pattern = re.compile(r'^[Cc]\d{5,9}$', re.IGNORECASE)
        for c_idx in range(len(headers)):
            matches = 0
            total = 0
            for row in sample_rows[:15]:
                if c_idx < len(row) and row[c_idx]:
                    val = str(row[c_idx]).strip().split('.')[0]
                    total += 1
                    if lead_pattern.match(val):
                        matches += 1
            if total > 0 and (matches / total) >= 0.5:
                return c_idx

    return -1


class EnrollmentList(models.Model):
    _name = 'th.enrollment.list'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Danh sách khai giảng'

    READONLY_FIELD_STATES = {
        state: [('readonly', True)]
        for state in {'complete'}
    }

    name = fields.Char(string="Tên danh sách khai giảng", tracking=True)
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Nơi khai giảng", states=READONLY_FIELD_STATES, tracking=True)
    th_enrollment_list = fields.Binary(string="Danh sách khai giảng", states=READONLY_FIELD_STATES)
    th_admission_decision_id = fields.Many2one(
        comodel_name="th.admission.decision",
        string="Danh sách quyết định trúng tuyển",
        states=READONLY_FIELD_STATES,
        tracking=True
    )
    state = fields.Selection(
        selection=[('draft', 'Nháp'), ('complete', 'Hoàn thành')],
        string="Trạng thái",
        default="draft",
        tracking=True
    )
    th_file_name = fields.Char()
    th_opportunity_enrollment_count = fields.Integer(compute='_compute_opportunity_enrollment_count')
    th_admission_decision_domain = fields.Char(compute="_compute_th_admission_decision_domain")
    th_import_log = fields.Html(string="Nhật ký khai giảng", readonly=True, copy=False)
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    @api.onchange('th_enrollment_list')
    def _onchange_th_enrollment_list(self):
        self.th_import_log = False

    def write(self, vals):
        if 'th_enrollment_list' in vals and 'th_import_log' not in vals:
            vals['th_import_log'] = False
        return super().write(vals)

    def action_check_file(self):
        """Kiểm tra tính hợp lệ của file Excel khai giảng trước khi xác nhận"""
        for rec in self:
            if not rec.th_enrollment_list:
                raise ValidationError(_('Vui lòng tải lên file Excel danh sách khai giảng trước khi kiểm tra!'))

            if not rec.th_origin_id:
                raise ValidationError(_('Vui lòng chọn Nơi khai giảng (Trường) trước khi kiểm tra!'))

            if not rec.th_admission_decision_id:
                raise ValidationError(_('Vui lòng chọn Quyết định trúng tuyển trước khi kiểm tra!'))

            file_bytes = base64.b64decode(rec.th_enrollment_list)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách khai giảng không có dữ liệu!'))

            headers = [str(cell).strip().lower() if cell is not None else '' for cell in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            col_name = -1
            for idx, h in enumerate(headers):
                if any(ex in h for ex in ['mã', 'ma', 'trường', 'truong', 'ngành', 'nganh', 'lớp', 'lop']):
                    continue
                if 'họ và tên' in h or 'họ tên' in h or 'ho va ten' in h or 'ho ten' in h or 'tên' in h:
                    col_name = idx
                    break

            row_data = []
            lead_codes = []
            for row_idx, row in enumerate(rows[1:], start=2):
                if not row or not any(row):
                    continue
                lead_raw = row[col_lead] if col_lead < len(row) and row[col_lead] is not None else ''
                lead_code = str(lead_raw).strip().split('.')[0].upper()
                if not lead_code:
                    continue
                s_name = str(row[col_name]).strip() if col_name != -1 and col_name < len(row) and row[col_name] not in (None, '') else ''
                row_data.append({
                    'row': row_idx,
                    'code': lead_code,
                    'name': s_name,
                })
                if lead_code not in lead_codes:
                    lead_codes.append(lead_code)

            if not lead_codes:
                raise ValidationError(_('Không tìm thấy mã cơ hội hợp lệ trong file Excel!'))

            # Tìm kiếm batch cơ hội trên CRM
            all_leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', lead_codes),
            ])
            lead_map = {l.name_id_sequence: l for l in all_leads}

            valid_list = []
            error_list = []
            warning_list = []

            for item in row_data:
                code = item['code']
                if code not in lead_map:
                    error_list.append({
                        'row': item['row'],
                        'code': code,
                        'name': item['name'] or 'Không rõ',
                        'crm_school': 'Không tìm thấy trên CRM',
                        'reason': _('Mã cơ hội không tồn tại trên hệ thống CRM')
                    })
                else:
                    l = lead_map[code]
                    s_name = l.partner_id.name or l.contact_name or l.name or item['name'] or ''
                    crm_school = l.th_origin_id.name or 'Chưa phân trường'

                    if l.th_origin_id.id != rec.th_origin_id.id:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Cơ hội thuộc trường khác: %s (Đợt đang chọn: %s)') % (crm_school, rec.th_origin_id.name or '')
                        })
                    elif l.th_is_a_duplicate_opportunity:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Cơ hội đang bị đánh dấu trùng lặp trong CRM')
                        })
                    elif not l.th_admission_decision:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Chưa có quyết định trúng tuyển')
                        })
                    elif l.th_decision_id.id != rec.th_admission_decision_id.id:
                        curr_dec = l.th_decision_id.name or 'Chưa rõ'
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Không thuộc QĐ trúng tuyển đã chọn (hiện thuộc: %s)') % curr_dec
                        })
                    elif l.th_enrollment_list:
                        warning_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Đã được đánh dấu khai giảng trước đó (Đợt: %s) - Sẽ bỏ qua, giữ nguyên đợt cũ') % (l.th_enrollment_list_id.name or 'Chưa rõ')
                        })
                    else:
                        valid_list.append(item)

            total_rows = len(row_data)
            valid_count = len(valid_list)
            error_count = len(error_list)
            warning_count = len(warning_list)

            log_body = f"""
            <div style="font-family: Arial, sans-serif; padding: 12px; background-color: #f8f9fa; border-radius: 6px; border: 1px solid #dee2e6;">
                <h4 style="color: {'#28a745' if error_count == 0 else '#dc3545'}; margin-top: 0; margin-bottom: 8px;">
                    <i class="fa {'fa-check-circle' if error_count == 0 else 'fa-exclamation-circle'}"></i> 
                    KẾT QUẢ KIỂM TRA FILE KHAI GIẢNG
                </h4>
                <ul style="margin: 0; padding-left: 20px; font-size: 13px; line-height: 1.6;">
                    <li>Tổng số bản ghi trong file: <strong>{total_rows}</strong> dòng</li>
                    <li style="color: #28a745;">Hợp lệ, sẵn sàng xác nhận: <strong>{valid_count}</strong> cơ hội</li>
                    <li style="color: #ffc107;">Cảnh báo (đã khai giảng trước đó): <strong>{warning_count}</strong> cơ hội</li>
                    <li style="color: #dc3545;">Lỗi không hợp lệ: <strong>{error_count}</strong> cơ hội</li>
                </ul>
            """

            if error_list:
                log_body += f"""
                <div style="margin-top: 12px;">
                    <h5 style="color: #dc3545; margin-bottom: 5px; font-size: 13px;">
                        <i class="fa fa-times-circle"></i> Danh sách bản ghi LỖI ({error_count}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; background-color: #fff; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #f8d7da; color: #721c24;">
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6; width: 45px; text-align: center;">Dòng</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6; width: 100px;">Mã cơ hội</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Họ và tên</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Trường trên CRM</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Nguyên nhân lỗi</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for err in error_list:
                    log_body += f"""
                            <tr>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6; text-align: center;">{err['row']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6; font-weight: bold; color: #dc3545;">{err['code']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{err['name']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{err['crm_school']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{err['reason']}</td>
                            </tr>
                    """
                log_body += "</tbody></table></div>"

            if warning_list:
                log_body += f"""
                <div style="margin-top: 12px;">
                    <h5 style="color: #856404; margin-bottom: 5px; font-size: 13px;">
                        <i class="fa fa-exclamation-triangle"></i> Danh sách CẢNH BÁO ({warning_count}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; background-color: #fff; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #fff3cd; color: #856404;">
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6; width: 45px; text-align: center;">Dòng</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6; width: 100px;">Mã cơ hội</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Họ và tên</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Trường trên CRM</th>
                                <th style="padding: 5px 8px; border: 1px solid #dee2e6;">Ghi chú cảnh báo</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for w in warning_list:
                    log_body += f"""
                            <tr>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6; text-align: center;">{w['row']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6; font-weight: bold; color: #856404;">{w['code']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{w['name']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{w['crm_school']}</td>
                                <td style="padding: 4px 8px; border: 1px solid #dee2e6;">{w['reason']}</td>
                            </tr>
                    """
                log_body += "</tbody></table></div>"

            log_body += "</div>"

            rec.th_import_log = log_body
            rec.message_post(body=log_body, message_type='comment', subtype_xmlid='mail.mt_note')

            notify_type = 'success' if error_count == 0 else 'warning'
            msg = _("Kiểm tra file hoàn tất: %s hợp lệ, %s cảnh báo, %s lỗi. Xem chi tiết tại tab 'Nhật ký khai giảng'.") % (
                valid_count, warning_count, error_count)

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Kết quả kiểm tra file khai giảng'),
                    'message': msg,
                    'type': notify_type,
                    'sticky': True if error_count > 0 else False,
                    'next': {'type': 'ir.actions.client', 'tag': 'reload'}
                }
            }

    def th_action_confirm(self):
        for rec in self:
            if rec.state == 'complete':
                raise ValidationError(_('Danh sách khai giảng này đã ở trạng thái Hoàn thành!'))

            if not rec.th_enrollment_list:
                raise ValidationError(_('Cần thiết lập danh sách khai giảng!'))

            if not rec.th_origin_id:
                raise ValidationError(_('Vui lòng chọn Nơi khai giảng (Trường)!'))

            if not rec.th_admission_decision_id:
                raise ValidationError(_('Vui lòng chọn Quyết định trúng tuyển!'))

            # Đọc file Excel kiểm tra sơ bộ định dạng và dữ liệu trước khi đẩy vào Queue Job
            file_bytes = base64.b64decode(rec.th_enrollment_list)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách khai giảng không có dữ liệu!'))

            headers = [str(cell).strip().lower() if cell is not None else '' for cell in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            sample_codes = []
            for row in rows[1:100]:
                if col_lead < len(row) and row[col_lead]:
                    c = str(row[col_lead]).strip().split('.')[0].upper()
                    if c and c.startswith('C'):
                        sample_codes.append(c)

            matching_leads_count = self.env['crm.lead'].sudo().search_count([
                ('name_id_sequence', 'in', sample_codes),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_decision_id', '=', rec.th_admission_decision_id.id),
                ('th_admission_decision', '=', True)
            ])
            if not matching_leads_count:
                raise ValidationError(_(
                    "Không tìm thấy bất kỳ cơ hội nào trong file khớp với Trường (%s) và Quyết định trúng tuyển đã chọn!\n"
                    "Vui lòng kiểm tra lại: Có thể bạn đã đẩy nhầm file (VD: file xét tuyển/trúng tuyển) hoặc cơ hội chưa có quyết định trúng tuyển.\n"
                    "Bấm nút 'Kiểm tra file' để xem chi tiết đối soát."
                ) % (rec.th_origin_id.name or ''))

            # Đẩy vào Queue Job chạy ngầm để tránh timeout Nginx
            if hasattr(rec, 'with_delay'):
                desc = _("Xác nhận Danh sách khai giảng: %s") % (rec.name or str(rec.id))
                rec.with_delay(priority=15, description=desc)._process_th_action_confirm()
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Đang xử lý ngầm (Queue Job)'),
                        'message': _('Đã tiếp nhận danh sách khai giảng vào hàng đợi xử lý ngầm (Queue Job). Hệ thống đang tiến hành cập nhật dữ liệu, bạn có thể tiếp tục làm việc mà không sợ timeout!'),
                        'type': 'success',
                        'sticky': False,
                        'next': {'type': 'ir.actions.client', 'tag': 'reload'}
                    }
                }
            else:
                return rec._process_th_action_confirm()

    def _process_th_action_confirm(self):
        for rec in self:
            if rec.state == 'complete':
                return True

            # 1. Đọc file Excel đa định dạng (.xlsx / .xls)
            file_bytes = base64.b64decode(rec.th_enrollment_list)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách khai giảng không có dữ liệu!'))

            # 2. Tự động nhận diện index cột Mã cơ hội từ header
            headers = [str(cell).strip().lower() if cell is not None else '' for cell in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            # 3. Lấy danh sách mã cơ hội từ file Excel (loại bỏ khoảng trắng và số đuôi .0)
            lead_codes = []
            for row in rows[1:]:
                if not row or not any(row):
                    continue
                lead_raw = row[col_lead] if col_lead < len(row) and row[col_lead] is not None else ''
                lead_code = str(lead_raw).strip().split('.')[0].upper()
                if lead_code and lead_code not in lead_codes:
                    lead_codes.append(lead_code)

            if not lead_codes:
                raise ValidationError(_('Không tìm thấy mã cơ hội hợp lệ trong file Excel!'))

            # 4. Tìm kiếm batch toàn bộ cơ hội phù hợp trong 1 truy vấn duy nhất (Tránh O(N^2))
            leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', lead_codes),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_decision_id', '=', rec.th_admission_decision_id.id),
                ('th_admission_decision', '=', True)
            ])

            # 5. Phân loại mã hợp lệ và mã không đủ điều kiện
            found_lead_codes = set(leads.mapped('name_id_sequence'))
            missing_codes = [c for c in lead_codes if c not in found_lead_codes]

            missing_info = {}
            if missing_codes:
                all_leads = self.env['crm.lead'].sudo().search([('name_id_sequence', 'in', missing_codes)])
                lead_by_code = {l.name_id_sequence: l for l in all_leads}
                for code in missing_codes:
                    l = lead_by_code.get(code)
                    if not l:
                        missing_info[code] = _('Không tìm thấy mã cơ hội trên hệ thống')
                    elif l.th_origin_id.id != rec.th_origin_id.id:
                        missing_info[code] = _('Thuộc trường khác: %s') % (l.th_origin_id.name or '')
                    elif not l.th_admission_decision:
                        missing_info[code] = _('Chưa có quyết định trúng tuyển')
                    elif l.th_decision_id.id != rec.th_admission_decision_id.id:
                        decision_name = l.th_decision_id.name or _('khác')
                        missing_info[code] = _('Thuộc Quyết định trúng tuyển khác: %s') % decision_name
                    else:
                        missing_info[code] = _('Không đủ điều kiện khai giảng')

            # 6. Cập nhật dữ liệu cho các lead hợp lệ với đầy đủ cờ context chống deadlock
            lead_context = {
                'crm_create': True,
                'update_import': True,
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }

            enrolled_leads = []
            already_enrolled_leads = []

            for lead in leads:
                # Nếu cơ hội đã có trong một danh sách khai giảng khác trước đó: BỎ QUA KHÔNG GHI ĐÈ (Mâu thuẫn 02)
                if lead.th_enrollment_list:
                    already_enrolled_leads.append(lead)
                    continue

                lead.sudo().with_context(**lead_context).write({
                    'th_enrollment_list_id': rec.id,
                    'th_enrollment_list': True
                })
                enrolled_leads.append(lead)

            # 7. Cập nhật quyết định trúng tuyển đúng 1 lần (Batch update)
            if rec.th_admission_decision_id:
                rec.th_admission_decision_id.sudo().write({
                    'th_added_enrollment_list': True
                })

            # 8. Xây dựng nội dung Log note & Báo cáo HTML
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            user_name = self.env.user.name or ''
            total_excel = len(lead_codes)
            total_success = len(enrolled_leads)
            total_already = len(already_enrolled_leads)
            total_missing = len(missing_codes)

            log_body = f"""
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 13px; line-height: 1.5;">
                <div style="background-color: #f8f9fa; border-left: 4px solid #28a745; padding: 10px 14px; margin-bottom: 12px; border-radius: 2px;">
                    <h4 style="margin: 0 0 6px 0; color: #1e7e34; font-size: 15px;">
                        <i class="fa fa-check-circle"></i> Kết quả xác nhận Danh sách khai giảng
                    </h4>
                    <div style="color: #495057;">
                        <b>Người thực hiện:</b> {user_name} | <b>Thời gian:</b> {now_str}<br/>
                        <b>Tổng số trong file Excel:</b> <b>{total_excel}</b> | 
                        <span style="color: #28a745; font-weight: bold;">Đã khai giảng mới: {total_success}</span>
            """
            if total_already > 0:
                log_body += f""" | <span style="color: #856404; font-weight: bold;">Đã khai giảng từ trước (giữ nguyên): {total_already}</span>"""
            if total_missing > 0:
                log_body += f""" | <span style="color: #dc3545; font-weight: bold;">Không đủ điều kiện: {total_missing}</span>"""

            log_body += """
                    </div>
                </div>
            """

            # Bảng danh sách sinh viên KHÔNG đủ điều kiện (nếu có)
            if missing_codes:
                log_body += f"""
                <div style="margin-top: 14px;">
                    <h5 style="color: #856404; margin: 0 0 6px 0; font-size: 14px;">
                        <i class="fa fa-exclamation-triangle"></i> Danh sách mã cơ hội KHÔNG đủ điều kiện ({len(missing_codes)}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #fff3cd; color: #856404;">
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">STT</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Mã cơ hội</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Nguyên nhân chi tiết</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for idx, m_code in enumerate(missing_codes, 1):
                    m_reason = missing_info.get(m_code, 'Không đủ điều kiện')
                    log_body += f"""
                            <tr style="border-bottom: 1px solid #dee2e6;">
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{idx}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; font-weight: bold;">{m_code}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; color: #dc3545;">{m_reason}</td>
                            </tr>
                    """
                log_body += """
                        </tbody>
                    </table>
                </div>
                """

            log_body += """
            </div>
            """

            # Ghi Log note & Lưu nhật ký
            rec.th_import_log = log_body
            rec.message_post(body=log_body, message_type='comment', subtype_xmlid='mail.mt_note')

            # 9. Hoàn thành
            rec.sudo().write({'state': 'complete'})

        return True

    def th_draft(self):
        for rec in self:
            # 1. Reset các cơ hội thuộc danh sách khai giảng này
            leads = self.env['crm.lead'].sudo().search([('th_enrollment_list_id', '=', rec.id)])
            lead_context = {
                'crm_create': True,
                'update_import': True,
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }
            for lead in leads:
                lead.sudo().with_context(**lead_context).write({
                    'th_enrollment_list_id': False,
                    'th_enrollment_list': False,
                })

            # 2. Reset th_added_enrollment_list trên quyết định nếu không còn DSKG nào khác đã hoàn thành
            if rec.th_admission_decision_id:
                other_enrollments = self.env['th.enrollment.list'].search([
                    ('id', '!=', rec.id),
                    ('state', '=', 'complete'),
                    ('th_admission_decision_id', '=', rec.th_admission_decision_id.id)
                ])
                if not other_enrollments:
                    rec.th_admission_decision_id.sudo().write({'th_added_enrollment_list': False})

            rec.sudo().write({'state': 'draft'})

            # Ghi Log note thông báo đưa về dự thảo
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            draft_msg = _(
                '<p><i class="fa fa-undo" style="color: #6c757d;"></i> '
                '<b>Danh sách khai giảng đã được chuyển về Dự thảo</b> bởi <b>%s</b> vào lúc <b>%s</b>.<br/>'
                'Đã gỡ bỏ cờ khai giảng của các cơ hội liên quan.</p>'
            ) % (self.env.user.name or '', now_str)
            rec.message_post(body=draft_msg, message_type='comment', subtype_xmlid='mail.mt_note')

    def action_open_opportunity_enrollment(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_crm.crm_lead_view_act')
        lead_lists = self.env['crm.lead'].search(
            [('th_enrollment_list_id', '=', self.id), ('th_enrollment_list', '=', True)])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0}
        return action

    def _compute_opportunity_enrollment_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search(
                [('th_enrollment_list_id', '=', rec.id), ('th_enrollment_list', '=', True)])
            rec.th_opportunity_enrollment_count = len(lead_lists.ids)

    @api.depends('th_origin_id')
    def _compute_th_admission_decision_domain(self):
        domain = []
        for rec in self:
            if rec.th_origin_id:
                admission_decision_id = self.env['th.enrollment.list'].search([('id', '!=', rec.id)]).mapped(
                    'th_admission_decision_id') if rec.id else self.env['th.enrollment.list'].search([]).mapped(
                    'th_admission_decision_id')
                admission_decision_list_id = self.env['th.admission.decision'].search(
                    [('id', 'not in', admission_decision_id.ids), ('th_origin_id', '=', rec.th_origin_id.id)])
                domain.append(('id', 'in', admission_decision_list_id.ids))
            rec.th_admission_decision_domain = json.dumps(domain)

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_crm/static/xlsx/fileMau_Dskg.xlsx',
            'target': 'new',
        }
