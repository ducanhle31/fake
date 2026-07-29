import json
from odoo import models, fields, api, _
class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_product_finance = fields.Boolean(string="Sản phẩm của kế toán")