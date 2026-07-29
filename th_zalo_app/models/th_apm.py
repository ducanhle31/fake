from odoo import api, fields, models, _


class ApmLead(models.Model):
    _inherit = 'th.apm'

    th_zalo_lead = fields.Boolean(string='Zalo Lead')

    @api.model
    def th_create_apm(self, vals=None):
        th_partner_reference_id = self.env['res.partner']
        if vals.get('th_utm_source', False):
            th_partner_reference_id = self.env['res.partner'].search([('th_affiliate_code', '=', vals.get('th_utm_source', False))], limit=1)
        apm_state = self.env['th.apm.level'].search([('th_first_status', '=', True)], limit=1)
        apm_lead = self.env['th.apm'].with_context(from_2e_sale_order=True).create({
            'th_stage_id': apm_state.id,
            'name': 'MỚI',
            'th_partner_id': vals.get('partner_id', False),
            'th_partner_reference_id': th_partner_reference_id.id if th_partner_reference_id else False,
            'th_ownership_unit_id': self.env.ref('th_setup_parameters.th_aum_ownership_unit').id,
            'th_status_detail_id': self.env.ref('th_apm.th_no_process_detail').id,
            'th_status_category_id': self.env.ref('th_apm.th_no_process_category').id,
            'th_source_group_id': self.env.ref('th_apm.th_no_process_source').id,
            'th_product_ids': [(6, 0, vals.get('product_ids', []))],
            'th_campaign_id': self.env.ref('th_zalo_app.campaign_zalo_app').id,
            'th_origin_id': self.env.ref('th_setup_parameters.th_origin_vmc').id,
        })
        return apm_lead.id
