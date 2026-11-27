import xlsxwriter
import os
from odoo import fields, models, api, _, tools
import xlrd
import base64
import json
import io
import re
from odoo.modules.module import get_resource_path
from odoo.exceptions import ValidationError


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


class AdmissionDecision(models.Model):
    _name = "th.admission.decision"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Quyết định trúng tuyển"

    READONLY_FIELD_STATES = {
        state: [('readonly', True)]
        for state in {'complete'}
    }

    name = fields.Char(string="Tên quyết định", tracking=True)
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Nơi trúng tuyển", states=READONLY_FIELD_STATES, tracking=True)
    th_admission_list_id = fields.Many2many(comodel_name="th.admission.list", string="Danh sách xét tuyển", domain='th_admission_list_domain', states=READONLY_FIELD_STATES)
    th_admission_list_domain = fields.Char(compute="_compute_th_admission_list_domain")
    th_decision_ref = fields.Char(string="Quyết định trúng tuyển số", tracking=True)
    th_decision_date = fields.Date(string="Ngày có quyết định trúng tuyển", tracking=True)
    th_scan_attachment_id = fields.Binary(string="Bản Scan")
    th_file_name_scan = fields.Char()
    th_attachment_id = fields.Binary(string="Danh sách trúng tuyển", states=READONLY_FIELD_STATES)
    th_file_name = fields.Char()
    th_lead_ids = fields.Many2many(comodel_name="crm.lead", string="Cơ hội", ondelete='restrict')
    state = fields.Selection(selection=[('draft', 'Nháp'), ('complete', 'Hoàn thành')], string="Trạng thái", default="draft", tracking=True)
    data = fields.Binary(default=lambda self: self._th_default_data())
    data_name = fields.Char()
    th_crm_lead_count = fields.Integer(compute='_compute_th_crm_lead_count')
    th_added_enrollment_list = fields.Boolean(string="Đã có danh sách khai giảng", default=False)
    th_import_log = fields.Html(string="Nhật ký xét tuyển", readonly=True, copy=False)
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    @api.onchange('th_attachment_id')
    def _onchange_th_attachment_id(self):
        self.th_import_log = False

    def write(self, vals):
        if 'th_attachment_id' in vals and 'th_import_log' not in vals:
            vals['th_import_log'] = False
        return super().write(vals)

    def th_draft(self):
        for rec in self:
            # 1. Reset các cơ hội thuộc quyết định này
            leads = self.env['crm.lead'].sudo().search([('th_decision_id', '=', rec.id)])
            lead_context = {
                'crm_create': True,
                'th_test_import': True,
                'update_import': True,
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }
            if leads:
                leads.sudo().with_context(**lead_context).write({
                    'th_admission_decision': False,
                    'th_decision_id': False,
                    'th_student_code': False,
                    'th_admission_status': False,
                    'th_class': False,
                    'th_class_detail': False,
                    'th_acceptance': False,
                })

            # 2. Reset th_settlement trên danh sách xét tuyển nếu không còn quyết định nào khác đã hoàn thành
            other_decisions = self.env['th.admission.decision'].search([
                ('id', '!=', rec.id),
                ('state', '=', 'complete'),
                ('th_admission_list_id', 'in', rec.th_admission_list_id.ids)
            ])
            if not other_decisions:
                rec.th_admission_list_id.sudo().write({'th_settlement': False})

            rec.sudo().write({'state': 'draft'})

            # Ghi Log note thông báo đưa về dự thảo
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            draft_msg = _(
                '<p><i class="fa fa-undo" style="color: #6c757d;"></i> '
                '<b>Quyết định trúng tuyển đã được chuyển về Dự thảo</b> bởi <b>%s</b> vào lúc <b>%s</b>.<br/>'
                'Đã gỡ bỏ mã sinh viên và trạng thái trúng tuyển của các cơ hội liên quan.</p>'
            ) % (self.env.user.name or '', now_str)
            rec.message_post(body=draft_msg, message_type='comment', subtype_xmlid='mail.mt_note')

    def _th_default_data(self):
        file_path = get_resource_path('th_crm', 'static/xlsx/fileMauQdtt.xlsx')
        return base64.b64encode(open(file_path, 'rb').read())

    def _compute_th_crm_lead_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search(
                [('th_decision_id', '=', rec.id), ('th_admission_decision', '=', True)])
            rec.th_crm_lead_count = len(lead_lists.ids)

    def action_check_file(self):
        """Kiểm tra tính hợp lệ của file Excel quyết định trúng tuyển trước khi xác nhận"""
        for rec in self:
            if not rec.th_attachment_id:
                raise ValidationError(_('Vui lòng tải lên Danh sách trúng tuyển (file Excel) trước khi kiểm tra!'))

            if not rec.th_origin_id:
                raise ValidationError(_('Vui lòng chọn Nơi trúng tuyển (Trường) trước khi kiểm tra!'))

            if not rec.th_admission_list_id:
                raise ValidationError(_('Vui lòng chọn ít nhất một Danh sách xét tuyển trước khi kiểm tra!'))

            file_bytes = base64.b64decode(rec.th_attachment_id)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách trúng tuyển không có dữ liệu!'))

            headers = [str(cell).strip().lower() if cell is not None else '' for cell in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            col_student_code = -1
            col_class_detail = -1
            col_class = -1
            col_decision = -1
            col_name = -1

            for idx, h in enumerate(headers):
                if any(ex in h for ex in ['mã kh', 'ma kh', 'khách hàng', 'khach hang']):
                    continue
                if 'mã sv' in h or 'mã sinh viên' in h or 'ma sv' in h or 'ma sinh vien' in h or h == 'msv':
                    col_student_code = idx
                elif h in ('lớp', 'lop') or 'chuyên ngành' in h or 'chuyen nganh' in h:
                    col_class_detail = idx
                elif 'khóa' in h or 'khoa' in h:
                    col_class = idx
                elif 'trúng' in h or 'trung' in h or 'kết quả' in h or 'ket qua' in h:
                    col_decision = idx
                elif 'họ và tên' in h or 'họ tên' in h or 'ho va ten' in h or 'ho ten' in h or 'tên' in h:
                    col_name = idx

            row_data = []
            lead_codes = []
            for row_idx, row in enumerate(rows[1:], start=2):
                if not row or not any(row):
                    continue
                lead_raw = row[col_lead] if col_lead < len(row) and row[col_lead] is not None else ''
                lead_code = str(lead_raw).strip().split('.')[0].upper()
                if not lead_code:
                    continue

                student_code = str(row[col_student_code]).strip().split('.')[0] if col_student_code != -1 and col_student_code < len(row) and row[col_student_code] not in (None, '') else ''
                name = str(row[col_name]).strip() if col_name != -1 and col_name < len(row) and row[col_name] not in (None, '') else ''
                decision_raw = str(row[col_decision]).strip().lower() if col_decision != -1 and col_decision < len(row) and row[col_decision] not in (None, '') else ''
                is_passed = decision_raw in ('x', 'v', '1', 'true', 'yes', 'trúng', 'trung', 'đỗ', 'do', 'pass', 'ok')

                row_data.append({
                    'row': row_idx,
                    'code': lead_code,
                    'student_code': student_code,
                    'name': name,
                    'is_passed': is_passed,
                })
                if lead_code not in lead_codes:
                    lead_codes.append(lead_code)

            if not lead_codes:
                raise ValidationError(_('Không tìm thấy mã cơ hội hợp lệ trong file Excel!'))

            crm_leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', lead_codes),
            ])
            lead_map = {l.name_id_sequence: l for l in crm_leads}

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
                    lead = lead_map[code]
                    s_name = lead.partner_id.name or lead.contact_name or lead.name or item['name'] or ''
                    crm_school = lead.th_origin_id.name or 'Chưa phân trường'

                    if lead.th_origin_id.id != rec.th_origin_id.id:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Cơ hội thuộc trường khác: %s (Đợt đang chọn: %s)') % (crm_school, rec.th_origin_id.name or '')
                        })
                    elif lead.th_is_a_duplicate_opportunity:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Cơ hội đang bị đánh dấu trùng lặp trong CRM')
                        })
                    elif not lead.th_check_admission:
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Chưa được duyệt chờ xét tuyển')
                        })
                    elif rec.th_admission_list_id and lead.th_admission_list_id.id not in rec.th_admission_list_id.ids:
                        curr_adm = lead.th_admission_list_id.name or 'Chưa rõ'
                        error_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Không thuộc Danh sách xét tuyển đã chọn (hiện thuộc: %s)') % curr_adm
                        })
                    elif lead.th_admission_decision:
                        warning_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Đã được quyết toán/trúng tuyển trước đó (QĐ: %s) - Sẽ bỏ qua, giữ nguyên quyết định cũ') % (lead.th_decision_id.name or 'Chưa rõ')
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
                    KẾT QUẢ KIỂM TRA FILE TRÚNG TUYỂN
                </h4>
                <ul style="margin: 0; padding-left: 20px; font-size: 13px; line-height: 1.6;">
                    <li>Tổng số bản ghi trong file: <strong>{total_rows}</strong> dòng</li>
                    <li style="color: #28a745;">Hợp lệ, sẵn sàng xác nhận: <strong>{valid_count}</strong> cơ hội</li>
                    <li style="color: #ffc107;">Cảnh báo (đã trúng tuyển trước đó): <strong>{warning_count}</strong> cơ hội</li>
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
            msg = _("Kiểm tra file hoàn tất: %s hợp lệ, %s cảnh báo, %s lỗi. Xem chi tiết tại tab 'Nhật ký xét tuyển'.") % (
                valid_count, warning_count, error_count)

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Kết quả kiểm tra file trúng tuyển'),
                    'message': msg,
                    'type': notify_type,
                    'sticky': True if error_count > 0 else False,
                    'next': {'type': 'ir.actions.client', 'tag': 'reload'}
                }
            }

    def th_action_confirm(self):
        for rec in self:
            if rec.state == 'complete':
                raise ValidationError(_('Quyết định trúng tuyển này đã ở trạng thái Hoàn thành!'))

            if not rec.th_attachment_id:
                raise ValidationError(_('Cần thiết lập danh sách trúng tuyển (file Excel)!'))

            if not rec.th_origin_id:
                raise ValidationError(_('Vui lòng chọn Nơi trúng tuyển (Trường)!'))

            if not rec.th_admission_list_id:
                raise ValidationError(_('Vui lòng chọn ít nhất một Danh sách xét tuyển!'))

            # Đọc file Excel kiểm tra sơ bộ định dạng và dữ liệu trước khi đẩy vào Queue Job
            file_bytes = base64.b64decode(rec.th_attachment_id)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách trúng tuyển không có dữ liệu!'))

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
                ('th_admission_list_id', 'in', rec.th_admission_list_id.ids),
                ('th_check_admission', '=', True),
            ])
            if not matching_leads_count:
                raise ValidationError(_(
                    "Không tìm thấy bất kỳ cơ hội nào trong file khớp với Trường (%s) và Danh sách xét tuyển đã chọn!\n"
                    "Vui lòng kiểm tra lại: Có thể bạn đã đẩy nhầm file (VD: file xét tuyển) hoặc cơ hội chưa được duyệt xét tuyển.\n"
                    "Bấm nút 'Kiểm tra file' để xem chi tiết đối soát."
                ) % (rec.th_origin_id.name or ''))

            # Đẩy vào Queue Job chạy ngầm để tránh timeout Nginx
            if hasattr(rec, 'with_delay'):
                desc = _("Xác nhận Quyết định trúng tuyển: %s") % (rec.name or str(rec.id))
                rec.with_delay(priority=15, description=desc)._process_th_action_confirm()
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Đang xử lý ngầm (Queue Job)'),
                        'message': _('Đã tiếp nhận danh sách trúng tuyển vào hàng đợi xử lý ngầm (Queue Job). Hệ thống đang tiến hành cập nhật dữ liệu, bạn có thể tiếp tục làm việc khác mà không sợ timeout!'),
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
            file_bytes = base64.b64decode(rec.th_attachment_id)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách trúng tuyển không có dữ liệu!'))

            # 2. Tự động nhận diện index cột từ dòng tiêu đề
            headers = [str(cell).strip().lower() if cell is not None else '' for cell in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            col_student_code = -1
            col_class_detail = -1
            col_class = -1
            col_decision = -1

            for idx, h in enumerate(headers):
                if any(ex in h for ex in ['mã kh', 'ma kh', 'khách hàng', 'khach hang']):
                    continue
                if 'mã sv' in h or 'mã sinh viên' in h or 'ma sv' in h or 'ma sinh vien' in h or h == 'msv':
                    col_student_code = idx
                elif h in ('lớp', 'lop') or 'chuyên ngành' in h or 'chuyen nganh' in h:
                    col_class_detail = idx
                elif 'khóa' in h or 'khoa' in h:
                    col_class = idx
                elif 'trúng' in h or 'trung' in h or 'kết quả' in h or 'ket qua' in h:
                    col_decision = idx

            # 3. Tạo dict map dữ liệu an toàn
            data_map = {}
            for row in rows[1:]:
                if not row or not any(row):
                    continue
                lead_raw = row[col_lead] if col_lead < len(row) and row[col_lead] is not None else ''
                lead_code = str(lead_raw).strip().split('.')[0].upper()
                if not lead_code:
                    continue

                student_code = str(row[col_student_code]).strip().split('.')[0] if col_student_code != -1 and col_student_code < len(row) and row[col_student_code] not in (None, '') else False
                class_detail = str(row[col_class_detail]).strip() if col_class_detail != -1 and col_class_detail < len(row) and row[col_class_detail] not in (None, '') else False
                class_name = str(row[col_class]).strip() if col_class != -1 and col_class < len(row) and row[col_class] not in (None, '') else False

                decision_raw = str(row[col_decision]).strip().lower() if col_decision != -1 and col_decision < len(row) and row[col_decision] not in (None, '') else ''
                # Nhận diện đỗ/trúng tuyển linh hoạt (x, v, 1, true, yes, trúng, đỗ, pass, ok)
                is_passed = decision_raw in ('x', 'v', '1', 'true', 'yes', 'trúng', 'trung', 'đỗ', 'do', 'pass', 'ok')

                data_map[lead_code] = {
                    'th_student_code': student_code,      # Mã SV
                    'th_class_detail': class_detail,      # Lớp chuyên ngành
                    'th_class': class_name,               # Khóa
                    'is_passed': is_passed,               # Kết quả trúng
                }

            lead_codes = list(data_map.keys())
            if not lead_codes:
                raise ValidationError(_('Không tìm thấy mã cơ hội hợp lệ trong file Excel!'))

            # 4. Tìm kiếm các cơ hội cần cập nhật
            leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', lead_codes),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_check_admission', '=', True),
                ('th_admission_list_id', 'in', rec.th_admission_list_id.ids)
            ])

            if not leads:
                raise ValidationError(_(
                    "Không tìm thấy bất kỳ cơ hội nào phù hợp để quyết định trúng tuyển!\n"
                    "Vui lòng kiểm tra lại:\n"
                    "1. Mã cơ hội trong file có đúng với Trường trúng tuyển đã chọn không.\n"
                    "2. Các cơ hội đã được bấm \"Duyệt danh sách\" ở bước Danh sách xét tuyển chưa."
                ))

            # 5. Phân loại sinh viên trúng tuyển, không trúng tuyển, và sinh viên bị lỗi
            found_lead_codes = set(leads.mapped('name_id_sequence'))
            missing_codes = [c for c in lead_codes if c not in found_lead_codes]
            
            missing_info = {}
            if missing_codes:
                all_leads = self.env['crm.lead'].sudo().search([('name_id_sequence', 'in', missing_codes)])
                lead_by_code = {l.name_id_sequence: l for l in all_leads}
                for code in missing_codes:
                    l = lead_by_code.get(code)
                    if not l:
                        missing_info[code] = _('Không tìm thấy mã cơ hội trên hệ thống CRM')
                    elif l.th_origin_id.id != rec.th_origin_id.id:
                        missing_info[code] = _('Thuộc trường khác: %s') % (l.th_origin_id.name or '')
                    elif l.th_admission_list_id.id not in rec.th_admission_list_id.ids:
                        missing_info[code] = _('Không thuộc Danh sách xét tuyển đã chọn')
                    elif not l.th_check_admission:
                        missing_info[code] = _('Chưa hoàn thành bước Duyệt danh sách xét tuyển (chưa có cờ chờ xét tuyển)')
                    else:
                        missing_info[code] = _('Không đủ điều kiện xét duyệt')

            # 6. Cập nhật dữ liệu cho từng lead: Bỏ qua lead đã có QĐTT trước đó (Mâu thuẫn 02)
            lead_context = {
                'crm_create': True,
                'th_test_import': True,
                'update_import': True,
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }

            passed_leads = []
            failed_leads = []
            already_decision_leads = []

            for lead in leads:
                data = data_map.get(lead.name_id_sequence)
                if not data:
                    continue

                # Nếu cơ hội đã có QĐTT trước đó: BỎ QUA KHÔNG GHI ĐÈ (Mâu thuẫn 02)
                if lead.th_admission_decision:
                    already_decision_leads.append(lead)
                    continue

                is_passed = data['is_passed']
                vals = {
                    'th_admission_decision': is_passed,
                    'th_decision_id': rec.id,
                    'th_student_code': data['th_student_code'] or False,
                    'th_class': data['th_class'] or False,
                    'th_class_detail': data['th_class_detail'] or False,
                    'th_admission_status': False if is_passed else 'fail',
                    'th_acceptance': rec.name or False
                }
                lead.sudo().with_context(**lead_context).write(vals)
                if is_passed:
                    passed_leads.append((lead, data))
                else:
                    failed_leads.append((lead, data))

            # 7. Xây dựng nội dung Log note & Nhật ký chi tiết
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            user_name = self.env.user.name or ''
            total_excel = len(lead_codes)
            total_passed = len(passed_leads)
            total_failed = len(failed_leads)
            total_missing = len(missing_codes)

            log_body = f"""
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 13px; line-height: 1.5;">
                <div style="background-color: #f8f9fa; border-left: 4px solid #28a745; padding: 10px 14px; margin-bottom: 12px; border-radius: 2px;">
                    <h4 style="margin: 0 0 6px 0; color: #1e7e34; font-size: 15px;">
                        <i class="fa fa-check-circle"></i> Kết quả xác nhận Quyết định trúng tuyển
                    </h4>
                    <div style="color: #495057;">
                        <b>Người thực hiện:</b> {user_name} | <b>Thời gian:</b> {now_str}<br/>
                        <b>Tổng số trong file Excel:</b> <b>{total_excel}</b> | 
                        <span style="color: #28a745; font-weight: bold;">Trúng tuyển: {total_passed}</span> | 
                        <span style="color: #dc3545; font-weight: bold;">Không trúng tuyển: {total_failed}</span>
            """
            if total_missing > 0:
                log_body += f""" | <span style="color: #e0a800; font-weight: bold;">Chưa đủ điều kiện: {total_missing}</span>"""
            if already_decision_leads:
                log_body += f""" | <span style="color: #6f42c1; font-weight: bold;">Đã có QĐTT trước đó (giữ nguyên): {len(already_decision_leads)}</span>"""

            log_body += """
                    </div>
                </div>
            """

            # Bảng danh sách sinh viên KHÔNG trúng tuyển (nếu có)
            if failed_leads:
                log_body += f"""
                <div style="margin-top: 14px;">
                    <h5 style="color: #dc3545; margin: 0 0 6px 0; font-size: 14px;">
                        <i class="fa fa-times-circle"></i> Danh sách sinh viên KHÔNG trúng tuyển ({len(failed_leads)}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #f8d7da; color: #721c24;">
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">STT</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Mã cơ hội</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Họ và tên</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Lớp chuyên ngành</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; text-align: left;">Trạng thái</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for idx, (f_lead, f_data) in enumerate(failed_leads, 1):
                    log_body += f"""
                            <tr style="border-bottom: 1px solid #dee2e6;">
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{idx}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; font-weight: bold;">{f_lead.name_id_sequence or ''}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{f_lead.partner_id.name or f_lead.name or ''}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{f_data.get('th_class_detail') or f_lead.th_major_id.name or ''}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; color: #dc3545; font-weight: bold;">Không trúng tuyển</td>
                            </tr>
                    """
                log_body += """
                        </tbody>
                    </table>
                </div>
                """

            # Bảng danh sách mã cơ hội BỊ LỖI / CHƯA ĐỦ ĐIỀU KIỆN (nếu có)
            if missing_codes:
                log_body += f"""
                <div style="margin-top: 14px;">
                    <h5 style="color: #856404; margin: 0 0 6px 0; font-size: 14px;">
                        <i class="fa fa-exclamation-triangle"></i> Danh sách mã KHÔNG đủ điều kiện xét tuyển ({len(missing_codes)}):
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
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; color: #856404;">{m_reason}</td>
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

            # Lưu vào trường nhật ký trên Form view & Bắn Log note vào Chatter
            rec.th_import_log = log_body
            rec.message_post(body=log_body, message_type='comment', subtype_xmlid='mail.mt_note')

            # 8. Cập nhật danh sách xét tuyển & Trạng thái quyết định
            rec.th_admission_list_id.sudo().write({'th_settlement': True})
            rec.sudo().write({'state': 'complete'})

        return True

    def action_open_crm_lead(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_crm.crm_lead_view_act')
        lead_lists = self.env['crm.lead'].search(
            [('th_decision_id', '=', self.id), ('th_admission_decision', '=', True)])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0}
        return action

    @api.depends('name')
    def _compute_data_name(self):
        for record in self:
            record.data_name = record.name

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_crm/static/xlsx/fileMauQdtt.xlsx',
            'target': 'new',
        }

    @api.depends('th_origin_id')
    def _compute_th_admission_list_domain(self):
        domain = []
        for rec in self:
            if rec.th_origin_id:
                th_admission_id = self.env['th.admission.decision'].search([('id', '!=', rec.id)]).mapped('th_admission_list_id') if rec.id else self.env['th.admission.decision'].search([]).mapped('th_admission_list_id')
                th_admission_list_id = self.env['th.admission.list'].search([('id', 'not in', th_admission_id.ids), ('th_origin_id', '=', rec.th_origin_id.id)])
                domain.append(('id', 'in', th_admission_list_id.ids))
            rec.th_admission_list_domain = json.dumps(domain)
