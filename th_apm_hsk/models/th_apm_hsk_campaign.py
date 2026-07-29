from odoo import fields, models, api


class ThApmHskCampaign(models.Model):
    _inherit = "th.apm.campaign"

    th_diving_ring_hsk_domain_ids = fields.Many2many(
        comodel_name='th.apm.dividing.ring',
        string='Domain Vòng chia hsk',
        compute='_compute_th_diving_ring_hsk_domain_ids'
    )

    # Domain vòng chia theo dòng sản phẩm hsk
    @api.depends('th_origin_id')
    def _compute_th_diving_ring_hsk_domain_ids(self):
        for rec in self:
            try:
                hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
                if hsk_origin:
                    rec.th_diving_ring_hsk_domain_ids = self.env['th.apm.dividing.ring'].search(
                        [('th_origin_id', '=', hsk_origin.id), ('th_is_opportunity_dividing', '=', True)])
                else:
                    rec.th_diving_ring_hsk_domain_ids = self.env['th.apm.dividing.ring'].search(
                        [('th_is_opportunity_dividing', '=', True)])
            except Exception as e:
                rec.th_diving_ring_hsk_domain_ids = self.env['th.apm.dividing.ring'].search(
                    [('th_is_opportunity_dividing', '=', True)])
        return rec
