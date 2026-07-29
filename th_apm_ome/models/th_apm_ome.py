from odoo import api, fields, models, _
import json
class ThApmOme(models.Model):
    _inherit = 'th.apm'

    th_campaign_vmc_ids = fields.Many2many(comodel_name='th.apm.campaign',string='Domain VMC Campaigns',compute='_compute_th_campaign_vmc_ids')
    th_dividing_ring_domain_ome_ids = fields.Many2many(comodel_name='th.apm.dividing.ring',string='Domain Vòng chia',compute='_compute_th_dividing_ring_domain_ome_ids')
    th_product_category_domain_ome = fields.Char(compute='_compute_th_product_category_domain_ome')
    th_product_domain_ids = fields.Many2many(comodel_name='product.product',string='Domain Product Categories',compute='_compute_th_product_domain_ome')
    th_auto_update_products_ome = fields.Boolean(string="Tự động cập nhật sản phẩm", default=False, compute = '_compute_auto_update_products_ome')


    @api.depends('th_after_sales_care', 'th_order_history_ids')
    def _compute_auto_update_products_ome(self):
        """Compute field kích hoạt tự động cập nhật sản phẩm"""
        for rec in self:
            rec.th_auto_update_products_ome = rec.th_after_sales_care and bool(rec.th_order_history_ids)

            if rec.th_auto_update_products_ome:
                rec._update_products_from_history()
    # Add inside the APMLead class

    def _update_products_from_history(self):
        """Cập nhật sản phẩm và dòng sản phẩm từ lịch sử mua hàng"""
        self.ensure_one()
        
        vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
        if not vmc_origin:
            return

        th_order_history_ome_ids = self.th_order_history_ids.filtered(lambda oh: oh.th_origin_id and oh.th_origin_id.id == vmc_origin.id)
        if not self.th_after_sales_care or not th_order_history_ome_ids:
            return

        product_ids = set()
        origin_ids = set()

        # Lấy danh sách sản phẩm và dòng sản phẩm ome từ lịch sử mua hàng 
        for order_history in th_order_history_ome_ids:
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
    
    @api.depends('th_product_category_ids')
    def _compute_th_product_domain_ome(self):
        for rec in self:
            vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
            rec.th_product_domain_ids = self.env['product.product'].search([('categ_id.th_origin_ids', 'in', vmc_origin.id)]).ids

    @api.depends('th_product_category_ids')
    def _compute_th_product_category_domain_ome(self):
        for rec in self:
            vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
            domain = []
            category_ids = rec.env['product.category'].search([('th_module_ids', 'in', rec.env.ref('th_setup_parameters.th_apm_module').ids),
                                                               ('th_origin_ids', 'in', vmc_origin.id)]).ids
            domain.append(('id', 'in', category_ids))
            rec.th_product_category_domain_ome = json.dumps(domain)
            
    @api.depends('th_campaign_id')
    def _compute_th_dividing_ring_domain_ome_ids(self):
        vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
        if not vmc_origin:
            return
        
        for rec in self:
            if rec.th_campaign_id:
                # Lấy vòng chia theo chiến dịch
                rec.th_dividing_ring_domain_ome_ids = rec.th_campaign_id.th_apm_divide_ring_ids
            else:
                # Lấy vòng chia theo origin
                rec.th_dividing_ring_domain_ome_ids = self.env['th.apm.dividing.ring'].search([('th_origin_id', '=', vmc_origin.id), ('th_is_opportunity_dividing', '=', True)])


    @api.model_create_multi
    def create(self, vals_list):
        leads = super(ThApmOme, self).create(vals_list)
        for rec in leads:
            if rec.th_campaign_id.id == self.env.ref('th_apm.campaign_lead_auto').id or rec.th_campaign_id.id == self.env.ref('th_apm.campaign_lead_ome').id:
                rec.th_apm_dividing_ring_id = rec.th_dividing_ring_domain_ome_ids.id
                rec.th_user_id = rec.th_dividing_ring_domain_ome_ids.action_assign_leads_dividing_ring()
        return leads

    def get_parsed_domain(self):
        if self.th_product_category_domain_ome:
            try:
                return json.loads(self.th_product_category_domain_ome)
            except json.JSONDecodeError:
                return []
        return []
        
    @api.depends('th_campaign_id')
    def _compute_th_campaign_vmc_ids(self):
        for record in self:
            vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')
            record.th_campaign_vmc_ids = self.env['th.apm.campaign'].search([('th_origin_id', '=', vmc_origin.id), ('state', '=', 'approve')]).ids