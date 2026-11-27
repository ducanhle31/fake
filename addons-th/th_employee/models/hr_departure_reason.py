from odoo import fields, models


class HrDepartureReason(models.Model):
    _inherit = "hr.departure.reason"

    name = fields.Char(string="Reason Name", required=True, translate=True)