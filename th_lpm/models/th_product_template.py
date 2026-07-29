import json
from odoo import models, fields, api, _

class ProductTemplate(models.Model):
    _inherit = 'product.template'
    _rec_name = 'default_code'

