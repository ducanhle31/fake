from odoo import api, fields, models
import json


class ThApmHsk(models.Model):
    _inherit = 'th.apm'

    th_campaign_hsk_ids = fields.Many2many(
        comodel_name='th.apm.campaign',
        string='Domain HSK Campaigns',
        compute='_compute_th_campaign_hsk_ids'
    )
    th_product_hsk_domain = fields.Char(
        string='Domain hsk product',
        compute='_compute_th_product_hsk_domain'
    )
    th_hsk_product_category_domain = fields.Char(
        string='Domain hsk Product Categories',
        compute='_compute_th_product_hsk_category'
    )

    # domain nhóm sản phẩm có dòng sản phẩm hsk
    @api.depends('th_product_category_ids')
    def _compute_th_product_hsk_category(self):
        for record in self:
            domain = []
            hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
            if hsk_origin:
                domain = [('th_origin_ids', 'in', [hsk_origin.id])]
            record.th_hsk_product_category_domain = json.dumps(domain)

    # domain sản phẩm có dòng sản phẩm hsk
    @api.depends('th_product_ids')
    def _compute_th_product_hsk_domain(self):
        for record in self:
            domain = []
            hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
            if hsk_origin:
                domain = [('categ_id.th_origin_ids', 'in', [hsk_origin.id])]
            record.th_product_hsk_domain = json.dumps(domain)

    # domain chiến dịch có dòng sản phẩm hsk
    @api.depends('th_campaign_id')
    def _compute_th_campaign_hsk_ids(self):
        for record in self:
            hsk_origin = self.env.ref('th_setup_parameters.th_origin_hsk')
            if hsk_origin:
                record.th_campaign_hsk_ids = self.env['th.apm.campaign'].search(
                    [('th_origin_id', '=', hsk_origin.id), ('state', '=', 'approve')]
                ).ids
            else:
                record.th_campaign_hsk_ids = []
