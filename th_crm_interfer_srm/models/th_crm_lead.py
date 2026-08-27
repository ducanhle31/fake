from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class ThCrmLead(models.Model):
    _inherit = "crm.lead"
    has_been_created_to_srm = fields.Boolean('Đã tạo sinh viên sang SRM', default=False)

    def write(self, values):
        res = super(ThCrmLead, self).write(values)

        if values.get('stage_id', False):
            srm_module = self.env.ref('th_setup_parameters.th_srm_module').id
            if not self.has_been_created_to_srm and not self._context.get('divide_caregivers'):
                for rec in self:
                    if rec.stage_id.is_won == True:
                        val = {
                            'th_partner_id': rec.partner_id.id,
                            'th_code': rec.partner_id.th_customer_code,
                            'th_customer_code_gf': rec.th_customer_code_gf,
                            'th_origin_id': rec.th_origin_id.id,
                            'th_student_code': rec.th_student_code if rec.th_student_code else rec.name.split(']')[0].strip('['),
                            'th_acceptance': rec.th_acceptance,
                            'th_class': rec.th_class,
                            'th_major_id': rec.th_major_id.id,
                            'th_graduation_system_id': rec.th_graduation_system_id.id,
                            'th_specialization_class': rec.th_class_detail,
                            'th_student_profile_id': rec.th_student_profile_id.id,
                            'th_caregiver_in_CRM_id': rec.user_id.id,
                            'th_crm_lead_id': rec.id,
                            'th_owner_id': rec.th_ownership_id.id,
                            'th_source_group_id': rec.th_source_group_id.id,
                            'th_opportunity_code_crm': rec.name.split(']')[0].strip('['),
                        }
                        rec.env["th.student"].sudo().create(val)
                        self.has_been_created_to_srm = True
                        if srm_module not in rec.partner_id.th_module_ids.ids:
                            rec.partner_id.sudo().write({'th_module_ids': [(4, srm_module)]})
                        # rec.partner_id.th_module_ids = [(4, srm_module)]
        if values.get('th_ownership_id') and self.has_been_created_to_srm:
            srm_lead = self.env['th.student'].search([('th_crm_lead_id','=',self.id)])
            if srm_lead:
                srm_lead.write({
                    'th_owner_id': self.th_ownership_id
                })
        if 'th_graduation_system_id' in values and self.has_been_created_to_srm:
            srm_lead = self.env['th.student'].search([('th_crm_lead_id', '=', self.id)], limit=1)
            if srm_lead:
                srm_lead.write({
                    'th_graduation_system_id': values.get('th_graduation_system_id')
                })

        return res

