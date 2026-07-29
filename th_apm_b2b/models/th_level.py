from odoo import api, fields, models


class APMLevel(models.Model):
    _inherit = "th.apm.level"

    is_level_partner = fields.Boolean("Trạng thái đối tác")


