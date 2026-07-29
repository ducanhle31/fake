from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _, exceptions
from odoo.exceptions import ValidationError
import xmlrpc.client
from odoo.exceptions import UserError
import json


class ProductPricelist(models.Model):
    _inherit = 'product.pricelist'

    th_e2_product_price_list_id = fields.Integer("ID bảng giá e2", copy=False)
    th_is_short_pricelist = fields.Boolean('Là bảng giá ngắn hạn', copy=False)
    th_is_affiliate = fields.Boolean('đồng bộ', copy=False)

    @api.constrains('th_is_short_pricelist')
    def constaint_check_th_is_short_pricelist(self):
        vstep_origin = self.env.ref('th_setup_parameters.th_origin_vstep')
        vmc_origin = self.env.ref('th_setup_parameters.th_origin_vmc')

        for rec in self:
            if rec.th_is_short_pricelist:
                # Check VSTEP
                if rec.th_origin_id.id == vstep_origin.id:
                    exists = self.search([
                        ('th_is_short_pricelist', '=', True),
                        ('th_origin_id', '=', vstep_origin.id),
                        ('id', '!=', rec.id),
                    ], limit=1)
                    if exists:
                        raise ValidationError(_('Đã tồn tại bảng giá VSTEP ngắn hạn. Không thể tạo thêm bảng giá.'))

                # Check VMC
                if rec.th_origin_id.id == vmc_origin.id:
                    exists = self.search([
                        ('th_is_short_pricelist', '=', True),
                        ('th_origin_id', '=', vmc_origin.id),
                        ('id', '!=', rec.id),
                    ], limit=1)
                    if exists:
                        raise ValidationError(_('Đã tồn tại bảng giá VMC ngắn hạn. Không thể tạo thêm bảng giá.'))



class ProductPricelistItem(models.Model):
    _inherit = 'product.pricelist.item'

    th_e2_product_pricelist_item_id = fields.Integer("ID quy tắc giá e2",copy=False)
    th_synchronized = fields.Boolean(string='Đã đồng bộ', copy=False, default=False)
    th_is_affiliate = fields.Boolean('đồng bộ',default=False, copy=False)



    @api.constrains('product_tmpl_id')
    def _check_product_tmpl_id(self):
        for rec in self:
            exist_product = self.env['product.pricelist.item'].search([('product_tmpl_id', '=', rec.product_tmpl_id.id), ('id', '!=', rec.id), ('pricelist_id', '=', rec.pricelist_id.id) ])
            if exist_product:
                raise ValidationError("Đã tồn tại sản phẩm này trong bảng giá!")

