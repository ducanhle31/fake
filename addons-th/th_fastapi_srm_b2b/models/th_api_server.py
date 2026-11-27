from odoo import fields, models, api


class ModelName(models.Model):
    _inherit = "th.api.server"

    th_type = fields.Selection(selection_add=[('bsm', 'BSM')], ondelete={'bsm': 'cascade'})
