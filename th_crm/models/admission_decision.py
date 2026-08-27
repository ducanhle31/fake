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

            # Đọc Excel
            wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_attachment_id))
            sheet = wb.sheet_by_index(0)

            # Tạo dict map
            data_map = {}
            for i in range(1, sheet.nrows):
                row = sheet.row_values(i)
                lead_code = str(row[0])
                data_map[lead_code] = {
                    'th_class': str(row[11]),
                    'th_class_detail': str(row[9]),
                    'th_decision': str(row[14]),
                    'th_student_code': str(row[8]).split('.')[0]
                }

            lead_codes = list(data_map.keys())

            # lấy toàn bộ lead 1 lần
            leads = self.env['crm.lead'].sudo().search([
                ('name_id_sequence', 'in', lead_codes),
                ('th_origin_id', '=', rec.th_origin_id.id),
                ('th_check_admission', '=', True),
                ('th_admission_list_id', 'in', rec.th_admission_list_id.ids)
            ])

            # Tạo danh sách các dict cập nhật
            values_list = []
            for lead in leads:
                data = data_map.get(lead.name_id_sequence)
                if not data:
                    continue
                th_admission_status = False if data['th_decision'] else 'fail'
                values_list.append({
                    'id': lead.id,
                    'th_admission_decision': False if th_admission_status else True,
                    'th_decision_id': rec.id,
                    'th_student_code': data['th_student_code'] or False,
                    'th_class': data['th_class'] or False,
                    'th_class_detail': data['th_class_detail'] or False,
                    'th_admission_status': th_admission_status,
                    'th_acceptance': rec.name or False
                })

            # update batch
            # (Không for từng lead nữa)
            if values_list:
                for vals in values_list:
                    lead_id = vals.pop('id')
                    leads.browse(lead_id).sudo().write(vals)

            # Update admission list
            rec.th_admission_list_id.write({'th_settlement': True})

            # Set state
            rec.state = 'complete'

        return True
        for rec in self:
            if not rec.th_attachment_id:
                raise ValidationError(_('Cần thiết lập danh sách trúng tuyển!'))
            else:
                wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_attachment_id))
                sheet = wb.sheet_by_index(0)
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    th_lead_code = str(row[0])
                    th_class = str(row[11])
                    th_class_detail = str(row[9])
                    th_student_code = str(row[8]).split('.')[0]
                    # try:
                    #     th_student_code_check = float(str(row[1]))
                    #     if th_student_code_check:
                    #         th_student_code = int(th_student_code_check)
                    # except ValueError:
                    #     pass

                    # if row[11] and row[12]:
                    #     email = str(row[11])
                    #     phone_str = str(row[12])
                    #     phone = phone_str.split('.')[0]
                    #     partner = self.env['res.partner'].search(['|', '|',
                    #                                               ('phone', '=',phone),
                    #                                               ('th_phone2', '=', phone),
                    #                                               ('email', '=', email)], limit=1)
                    # elif row[11] and not row[12]:
                    #     email = str(row[11])
                    #     partner = self.env['res.partner'].search([('email', '=', email)], limit=1)
                    # elif not row[11] and row[12]:
                    #     phone_str = str(row[12])
                    #     phone = phone_str.split('.')[0]
                    #     partner = self.env['res.partner'].search(
                    #         ['|', ('phone', '=', phone), ('th_phone2', '=', phone)], limit=1)
                    # elif not row[11] and not row[12]:
                    #     continue
                    crm_lead_id = self.env['crm.lead'].sudo().search(
                        [('name_id_sequence', '=', th_lead_code), ('th_origin_id', '=', rec.th_origin_id.id),
                         ('th_check_admission', '=', True), ('th_admission_list_id', 'in', rec.th_admission_list_id.ids)])
                    if crm_lead_id:
                        for lead in crm_lead_id:
                            lead.sudo().write({'th_admission_decision': True,
                                       'th_decision_id': rec.id,
                                        'th_student_code': th_student_code if th_student_code else False,
                                        'th_class': th_class if th_class else False,
                                        'th_class_detail': th_class_detail if th_class_detail else False,
                                        'th_acceptance': rec.name if rec.name else False})
                            # if lead.th_student_profile_id:
                            #     lead.th_student_profile_id.sudo().write({'th_decision_name': rec.name,
                            #                'th_decision_date': rec.th_decision_date,
                            #                'th_student_code': row[8] if row[8] else False,})
                th_admission_list_id = self.env['th.admission.list'].search([('id', 'in', rec.th_admission_list_id.ids)])
                for rec1 in th_admission_list_id:
                    rec1.sudo().write({'th_settlement': True})
            rec.state = 'complete'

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