import json
from odoo import api, fields, models, _
class ThApmVstep(models.Model):
    _inherit = 'th.apm'
    th_campaign_vstep_ids = fields.Many2many(
        comodel_name='th.apm.campaign',
        string='Domain VSTEP Campaigns',
        compute='_compute_th_campaign_vstep_ids'
    )
    th_product_vstep_domain = fields.Char(string='Domain VSTEP product', compute='_compute_th_product_vstep_domain')
    th_vstep_product_category_domain = fields.Char(string='Domain VSTEP Product Categories',
                                                   compute='_compute_th_product_category')
    th_auto_update_products_vstep = fields.Boolean(string="Tự động cập nhật sản phẩm", default=False,
                                                 compute='_compute_auto_update_products_vstep')

    @api.depends('th_after_sales_care', 'th_order_history_ids')
    def _compute_auto_update_products_vstep(self):
        """Compute field kích hoạt tự động cập nhật sản phẩm"""
        for rec in self:
            rec.th_auto_update_products_vstep = rec.th_after_sales_care and bool(rec.th_order_history_ids)

            if rec.th_auto_update_products_vstep:
                rec._update_products_from_history()

    # Add inside the APMLead class

    def _update_products_from_history(self):
        """Cập nhật sản phẩm và dòng sản phẩm từ lịch sử mua hàng"""
        self.ensure_one()

        vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
        if not vstep_origin:
            return

        th_order_history_vstep_ids = self.th_order_history_ids.filtered(
            lambda oh: oh.th_origin_id and oh.th_origin_id.id == vstep_origin.id)
        if not self.th_after_sales_care or not th_order_history_vstep_ids:
            return

        product_ids = set()
        origin_ids = set()

        # Lấy danh sách sản phẩm và dòng sản phẩm vstep từ lịch sử mua hàng 
        for order_history in th_order_history_vstep_ids:
            for product in order_history.th_product_ids:
                product_ids.add(product.id)

            if order_history.th_origin_id:
                origin_ids.add(order_history.th_origin_id.id)

        if product_ids and not product_ids.issubset(set(self.th_product_ids.ids)):
            for product_id in product_ids:
                self.th_product_ids = [(4, product_id, 0)]

        if origin_ids and not origin_ids.issubset(set(self.th_origin_ids.ids)):
            for origin_id in origin_ids:
                self.th_origin_ids = [(4, origin_id, 0)]

            # Nếu chỉ có 1 dòng sản phẩm, tự động gán vào trường th_origin_id
            if len(origin_ids) == 1:
                self.th_origin_id = list(origin_ids)[0]
                
    # domain nhóm sản phẩm có dòng sản phẩm Vstep
    @api.depends('th_product_category_ids')
    def _compute_th_product_category(self):
        for record in self:
            vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
            if vstep_origin:
                domain = [('th_origin_ids', 'in', [vstep_origin.id])]
                record.th_vstep_product_category_domain = json.dumps(domain)

    # domain sản phẩm có dòng sản phẩm Vstep
    @api.depends('th_product_ids')
    def _compute_th_product_vstep_domain(self):
        for record in self:
            vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
            if vstep_origin:
                domain = [('categ_id.th_origin_ids', 'in', [vstep_origin.id])]
                record.th_product_vstep_domain = json.dumps(domain)

    # domain chiến dịch có dòng sản phẩm Vstep
    @api.depends('th_campaign_id')
    def _compute_th_campaign_vstep_ids(self):
        for record in self:
            vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
            record.th_campaign_vstep_ids = self.env['th.apm.campaign'].search(
                [('th_origin_id', '=', vstep_origin.id),('state','=','approve')]).ids

    def write(self, values):
        res = super(ThApmVstep, self).write(values)
        if 'th_institution' in values:
            for record in self:
                if record.th_partner_id:
                    record.th_partner_id.th_institution = record.th_institution
        return res