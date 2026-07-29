from odoo import fields, models


class ProductPricelist(models.Model):
    _inherit = "product.pricelist"

    th_origin_id = fields.Many2one(comodel_name="th.origin",
                                   string="Xuất xứ")
    th_is_affiliate = fields.Boolean('Là bảng giá Affiliate', default=False)
