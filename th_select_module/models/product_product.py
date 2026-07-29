from odoo import models, fields

class ThTaxConfiguration(models.Model):
    _inherit = "product.product"

    th_product_symbol = fields.Char(string="Ký hiệu sản phẩm")
