from odoo import fields, models, api, _
import json

from odoo.exceptions import ValidationError


class ThApmCampaign(models.Model):
    _inherit = "th.apm.campaign"

    th_diving_ring_domain_ome_ids = fields.Many2many(
        comodel_name='th.apm.dividing.ring',
        string='Domain Vòng chia',
        compute='_compute_th_diving_ring_domain_ome_ids'
    )


    @api.depends('th_origin_id')
    def _compute_th_diving_ring_domain_ome_ids(self):
        for rec in self:
            try:
                vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc', False)
                if vmc_origin:
                    rec.th_diving_ring_domain_ome_ids = self.env['th.apm.dividing.ring'].search([('th_origin_id', '=', vmc_origin.id), ('th_is_opportunity_dividing', '=', True)])
                else:
                    rec.th_diving_ring_domain_ome_ids = self.env['th.apm.dividing.ring'].search([('th_is_opportunity_dividing', '=', True)])
            except Exception as e:
                rec.th_diving_ring_domain_ome_ids = self.env['th.apm.dividing.ring'].search([('th_is_opportunity_dividing', '=', True)])
        return rec

    @api.constrains('th_apm_divide_ring_ids')
    def _check_divide_ring_ids_limit(self):
        for rec in self:
            campaign_auto = self.env.ref('th_apm.campaign_lead_auto', raise_if_not_found=False)
            campaign_ome = self.env.ref('th_apm.campaign_lead_ome', raise_if_not_found=False)

            if campaign_auto and campaign_ome and rec.id in (campaign_auto.id, campaign_ome.id):
                if len(rec.th_apm_divide_ring_ids) > 1:
                    raise ValidationError(
                        _("Các chiến dịch từ web chỉ được phép chọn 1 vòng chia.")
                    )
