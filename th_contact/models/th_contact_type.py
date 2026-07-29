from odoo import api, fields, models, _

class APMContactType(models.Model):
    _name = "th.contact.type"
    _description = "Loại liên hệ"

    name = fields.Char(string="Tên")