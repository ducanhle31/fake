from odoo import api, fields, models

class AssetType(models.Model):
    _name = 'th.asset.type'
    _description = 'Asset Type'
    _rec_name = 'name'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên loại tài sản là duy nhất!')
    ]

    name = fields.Char(string="Loại tài sản", required=True)
