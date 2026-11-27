from odoo import fields, models

class ThUniversity(models.Model):
    _inherit = "th.origin"

    def th_action_view_lead(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_crm.th_crm_lead_action_pipeline")
        context = {
            'create': 1,
            'default_type': 'opportunity',
            'default_th_origin_id': self.id,
            # 'search_default_th_last_check': 1,
        }
        if self._context.get('archives') == True:
            action = self.env["ir.actions.actions"]._for_xml_id("th_crm.th_crm_lead_action_archives")
            context = {'invisible_university': True, 'default_th_storage': True,'default_th_origin_id': self.id}
            action['domain'] = [('type','=','opportunity'), ('th_storage', '=', True),('th_origin_id', '=', self.id)]
        elif self._context.get('profile') == True:
            action = self.env["ir.actions.actions"]._for_xml_id("th_setup_parameters.th_student_profile_view_act")
            context = {'create': 1, 'default_th_origin_id': self.id, 'search_default_group_by_university': 0,
                       'search_default_group_by_batches_profile': 1}
            action['domain'] = [('th_origin_id', '=', self.id)]
        action['display_name'] = self.name
        action['context'] = context
        return action
