from odoo import models, api, fields, _


class ThReCheckReason(models.Model):
    _name = "th.recheck.reason"
    _description = "Lý do xét lại"
    _sql_constraints = [
        ('unique_name', 'UNIQUE(name)', 'Lý do xét lại không được trùng'),
    ]

    name = fields.Char(string="Lý do xét lại", required=True)