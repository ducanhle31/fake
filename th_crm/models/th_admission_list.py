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
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    partner = self.env['res.partner']
                    if row[0]:
                        # email = str(row[3])
                        th_code_str = str(row[0])
                        name_id_sequence = th_code_str.split('.')[0]
                        # partner = self.env['res.partner'].search([('th_customer_code', '=', th_customer_code)], limit=1)
                    # elif row[3] and not row[4]:
                    #     email = str(row[3])
                    #     partner = self.env['res.partner'].search([('email', '=', email)], limit=1)
                    # elif not row[3] and row[4]:
                    #     phone_str = str(row[4])
                    #     phone = phone_str.split('.')[0]
                    #     partner = self.env['res.partner'].search(
                    #         ['|', ('phone', '=', phone), ('th_phone2', '=', phone)], limit=1)
                    else:
                        continue
                    # crm_leads_id = self.env['crm.lead'].search(
                    #     [('partner_id', '=', partner.id), ('th_origin_id', '=', rec.th_origin_id.id),
                    #      ('stage_id', 'in', rec.th_crm_level_ids.ids),('th_check_admission', '=', False), ('th_is_a_duplicate_opportunity', '=', False)])
                    crm_leads_id = self.env['crm.lead'].sudo().search(
                        [('name_id_sequence', '=', name_id_sequence), ('th_origin_id', '=', rec.th_origin_id.id),
                         ('th_check_admission', '=', False), ('th_is_a_duplicate_opportunity', '=', False)])
                    if crm_leads_id:
                        for lead in crm_leads_id:
                            lead = lead.sudo()
                            lead.th_admission_list_id = rec.id
                            lead.change_admission()
                            rec.th_settlement_batch = True
    def _compute_th_crm_lead_count(self):
        for rec in self:
            lead_lists = self.env['crm.lead'].search(
                [('th_admission_list_id', '=', self.id), ('th_check_admission', '=', True)])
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
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên danh sách xét tuyển %s đã tồn tại." % rec.name)