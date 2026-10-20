import xlsxwriter
import os
from odoo import fields,models, api, _, tools
import xlrd
import base64
import json
from odoo.modules.module import get_resource_path
from odoo.exceptions import ValidationError


class AdmissionDecision(models.Model):
    _name = "th.admission.decision"
    _description = "Quyết định trúng tuyển"
    READONLY_FIELD_STATES = {
        state: [('readonly', True)]
        for state in {'complete'}
    }

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    name = fields.Char(string="Tên quyết định")
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Nơi trúng tuyển", states=READONLY_FIELD_STATES)
    th_admission_list_id = fields.Many2many(comodel_name="th.admission.list", string="Danh sách xét tuyển", domain='th_admission_list_domain', states=READONLY_FIELD_STATES)
    th_admission_list_domain = fields.Char(compute="_compute_th_admission_list_domain")
    th_decision_ref = fields.Char(string="Quyết định trúng tuyển số")
    th_decision_date = fields.Date(string="Ngày có quyết định trúng tuyển")
    th_scan_attachment_id = fields.Binary(string="Bản Scan")
    th_file_name_scan = fields.Char()
    th_attachment_id = fields.Binary(string="Danh sách trúng tuyển", states=READONLY_FIELD_STATES)
    th_file_name = fields.Char()
    th_lead_ids = fields.Many2many(comodel_name="crm.lead", string="Cơ hội", ondelete='restrict')
    state = fields.Selection(selection=[('draft', 'Nháp'), ('complete', 'Hoàn thành')], string="Trạng thái", default="draft")
    data = fields.Binary(default=lambda self: self._th_default_data())
    data_name = fields.Char()
    th_crm_lead_count = fields.Integer(compute='_compute_th_crm_lead_count')
    th_added_enrollment_list = fields.Boolean(string="Đã có danh sách khai giảng", defaul=False)
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    def th_draft(self):
        for rec in self:
            rec.state = 'draft'

    def _th_default_data(self):
        file_path = get_resource_path('th_crm', 'static/xlsx/fileMauQdtt.xlsx')
        return base64.b64encode(open(file_path, 'rb') .read())

    def _compute_th_crm_lead_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search(
                [('th_decision_id', '=', rec.id), ('th_admission_decision', '=', True)])
            rec.th_crm_lead_count = len(lead_lists.ids)

    def th_action_confirm(self):
        for rec in self:
            if not rec.th_attachment_id:
                raise ValidationError(_('Cần thiết lập danh sách trúng tuyển!'))

            # 1. Đọc Excel
            wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_attachment_id))
            sheet = wb.sheet_by_index(0)
            if sheet.nrows <= 1:
                raise ValidationError(_('File Excel danh sách trúng tuyển không có dữ liệu!'))

            # 2. Tự động nhận diện index cột từ dòng tiêu đề (Header dòng 0)
            headers = [str(cell).strip().lower() for cell in sheet.row_values(0)]
            col_lead = 0
            col_student_code = 10
            col_class_detail = 11
            col_class = 13
            col_decision = 14

            for idx, h in enumerate(headers):
                if 'cơ hội' in h:
                    col_lead = idx
                elif 'mã sv' in h or 'mã sinh viên' in h:
                    col_student_code = idx
                elif h == 'lớp' or 'chuyên ngành' in h:
                    col_class_detail = idx
                elif 'khóa' in h:
                    col_class = idx
                elif 'trúng' in h:
                    col_decision = idx

            # 3. Tạo dict map dữ liệu an toàn
            data_map = {}
            for i in range(1, sheet.nrows):
                row = sheet.row_values(i)
                if not row or not any(row):
                    continue
                lead_code = str(row[col_lead]).strip().split('.')[0] if len(row) > col_lead and row[col_lead] else ''
                if not lead_code:
                    continue

                student_code = str(row[col_student_code]).strip().split('.')[0] if len(row) > col_student_code and row[col_student_code] != '' else False
                class_detail = str(row[col_class_detail]).strip() if len(row) > col_class_detail and row[col_class_detail] != '' else False
                class_name = str(row[col_class]).strip() if len(row) > col_class and row[col_class] != '' else False
                decision_val = str(row[col_decision]).strip() if len(row) > col_decision and row[col_decision] != '' else ''

                data_map[lead_code] = {
                    'th_student_code': student_code,      # Mã SV (Cột 10)
                    'th_class_detail': class_detail,      # Lớp chuyên ngành (Cột 11)
                    'th_class': class_name,               # Khóa (Cột 13)
                    'th_decision': decision_val,          # Trúng (Cột 14)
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
                    'Không tìm thấy cơ hội nào phù hợp!\n'
                    'Vui lòng kiểm tra lại: \n'
                    '1. Mã cơ hội trong file Excel có đúng với cơ hội thuộc Đợt xét tuyển đã chọn không.\n'
                    '2. Các cơ hội đã hoàn thành bước Xét tuyển (chờ xét tuyển) chưa.'
                ))

            # 5. KHÓA DÒNG (SELECT FOR UPDATE) - CHỐNG LỖI CONCURRENT UPDATE
            self.env.cr.execute(
                "SELECT id FROM crm_lead WHERE id IN %s FOR UPDATE",
                (tuple(leads.ids),)
            )
            if rec.th_admission_list_id:
                self.env.cr.execute(
                    "SELECT id FROM th_admission_list WHERE id IN %s FOR UPDATE",
                    (tuple(rec.th_admission_list_id.ids),)
                )

            # 6. Cập nhật dữ liệu cho từng lead
            lead_context = {
                'tracking_disable': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }

            for lead in leads:
                data = data_map.get(lead.name_id_sequence)
                if not data:
                    continue
                th_admission_status = False if data['th_decision'] else 'fail'
                vals = {
                    'th_admission_decision': False if th_admission_status else True,
                    'th_decision_id': rec.id,
                    'th_student_code': data['th_student_code'] or False,
                    'th_class': data['th_class'] or False,
                    'th_class_detail': data['th_class_detail'] or False,
                    'th_admission_status': th_admission_status,
                    'th_acceptance': rec.name or False
                }
                lead.with_context(**lead_context).write(vals)

            # 7. Cập nhật danh sách xét tuyển & Trạng thái quyết định
            rec.th_admission_list_id.write({'th_settlement': True})
            rec.state = 'complete'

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