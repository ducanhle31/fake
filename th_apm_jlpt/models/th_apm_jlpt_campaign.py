from odoo import fields, models, api


class ThApmJlptCampaign(models.Model):
    _inherit = "th.apm.campaign"

    th_diving_ring_jlpt_domain_ids = fields.Many2many(
        comodel_name='th.apm.dividing.ring',
        string='Domain Vòng chia jlpt',
        compute='_compute_th_diving_ring_jlpt_domain_ids'
    )

    # Domain vòng chia theo dòng sản phẩm jlpt
    @api.depends('th_origin_id')
    def _compute_th_diving_ring_jlpt_domain_ids(self):
        for rec in self:
            try:
                jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
                if jlpt_origin:
                    rec.th_diving_ring_jlpt_domain_ids = self.env['th.apm.dividing.ring'].search(
                        [('th_origin_id', '=', jlpt_origin.id), ('th_is_opportunity_dividing', '=', True)])
                else:
                    rec.th_diving_ring_jlpt_domain_ids = self.env['th.apm.dividing.ring'].search(
                        [('th_is_opportunity_dividing', '=', True)])
            except Exception as e:
                rec.th_diving_ring_jlpt_domain_ids = self.env['th.apm.dividing.ring'].search(
                    [('th_is_opportunity_dividing', '=', True)])
        return rec
