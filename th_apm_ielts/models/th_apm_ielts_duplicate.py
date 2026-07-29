from odoo import (api, fields, models)


class ThApmIeltsDuplicate(models.Model):
    _inherit = 'th.apm'

    def action_view_history(self):
        self.ensure_one()
        apm_id = self.sudo().search([('th_partner_id', '=', self.th_partner_id.id), ('th_origin_id', '=', self.th_origin_id.id),
                                     ('id', '!=', self.id), ('th_is_a_duplicate_opportunity', '=', False)], order='id asc')
        if len(apm_id) > 1:
            apm_id = self.env['th.apm'].sudo().search(
                [('id', '!=', self.id), ('th_origin_id', '=', self.th_origin_id.id),
                 ('th_partner_id', '=', self.th_partner_id.id), ('th_is_a_duplicate_opportunity', '=', False),
                 ('th_is_close_lead', '=', False)])
            if not apm_id:
                apm_id = self.env['crm.lead'].sudo().search(
                    [('id', '!=', self.id), ('th_origin_id', '=', self.th_origin_id.id),
                     ('th_partner_id', '=', self.th_partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)], limit=1)
        for apm in apm_id:
            if not self.env['th.care.history.ielts'].search([('th_apm_lead_old_id', '=', apm.id), ('th_apm_lead_new_id', '=', self.id)]):
                self.env['th.care.history.ielts'].create({'th_apm_lead_old_id': apm.id,
                                                    'th_apm_lead_new_id': self.id})
        return {
            'name': 'Lịch sử chăm sóc',
            'view_mode': 'tree,form',
            'res_model': "th.care.history.ielts",
            'type': 'ir.actions.act_window',
            'target': 'target',
            'domain': [('th_apm_lead_new_id', '=', self.id)],
        }


