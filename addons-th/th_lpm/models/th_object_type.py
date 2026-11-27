from odoo import models, fields,api


class ThObjectType(models.Model):
    _name = "th.object.type"
    _description = "Phân loại môn"

    name = fields.Char(string="Tên phân loại")
    th_code = fields.Char(string="Mã")
