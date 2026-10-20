from odoo import models, fields, api, tools
from lxml import html


class ThCheckAllInteractWizardAPM(models.TransientModel):
    _inherit = "th.check.all.interact.wizard"

    def th_apm_ome_action_open_lognote_list(self):
        """ Mở list view chứa lognote theo điều kiện đã chọn """
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách Lognote',
            'view_mode': 'tree',
            'res_model': 'mail.message',
            'domain': self.th_apm_ome_get_domain_for_lognote(),
            'context': {'create': False, 'edit': False, 'delete': False},
            'view_id': self.env.ref('th_apm.th_apm_view_message_tree').id,
        }

    def th_apm_ome_get_domain_for_lognote(self):
        """ Lấy domain cho list view """
        vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
        domain = [
            ('message_type', '=', 'comment'),
            ('model', '=', 'th.apm'),
        ]
        if self.th_apm_user_id:
            domain.append(('create_uid', '=', self.th_apm_user_id.id))
            apm_ids = self.env['th.apm'].search([('th_origin_id', '=', vmc_origin.id)]).ids
            if apm_ids:
                domain.append(('res_id', 'in', apm_ids))
            else:
                domain.append(('res_id', '=', -1))  # Không có kết quả

        return domain
