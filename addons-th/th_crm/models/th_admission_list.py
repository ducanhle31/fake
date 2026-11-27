from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
import xlrd
import base64
import io
import re


def _read_excel_data(file_bytes):
    """
    Hỗ trợ đọc file Excel đa định dạng (.xlsx bằng openpyxl, .xls bằng xlrd)
    Trả về danh sách các dòng dữ liệu (mỗi dòng là list các giá trị)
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
    # 1. Tìm theo từ khóa trong tiêu đề cột (loại trừ các cột mã khác như mã kh, mã sv, msv)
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

    # 2. Quét dữ liệu mẫu nhận diện theo format mã cơ hội chuẩn CRM (bắt đầu bằng C/c, ví dụ: C2199884)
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

    # Nếu không tìm thấy cột mã cơ hội hợp lệ, trả về -1 (không tự ý fallback sang cột khác như Mã KH)
    return -1


class ThAdmissionList(models.Model):
    _name = "th.admission.list"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Danh sách cơ hội chờ xét tuyển"

    READONLY_FIELD_STATES = {
        state: [('readonly', True)]
        for state in {'complete'}
    }

    name = fields.Char(string='Danh sách', tracking=True)
    state = fields.Selection(
        selection=[('draft', 'Nháp'), ('complete', 'Hoàn thành')],
        string="Trạng thái",
        default="draft",
        compute="_compute_state",
        store=True,
        readonly=False,
        tracking=True
    )
    th_settlement = fields.Boolean("Đã có quyết định trúng tuyển", tracking=True)
    th_settlement_batch = fields.Boolean("Đợt đã xét", tracking=True)
    th_origin_id = fields.Many2one('th.origin', string='Trường', states=READONLY_FIELD_STATES, tracking=True)
    th_crm_level_ids = fields.Many2many(comodel_name='crm.stage', string="Mối quan hệ", domain="[('th_type', '=', 'crm')]")
    th_crm_lead_count = fields.Integer(compute='_compute_th_crm_lead_count')
    th_crm_lead_ids = fields.One2many('crm.lead', 'th_admission_list_id', string="Cơ hội")
    th_admission_list = fields.Binary(string="Danh sách cơ hội chờ xét tuyển", states=READONLY_FIELD_STATES)
    th_file_name = fields.Char()
    th_import_log = fields.Html(string="Nhật ký xét tuyển", readonly=True, copy=False)
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    @api.depends('th_settlement_batch')
    def _compute_state(self):
        for rec in self:
            if rec.th_settlement_batch:
                rec.state = 'complete'
            elif not rec.state:
                rec.state = 'draft'

    @api.onchange('th_admission_list')
    def _onchange_th_admission_list(self):
        self.th_import_log = False

    def write(self, vals):
        if 'th_admission_list' in vals and 'th_import_log' not in vals:
            vals['th_import_log'] = False
        return super().write(vals)

    def action_take_lists(self):
        view_id = self.env.ref('th_crm.th_crm_lead_tree_view_admission_decision').id
        lead_lists = self.env['crm.lead'].search([
            ('th_origin_id', '=', self.th_origin_id.id),
            ('stage_id', 'in', self.th_crm_level_ids.ids),
            ('th_check_admission', '=', False),
            ('th_is_a_duplicate_opportunity', '=', False)
        ])
        if lead_lists:
            for rec in lead_lists:
                rec.th_admission_list_id = self.id
            domain = [('id', 'in', lead_lists.ids)]
            return {
                'name': 'Cơ hội CRM',
                'view_mode': 'tree',
                'res_model': 'crm.lead',
                'view_id': view_id,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'domain': domain,
                'context': {'create': False, 'admission_id': self.id, 'change_admission': True}
            }
        else:
            raise ValidationError("Không có cơ hội nào phù hợp!")

    def action_down_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_crm/static/xlsx/Danhsachxettuyen.xlsx',
            'target': 'new',
        }

    def action_check_file(self):
        """Kiểm tra tính hợp lệ của file Excel xét tuyển trước khi duyệt (chỉ kiểm tra, không ghi đè dữ liệu)"""
        for rec in self:
            if rec.state == 'complete':
                raise ValidationError(_('Danh sách xét tuyển này đã ở trạng thái Hoàn thành!'))

            if not rec.th_admission_list:
                raise ValidationError(_('Cần thiết lập danh sách cơ hội chờ xét tuyển (file Excel) trước khi kiểm tra!'))

            if not rec.th_origin_id:
                raise ValidationError(_('Vui lòng chọn Trường trước khi kiểm tra!'))

            file_bytes = base64.b64decode(rec.th_admission_list)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách cơ hội chờ xét tuyển không có dữ liệu!'))

            headers = [str(c).strip() if c is not None else '' for c in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc không tìm thấy cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))

            col_name = -1
            for idx, h in enumerate(headers):
                hn = h.lower()
                if any(ex in hn for ex in ['mã', 'ma', 'trường', 'truong', 'ngành', 'nganh', 'lớp', 'lop']):
                    continue
                if 'họ và tên' in hn or 'họ tên' in hn or 'ho va ten' in hn or 'ho ten' in hn or 'tên' in hn:
                    col_name = idx
                    break

            list_name_id_sequence = []
            lead_entries = []
            for idx, row in enumerate(rows[1:], start=2):
                if col_lead < len(row) and row[col_lead] is not None:
                    code_raw = str(row[col_lead]).strip()
                    if not code_raw:
                        continue
                    lead_code = code_raw.split('.')[0].strip().upper()
                    s_name = str(row[col_name]).strip() if col_name >= 0 and col_name < len(row) and row[col_name] is not None else ''
                    lead_entries.append({'row': idx, 'code': lead_code, 'name': s_name})
                    if lead_code and lead_code not in list_name_id_sequence:
                        list_name_id_sequence.append(lead_code)

            if not list_name_id_sequence:
                raise ValidationError(_('Không tìm thấy bất kỳ mã cơ hội hợp lệ nào trong file Excel!'))

            all_crm_leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', list_name_id_sequence),
            ])
            lead_map = {l.name_id_sequence: l for l in all_crm_leads}

            valid_list = []
            error_list = []
            warning_list = []

            for item in lead_entries:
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
                    elif l.th_check_admission:
                        warning_list.append({
                            'row': item['row'],
                            'code': code,
                            'name': s_name,
                            'crm_school': crm_school,
                            'reason': _('Đã được duyệt chờ xét tuyển trước đó (Đợt: %s) - Sẽ bỏ qua, giữ nguyên đợt cũ') % (l.th_admission_list_id.name or 'Chưa rõ')
                        })
                    else:
                        valid_list.append(item)

            total_rows = len(lead_entries)
            valid_count = len(valid_list)
            error_count = len(error_list)
            warning_count = len(warning_list)

            log_body = f"""
            <div style="font-family: Arial, sans-serif; padding: 12px; background-color: #f8f9fa; border-radius: 6px; border: 1px solid #dee2e6;">
                <h4 style="color: {'#28a745' if error_count == 0 else '#dc3545'}; margin-top: 0; margin-bottom: 8px;">
                    <i class="fa {'fa-check-circle' if error_count == 0 else 'fa-exclamation-circle'}"></i> 
                    KẾT QUẢ KIỂM TRA FILE XÉT TUYỂN
                </h4>
                <ul style="margin: 0; padding-left: 20px; font-size: 13px; line-height: 1.6;">
                    <li>Tổng số bản ghi trong file: <strong>{total_rows}</strong> dòng</li>
                    <li style="color: #28a745;">Hợp lệ, sẵn sàng duyệt xét tuyển: <strong>{valid_count}</strong> cơ hội</li>
                    <li style="color: #ffc107;">Cảnh báo (đã được duyệt trước đó): <strong>{warning_count}</strong> cơ hội</li>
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
                    'title': _('Kết quả kiểm tra file xét tuyển'),
                    'message': msg,
                    'type': notify_type,
                    'sticky': True if error_count > 0 else False,
                    'next': {'type': 'ir.actions.client', 'tag': 'reload'}
                }
            }

    def action_check_list(self):
        for rec in self:
            if rec.state == 'complete':
                raise ValidationError(_('Danh sách xét tuyển này đã ở trạng thái Hoàn thành!'))

            if not rec.th_admission_list:
                raise ValidationError(_('Cần thiết lập danh sách cơ hội chờ xét tuyển!'))

            file_bytes = base64.b64decode(rec.th_admission_list)
            rows = _read_excel_data(file_bytes)
            if not rows or len(rows) <= 1:
                raise ValidationError(_('File Excel danh sách cơ hội chờ xét tuyển không có dữ liệu!'))

            # Tự động nhận diện cột chứa mã cơ hội và họ tên
            headers = [str(c).strip() if c is not None else '' for c in rows[0]]
            col_lead = _find_lead_code_column(headers, rows[1:15])
            if col_lead == -1:
                raise ValidationError(_('File Excel không đúng định dạng hoặc thiếu cột "Mã cơ hội"! Vui lòng kiểm tra lại file import theo đúng mẫu.'))
            
            # Tìm cột họ tên nếu có
            col_name = -1
            for idx, h in enumerate(headers):
                hn = h.lower()
                if any(ex in hn for ex in ['mã', 'ma', 'trường', 'truong', 'ngành', 'nganh', 'lớp', 'lop']):
                    continue
                if 'họ và tên' in hn or 'họ tên' in hn or 'ho va ten' in hn or 'ho ten' in hn or 'tên' in hn:
                    col_name = idx
                    break

            list_name_id_sequence = []
            excel_lead_info = {}
            for idx, row in enumerate(rows[1:], start=2):
                if col_lead < len(row) and row[col_lead] is not None:
                    code_raw = str(row[col_lead]).strip()
                    if not code_raw:
                        continue
                    lead_code = code_raw.split('.')[0].strip().upper()
                    if lead_code and lead_code not in list_name_id_sequence:
                        list_name_id_sequence.append(lead_code)
                        s_name = ''
                        if col_name >= 0 and col_name < len(row) and row[col_name] is not None:
                            s_name = str(row[col_name]).strip()
                        excel_lead_info[lead_code] = {
                            'row': idx,
                            'name': s_name,
                        }

            if not list_name_id_sequence:
                raise ValidationError(_('Không tìm thấy bất kỳ mã cơ hội hợp lệ nào trong file Excel!'))

            # Tìm kiếm cơ hội trên CRM
            crm_leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', list_name_id_sequence),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_is_a_duplicate_opportunity', '=', False)
            ])

            leads_to_update = crm_leads.filtered(lambda l: not l.th_check_admission)
            already_admitted = crm_leads.filtered(lambda l: l.th_check_admission).mapped('name_id_sequence')

            if not leads_to_update:
                found_codes = set(crm_leads.mapped('name_id_sequence'))
                other_origin_leads = self.env['crm.lead'].sudo().search([
                    ('name_id_sequence', 'in', list_name_id_sequence),
                    ('th_origin_id', '!=', rec.th_origin_id.id)
                ])

                if already_admitted and len(already_admitted) == len(crm_leads) and len(crm_leads) > 0:
                    rec.sudo().write({'state': 'complete', 'th_settlement_batch': True})
                    msg = _('Toàn bộ %s cơ hội trong file đã được duyệt ở các đợt khác. Hệ thống bỏ qua không ghi đè, giữ nguyên đợt cũ.') % len(already_admitted)
                    rec.message_post(body=msg)
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'title': _('Thông báo xét tuyển'),
                            'message': msg,
                            'type': 'warning',
                            'sticky': True,
                        }
                    }

                err_msg = _('Không tìm thấy cơ hội nào phù hợp để duyệt xét tuyển!\n')
                err_msg += _('- Tổng số mã trong file: %s\n') % len(list_name_id_sequence)
                err_msg += _('- Trường xét tuyển: %s\n') % (rec.th_origin_id.name or '')

                if already_admitted:
                    err_msg += _('- Có %s cơ hội đã được duyệt chờ xét tuyển trước đó (VD: %s)\n') % (
                        len(already_admitted), ', '.join(already_admitted[:5]))
                if other_origin_leads:
                    origins = ', '.join(set(other_origin_leads.mapped('th_origin_id.name')))
                    err_msg += _('- Có %s cơ hội thuộc trường khác (%s)\n') % (len(other_origin_leads), origins)
                if not found_codes and not other_origin_leads:
                    err_msg += _('- Toàn bộ %s mã cơ hội trong file không tồn tại trên hệ thống CRM (VD: %s).\nVui lòng kiểm tra lại cột mã cơ hội.') % (
                        len(list_name_id_sequence), ', '.join(list_name_id_sequence[:5]))

                raise ValidationError(err_msg)

            lead_context = {
                'crm_create': True,
                'th_test_import': True,
                'update_import': True,
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }

            leads_to_update.sudo().with_context(**lead_context).write({
                'th_admission_list_id': rec.id,
                'th_check_admission': True
            })

            rec.sudo().write({
                'state': 'complete',
                'th_settlement_batch': True
            })

            found_codes = set(crm_leads.mapped('name_id_sequence'))
            missing_codes = [c for c in list_name_id_sequence if c not in found_codes]
            already_leads = crm_leads.filtered(lambda l: l.th_check_admission and l.id not in leads_to_update.ids)

            updated_count = len(leads_to_update)
            missing_count = len(missing_codes)
            already_count = len(already_leads)

            # Phân tích nguyên nhân cụ thể cho từng mã lỗi / không duyệt được
            missing_details = []
            if missing_codes:
                all_missing_leads = self.env['crm.lead'].sudo().search([('name_id_sequence', 'in', missing_codes)])
                lead_by_code = {l.name_id_sequence: l for l in all_missing_leads}
                for code in missing_codes:
                    l = lead_by_code.get(code)
                    info = excel_lead_info.get(code, {})
                    row_idx = info.get('row', '')
                    st_name = info.get('name') or (l.name if l else '')
                    
                    if not l:
                        reason = '<span style="color: #dc3545;">Mã không tồn tại trên CRM</span>'
                    elif l.th_is_a_duplicate_opportunity:
                        reason = '<span style="color: #fd7e14;">Cơ hội bị đánh dấu trùng lặp</span>'
                    elif l.th_origin_id != rec.th_origin_id:
                        other_school = l.th_origin_id.name or 'Chưa phân trường'
                        reason = f'<span style="color: #e83e8c;">Thuộc trường khác ({other_school})</span>'
                    elif l.th_check_admission:
                        batch = l.th_admission_list_id.name or 'Đợt khác'
                        reason = f'<span style="color: #6f42c1;">Đã xét tuyển từ trước ({batch})</span>'
                    else:
                        reason = '<span style="color: #6c757d;">Không đủ điều kiện xét tuyển</span>'
                    
                    missing_details.append({
                        'row': row_idx,
                        'code': code,
                        'name': st_name,
                        'reason': reason
                    })

            # Ghi Log note vào Chatter và tab Nhật ký
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            user_name = self.env.user.name or ''
            log_body = f"""
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 13px; line-height: 1.5;">
                <div style="background-color: #f8f9fa; border-left: 4px solid #17a2b8; padding: 10px 14px; margin-bottom: 12px; border-radius: 2px;">
                    <h4 style="margin: 0 0 6px 0; color: #117a8b; font-size: 15px;">
                        <i class="fa fa-list-alt"></i> Kết quả duyệt Danh sách xét tuyển
                    </h4>
                    <div style="color: #495057;">
                        <b>Người thực hiện:</b> {user_name} | <b>Thời gian:</b> {now_str}<br/>
                        <b>Tổng số trong file Excel:</b> <b>{len(list_name_id_sequence)}</b> | 
                        <span style="color: #28a745; font-weight: bold;">Duyệt mới: {updated_count}</span>
            """
            if already_count > 0:
                log_body += f""" | <span style="color: #6c757d;">Đã xét từ trước: {already_count}</span>"""
            if missing_count > 0:
                log_body += f""" | <span style="color: #dc3545; font-weight: bold;">Không hợp lệ/Lỗi: {missing_count}</span>"""

            log_body += """
                    </div>
                </div>
            """

            # Bảng danh sách sinh viên / cơ hội bị lỗi hoặc không duyệt được
            if missing_details:
                log_body += f"""
                <div style="margin-top: 14px;">
                    <h5 style="color: #dc3545; margin: 0 0 6px 0; font-size: 13px;">
                        <i class="fa fa-exclamation-triangle"></i> Danh sách cơ hội KHÔNG ĐƯỢC DUYỆT ({len(missing_details)}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; background-color: #fff; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #fff3cd; color: #856404; text-align: left;">
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; width: 45px; text-align: center;">Dòng</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; width: 100px;">Mã cơ hội</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6;">Họ và tên</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6;">Nguyên nhân không được duyệt</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for m in missing_details:
                    log_body += f"""
                            <tr>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; text-align: center;">{m['row']}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; font-weight: bold;">{m['code']}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{m['name']}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{m['reason']}</td>
                            </tr>
                    """
                log_body += """
                        </tbody>
                    </table>
                </div>
                """

            # Danh sách cơ hội đã được duyệt trước đó
            if already_leads:
                log_body += f"""
                <div style="margin-top: 14px;">
                    <h5 style="color: #6c757d; margin: 0 0 6px 0; font-size: 13px;">
                        <i class="fa fa-info-circle"></i> Danh sách cơ hội ĐÃ ĐƯỢC DUYỆT TỪ TRƯỚC ({len(already_leads)}):
                    </h5>
                    <table style="width: 100%; border-collapse: collapse; font-size: 12px; background-color: #fff; border: 1px solid #dee2e6;">
                        <thead>
                            <tr style="background-color: #e2e3e5; color: #383d41; text-align: left;">
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6; width: 100px;">Mã cơ hội</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6;">Họ và tên</th>
                                <th style="padding: 6px 8px; border: 1px solid #dee2e6;">Đợt xét tuyển hiện tại</th>
                            </tr>
                        </thead>
                        <tbody>
                """
                for al in already_leads:
                    batch_name = al.th_admission_list_id.name or 'Chưa rõ'
                    log_body += f"""
                            <tr>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6; font-weight: bold;">{al.name_id_sequence or ''}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{al.name or al.contact_name or ''}</td>
                                <td style="padding: 5px 8px; border: 1px solid #dee2e6;">{batch_name}</td>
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
            rec.th_import_log = log_body
            rec.message_post(body=log_body, message_type='comment', subtype_xmlid='mail.mt_note')

            msg = _('Đã duyệt thành công %s cơ hội.') % updated_count
            if already_count > 0:
                msg += _(' (%s cơ hội đã ở trạng thái chờ xét tuyển)') % already_count
            if missing_count > 0:
                msg += _(' (%s mã không tìm thấy trong trường này)') % missing_count

            if len(self) == 1:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Duyệt danh sách xét tuyển'),
                        'message': msg,
                        'type': 'success',
                        'sticky': False,
                        'next': {'type': 'ir.actions.client', 'tag': 'reload'}
                    }
                }
        return True

    def action_reset_draft(self):
        for rec in self:
            if rec.th_settlement:
                raise ValidationError(_('Danh sách này đã có quyết định trúng tuyển hoàn thành, không thể hoàn tác!'))
            leads = self.env['crm.lead'].sudo().search([('th_admission_list_id', '=', rec.id)])
            lead_context = {
                'crm_create': True,
                'th_test_import': True,
                'update_import': True,
                'tracking_disable': True,
            }
            if leads:
                leads.sudo().with_context(**lead_context).write({
                    'th_admission_list_id': False,
                    'th_check_admission': False,
                })
            rec.sudo().write({
                'state': 'draft',
                'th_settlement_batch': False,
            })
            now_str = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            draft_msg = _(
                '<p><i class="fa fa-undo" style="color: #6c757d;"></i> '
                '<b>Đã hoàn tác Danh sách xét tuyển</b> bởi <b>%s</b> vào lúc <b>%s</b>.<br/>'
                'Đã đưa các cơ hội về trạng thái chưa duyệt xét tuyển.</p>'
            ) % (self.env.user.name or '', now_str)
            rec.message_post(body=draft_msg, message_type='comment', subtype_xmlid='mail.mt_note')
        return True

    def _compute_th_crm_lead_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search([
                ('th_admission_list_id', '=', rec.id),
                ('th_check_admission', '=', True)
            ])
            rec.th_crm_lead_count = len(lead_lists.ids)

    def action_open_crm_lead(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_crm.crm_lead_view_act')
        lead_lists = self.env['crm.lead'].search([
            ('th_admission_list_id', '=', self.id),
            ('th_check_admission', '=', True)
        ])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0}
        return action

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if self.search_count([('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)], limit=1) > 0:
                raise ValidationError("Tên danh sách xét tuyển %s đã tồn tại." % rec.name)
