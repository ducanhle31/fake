from odoo import models, fields


class ThUniversity(models.Model):
    _inherit = 'th.origin'

    def th_action_view_lead_srm_b2b(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_srm_b2b.th_srm_b2b_action_menu_student_list")
        context = {
            'create': 0,
            'delete': 0,
            'default_th_origin_id': self.id,
        }
        action['display_name'] = self.name
        action['context'] = context
        return action
