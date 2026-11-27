from odoo import models, fields, api, tools
from lxml import html


class ThCheckAllInteractWizardAPM(models.TransientModel):
    _inherit = "th.check.all.interact.wizard"

    def th_apm_vstep_action_open_lognote_list(self):
        """ Mở list view chứa lognote theo điều kiện đã chọn """
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách Lognote',
            'view_mode': 'tree',
            'res_model': 'th.staff.interact.log',
            'domain': self.th_apm_vstep_get_domain_for_lognote(),
            'context': {'create': False, 'edit': False, 'delete': False},
            'view_id': self.env.ref('th_setup_parameters.th_staff_interact_log_view_tree').id,
        }

    def th_apm_vstep_get_domain_for_lognote(self):
        """ Lấy domain cho list view """
        vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
        domain = [
            ("module", "=", "apm"),
            ("model", "=", "th.apm"),
            ("th_origin_id", "=", vstep_origin.id),
        ]
        if self.th_apm_user_id:
            domain.append(("user_id", "=", self.th_apm_user_id.id))

        return domain
