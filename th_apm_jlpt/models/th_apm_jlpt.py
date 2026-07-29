from odoo import api, fields, models
import json


class ThApmJlpt(models.Model):
    _inherit = 'th.apm'

    th_campaign_jlpt_ids = fields.Many2many(
        comodel_name='th.apm.campaign',
        string='Domain JLPT Campaigns',
        compute='_compute_th_campaign_jlpt_ids'
    )
    th_product_jlpt_domain = fields.Char(
        string='Domain jlpt product',
        compute='_compute_th_product_jlpt_domain'
    )
    th_jlpt_product_category_domain = fields.Char(
        string='Domain jlpt Product Categories',
        compute='_compute_th_product_jlpt_category'
    )

    # domain nhóm sản phẩm có dòng sản phẩm jlpt
    @api.depends('th_product_category_ids')
    def _compute_th_product_jlpt_category(self):
        for record in self:
            domain = []
            jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
            if jlpt_origin:
                domain = [('th_origin_ids', 'in', [jlpt_origin.id])]
            record.th_jlpt_product_category_domain = json.dumps(domain)

    # domain sản phẩm có dòng sản phẩm jlpt
    @api.depends('th_product_ids')
    def _compute_th_product_jlpt_domain(self):
        for record in self:
            domain = []
            jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
            if jlpt_origin:
                domain = [('categ_id.th_origin_ids', 'in', [jlpt_origin.id])]
            record.th_product_jlpt_domain = json.dumps(domain)

    # domain chiến dịch có dòng sản phẩm jlpt
    @api.depends('th_campaign_id')
    def _compute_th_campaign_jlpt_ids(self):
        for record in self:
            jlpt_origin = self.env.ref('th_apm_jlpt.th_origin_jlpt')
            if jlpt_origin:
                record.th_campaign_jlpt_ids = self.env['th.apm.campaign'].search(
                    [('th_origin_id', '=', jlpt_origin.id), ('state', '=', 'approve')]
                ).ids
            else:
                record.th_campaign_jlpt_ids = []
