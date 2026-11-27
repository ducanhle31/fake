from odoo import models, fields


class ThUniversity(models.Model):
    _inherit = 'th.origin'

    def th_action_view_lead_srm(self):
        if self.is_vstep:
            action = self.env["ir.actions.actions"]._for_xml_id("th_srm.action_menu_student_list_vstep")
            context = {
                'create': 0,
                'default_th_origin_id': self.id,
            }
            action['display_name'] = self.name
            action['context'] = context
            return action
        else:
            action = self.env["ir.actions.actions"]._for_xml_id("th_srm.action_menu_student_list")
            context = {
                'create': 1,
                'default_th_origin_id': self.id,
            }
            action['display_name'] = self.name
            action['context'] = context
            return action
