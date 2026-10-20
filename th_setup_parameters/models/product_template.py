import json
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from uuid import uuid4


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    th_partner_id = fields.Many2one('res.partner', string="Giảng viên/ Nhà cung cấp")
    th_product_category_domain_1 = fields.Char(compute='_compute_product_categ')
    th_origin_id = fields.Many2one(comodel_name="th.origin",
                                   string="Xuất xứ")
    th_marketing_display_name = fields.Char(string="Tên hiển thị Marketing")
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        return super().create(vals_list)

    @api.depends('categ_id')
    def _compute_product_categ(self):
        domain = []
        if self.categ_id and self._context.get('view_product_crm', False):
            module_ids = self.env.ref('th_setup_parameters.th_crm_module').ids
            categ_id = self.env['product.category'].search([('th_module_ids', '=', module_ids)])
            domain.append(('id', 'in', categ_id.ids))
        if self.categ_id and self._context.get('view_product_apm', False):
            module_ids = self.env.ref('th_setup_parameters.th_apm_module').ids
            categ_id = self.env['product.category'].search([('th_module_ids', '=', module_ids)])
            domain.append(('id', 'in', categ_id.ids))
        self.th_product_category_domain_1 = json.dumps(domain)
