from odoo import fields, models, api, exceptions
from random import randint

class PRMCollaborativeProducts(models.Model):
    _name = "prm.collaborative.products"
    _description = "Sản phẩm hợp tác"

    def _get_default_color(self):
        return randint(1, 11)

    name = fields.Char(string="Tên", required=True)
    th_description = fields.Char(string="Mô tả")
    th_color = fields.Integer(string="Color", default=_get_default_color)

    @api.constrains('name')
    def _check_name_uniq(self):
        for rec in self:
            if self.name and self.search([('name', '=', rec.name), ('id', '!=', rec.id)], ltmit=1):
                raise exceptions.ValidationError("Tên %s đã tồn tại." %rec.name)