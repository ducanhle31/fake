
from odoo import models, fields, api, exceptions, _
from odoo.exceptions import ValidationError


class ThNewWardname(models.Model):
    _name = 'th.new.wardname'
    _description = 'Xã/Phường mới'

    name = fields.Char("Tên")
    th_code = fields.Char("Mã phường/xã mới")
    th_new_province_id = fields.Many2one('res.country.state', "Tỉnh")

    @api.constrains("th_code")
    def check_duplicate_th_code(self):
        for rec in self:
            if self.env["th.new.wardname"].search(
                [("th_code", "=", rec.th_code), ("id", "!=", rec.id)]
            ):
                raise ValidationError(f"Mã phường/xã mới{rec.th_code} đã tồn tại")
