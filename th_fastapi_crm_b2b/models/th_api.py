from odoo import models, fields


class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('bcm', 'BCM B2B')],
        tracking=True,
        required=True,
        ondelete={'bcm': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )