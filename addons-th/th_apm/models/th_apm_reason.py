from odoo import fields, models, api, exceptions

class APMReason(models.Model):
    _name = "th.apm.reason"
    _description = "lý do"
    _rec_name = "name"

    name = fields.Char(string="Tên", required=True)