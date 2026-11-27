from odoo import api, fields, models
import json


class ThApmIelts(models.Model):
    _inherit = 'th.apm'

    th_campaign_ielts_ids = fields.Many2many(
        comodel_name='th.apm.campaign',
        string='Domain eIELTS Campaigns',
        compute='_compute_th_campaign_ielts_ids'
    )
    th_product_ielts_domain = fields.Char(
        string='Domain ielts product',
        compute='_compute_th_product_ielts_domain'
    )
    th_ielts_product_category_domain = fields.Char(
        string='Domain ielts Product Categories',
        compute='_compute_th_product_ielts_category'
    )

    # domain nhóm sản phẩm có dòng sản phẩm ielts
    @api.depends('th_product_category_ids')
    def _compute_th_product_ielts_category(self):
        for record in self:
            domain = []
            ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
            if ielts_origin:
                domain = [('th_origin_ids', 'in', [ielts_origin.id])]
            record.th_ielts_product_category_domain = json.dumps(domain)

    # domain sản phẩm có dòng sản phẩm ielts
    @api.depends('th_product_ids')
    def _compute_th_product_ielts_domain(self):
        for record in self:
            domain = []
            ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
            if ielts_origin:
                domain = [('categ_id.th_origin_ids', 'in', [ielts_origin.id])]
            record.th_product_ielts_domain = json.dumps(domain)

    # domain chiến dịch có dòng sản phẩm ielts
    @api.depends('th_campaign_id')
    def _compute_th_campaign_ielts_ids(self):
        for record in self:
            ielts_origin = self.env.ref('th_setup_parameters.th_origin_ielts')
            if ielts_origin:
                record.th_campaign_ielts_ids = self.env['th.apm.campaign'].search(
                    [('th_origin_id', '=', ielts_origin.id), ('state', '=', 'approve')]
                ).ids
            else:
                record.th_campaign_ielts_ids = []
