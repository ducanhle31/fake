from odoo import fields, models

class ThUniversity(models.Model):
    _inherit = "th.origin"

    def th_action_view_lead(self):
        action = super().th_action_view_lead()
        if self._context.get('archives', False) and self._context.get('b2b', False):
            action = self.env["ir.actions.actions"]._for_xml_id("th_crm_b2b.th_crm_b2b_lead_action_archives")
            action['display_name'] = self.name
        elif self._context.get('b2b', False):
            action = self.env["ir.actions.actions"]._for_xml_id("th_crm_b2b.th_crm_b2b_lead_action_pipeline")
            action['display_name'] = self.name
        elif self._context.get('profile_b2b') == True:
            action = self.env["ir.actions.actions"]._for_xml_id("th_setup_parameters.th_student_profile_view_act")
            context = {'default_th_origin_id': self.id, 'search_default_group_by_university': 0,
                       'search_default_group_by_batches_profile': 1}
            action['domain'] = [('th_origin_id', '=', self.id)]
            action['display_name'] = self.name
            action['context'] = context
        return action
