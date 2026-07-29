from odoo import fields, models, api
from random import randint

class ThLocation(models.Model):
    _name = "th.location.tag"
    _description = "Vị trí sử dụng"

    def _default_color(self):
        return randint(1, 11)

    name = fields.Char(string="Vị trí", required=True)
    color = fields.Integer(string='Color', default=lambda self: self._default_color(),)


class Unitused(models.Model):
    _name = "th.unit.used"
    _description = "Đơn vị sử dụng"

    def _default_color(self):
        return randint(1, 11)

    name = fields.Char(string="Đơn vị sự dụng")
    color = fields.Integer(string='Color', default=lambda self: self._default_color(),)