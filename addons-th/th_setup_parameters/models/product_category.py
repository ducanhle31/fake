import json
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from uuid import uuid4


class ProductCategory(models.Model):
    _inherit = 'product.category'

    th_module_ids = fields.Many2many(comodel_name="therp.module", string="Module",)
    th_origin_ids = fields.Many2many(comodel_name="th.origin", string="Xuất xứ", domain="[('th_module_ids', '=?', th_module_ids)]")
    th_domain_origin = fields.Char("domain xuất xứ theo module")
    th_product_cate_b2b_id = fields.Integer("Id Nhóm sản phẩm B2B", copy=False)
    categ_type = fields.Selection(selection=
                                  [('vmc', 'VMC'), ('vstep', 'Vstep'), ('eielts', 'Ielts'), ('hsk', 'eHSK'), ('ejlpt', 'eJLPT')],
                                  string='Loại sản phẩm')
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)
    th_image = fields.Binary(string='Ảnh')

    @api.onchange('parent_id')
    def onchange_parent_id(self):
        if self.parent_id:
            self.th_module_ids = [(6, 0, self.parent_id.th_module_ids.ids)]
            self.th_origin_ids = [(6, 0, self.parent_id.th_origin_ids.ids)]

    @api.onchange('th_module_ids')
    def _onchange_th_module_ids(self):
        for rec in self:
            if rec.th_module_ids:
                domain_origin = []
                for res in rec.th_module_ids.ids:
                    th_origin_ids = self.env['th.origin'].search([('th_module_ids', '=', res)]).ids
                    domain_origin += th_origin_ids
                for i in rec.th_origin_ids.ids:
                    if i in domain_origin:
                        continue
                    else:
                        rec.th_origin_ids = [(3, i)]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        return super().create(vals_list)

    def write(self, values):
        module_old_ids = False
        origin_old_ids = False
        for rec in self:
            module_old_ids = rec.th_module_ids.ids
            origin_old_ids = rec.th_origin_ids.ids
        res = super(ProductCategory, self).write(values)
        if values.get('th_module_ids') or values.get('th_origin_ids'):
            for rec in self:
                for child in rec.child_id:
                    if values.get('th_module_ids'):
                        if len(module_old_ids) > len(rec.th_module_ids.ids) and rec.child_id:
                            for module in list(set(module_old_ids) - set(rec.th_module_ids.ids)) + list(set(rec.th_module_ids.ids) - set(module_old_ids)):
                                child.th_module_ids = [(3, module)]
                        if len(module_old_ids) < len(rec.th_module_ids.ids):
                            child.th_module_ids = [(4, module_id) for module_id in
                                list(set(child.th_module_ids.ids) - set(rec.th_module_ids.ids)) + list(set(rec.th_module_ids.ids) - set(child.th_module_ids.ids))]
                    if values.get('th_origin_ids'):
                        if len(origin_old_ids) > len(rec.th_origin_ids.ids) and rec.child_id:
                            for origin in list(set(origin_old_ids) - set(rec.th_origin_ids.ids)) + list(set(rec.th_origin_ids.ids) - set(origin_old_ids)):
                                child.th_origin_ids = [(3, origin)]
                        if len(origin_old_ids) < len(rec.th_origin_ids.ids):
                            child.th_origin_ids = [(4, origin_id) for origin_id in
                                list(set(child.th_origin_ids.ids) - set(rec.th_origin_ids.ids)) + list(set(rec.th_origin_ids.ids) - set(child.th_origin_ids.ids))]
        return res
