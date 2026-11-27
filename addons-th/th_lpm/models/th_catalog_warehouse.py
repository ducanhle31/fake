from odoo import models, fields


class ThCatalogWarehouse(models.Model):
    _name = 'th.catalog.warehouse'
    _description = "Danh mục sản xuất"

    name = fields.Text(string="Tên", required=True)
    th_description = fields.Text(string="Mô tả")



