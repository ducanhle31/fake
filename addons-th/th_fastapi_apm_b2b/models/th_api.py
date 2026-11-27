from odoo import models, fields


class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('bpm', 'BPM B2b')],
        tracking=True,
        required=True,
        ondelete={'bpm': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )