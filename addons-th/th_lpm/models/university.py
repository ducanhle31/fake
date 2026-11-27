from odoo import models, fields


class ThUniversity(models.Model):
    _inherit = 'th.origin'

    def action_project(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm.th_project_view_kanban_action")
        return action