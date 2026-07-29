from odoo import fields, models

class ThUniversity(models.Model):
    _inherit = "th.origin"

    def th_action_view_ccs_lead(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_cfs.th_ccs_lead_action")
        context = {
            'create': 1,
            'default_type': 'opportunity',
            'default_th_origin_id': self.id,
            # 'search_default_th_last_check': 1,
        }
        if self._context.get('view_ccs') == True:
            action = self.env["ir.actions.actions"]._for_xml_id("th_cfs.th_ccs_lead_action")
            context = {'create': 1, 'default_th_origin_id': self.id}
            action['domain'] = [('th_origin_id', '=', self.id), ('th_block_css_lead', '=', False)]
        action['display_name'] = self.name
        action['context'] = context
        return action
