from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
import xlrd
import base64

class ThAdmissionList(models.Model):
    _name = "th.admission.list"
    _description = "Danh sách cơ hội chờ xét tuyển"

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    name = fields.Char(string='Danh sách')
    th_settlement = fields.Boolean("Đã có quyết định trúng tuyển")
    th_settlement_batch = fields.Boolean("Đợt đã xét")
    th_origin_id = fields.Many2one('th.origin', string='Trường')
    th_crm_level_ids = fields.Many2many(comodel_name='crm.stage', string="Mối quan hệ", domain="[('th_type', '=', 'crm')]")
    th_crm_lead_count = fields.Integer(compute='_compute_th_crm_lead_count')
    th_crm_lead_ids = fields.One2many('crm.lead', 'th_admission_list_id', string="Cơ hội")
    th_admission_list = fields.Binary(string="Danh sách cơ hội chờ xét tuyển")
    th_file_name = fields.Char()
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)

    def action_take_lists(self):
        view_id = self.env.ref('th_crm.th_crm_lead_tree_view_admission_decision').id
        lead_lists = self.env['crm.lead'].search(
            [('th_origin_id', '=', self.th_origin_id.id), ('stage_id', 'in', self.th_crm_level_ids.ids),('th_check_admission', '=', False), ('th_is_a_duplicate_opportunity', '=', False)])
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
    def action_check_list(self):
        for rec in self:
            if not rec.th_admission_list:
                raise ValidationError(_('Cần thiết lập danh sách cơ hội chờ xét tuyển!'))
            else:
                wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_admission_list))
                sheet = wb.sheet_by_index(0)
                list_name_id_sequence = []
                # Duyệt qua từng dòng trong file Excel
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    th_code_str = str(row[0]) if row[0] else None
                    if th_code_str:
                        name_id_sequence = th_code_str.split('.')[0]
                        list_name_id_sequence.append(name_id_sequence)

                crm_leads_id = self.env['crm.lead'].sudo().search([
                    ('name_id_sequence', 'in', list_name_id_sequence),
                    ('th_origin_id', '=', rec.th_origin_id.id),
                    ('th_check_admission', '=', False),
                    ('th_is_a_duplicate_opportunity', '=', False)
                ])
                # Cập nhật toàn bộ lead
                if crm_leads_id:
                    crm_leads_id.sudo().write({
                        'th_admission_list_id': rec.id,
                        'th_check_admission': True
                    })

                    # Cập nhật th_settlement_batch sau khi hoàn thành tất cả
                    rec.sudo().write({
                        'th_settlement_batch': True
                    })
        return True

    def _compute_th_crm_lead_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search(
                [('th_admission_list_id', '=', rec.id), ('th_check_admission', '=', True)])
            rec.th_crm_lead_count = len(lead_lists.ids)

    def action_open_crm_lead(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_crm.crm_lead_view_act')
        lead_lists = self.env['crm.lead'].search(
            [('th_admission_list_id', '=', self.id),('th_check_admission', '=', True)])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0}
        return action

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            if self.search_count(
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)], limit=1) > 0:
                raise ValidationError("Tên danh sách xét tuyển %s đã tồn tại." % rec.name)