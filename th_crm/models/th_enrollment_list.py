from odoo import fields, models, _, api
from odoo.exceptions import ValidationError
import base64
import xlrd
import json


class EnrollmentList(models.Model):
    _name = 'th.enrollment.list'
    _description = 'Danh sách khai giảng'
    READONLY_FIELD_STATES = {
        state: [('readonly', True)]
        for state in {'complete'}
    }

    name = fields.Char(string="Tên danh sách khai giảng")
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Nơi khai giảng", states=READONLY_FIELD_STATES)
    th_enrollment_list = fields.Binary(string="Danh sách khai giảng", states=READONLY_FIELD_STATES)
    th_admission_decision_id = fields.Many2one(comodel_name="th.admission.decision", string="Danh sách quyết định trúng tuyển", states=READONLY_FIELD_STATES)
    state = fields.Selection(selection=[('draft', 'Nháp'), ('complete', 'Hoàn thành')], string="Trạng thái",
                             default="draft")
    th_file_name = fields.Char()
    th_opportunity_enrollment_count = fields.Integer(compute='_compute_opportunity_enrollment_count')
    th_admission_decision_domain = fields.Char(compute="_compute_th_admission_decision_domain")
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    def th_action_confirm(self):
        for rec in self:
            if not rec.th_enrollment_list:
                raise ValidationError(_('Cần thiết lập danh sách trúng tuyển!'))
            else:
                wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_enrollment_list))
                sheet = wb.sheet_by_index(0)
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    # th_customer_code = str(row[0])
                    opportunity_code = str(row[0])
                    crm_lead_id = self.env['crm.lead'].search(
                        [('name_id_sequence', '=', opportunity_code), ('th_origin_id', '=', rec.th_origin_id.id)])
                    if crm_lead_id:
                        for lead in crm_lead_id:
                            if lead in self.env['crm.lead'].search([('th_decision_id', '=', self.th_admission_decision_id.id), ('th_admission_decision', '=', True)]):
                                lead.sudo().write({
                                    'th_enrollment_list_id': self.id,
                                    'th_enrollment_list': True
                                })
                            rec.th_admission_decision_id.write({
                                'th_added_enrollment_list': True
                            })
            rec.state = 'complete'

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