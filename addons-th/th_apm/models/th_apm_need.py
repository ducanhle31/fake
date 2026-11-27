from odoo import fields, models, api, exceptions

class APMNeed(models.Model):
    _name = "th.apm.need"
    _description = "Nhu cầu"
    _rec_name = "name"

    name = fields.Char(string="Tên", required=True)