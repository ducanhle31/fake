from odoo import api, fields, models

class ThOwnershipUnit(models.Model):
    _inherit = "th.ownership.unit"

    is_cskh = fields.Boolean(string="Đơn vị CSKH", default=False)