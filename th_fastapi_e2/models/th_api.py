from odoo import models, fields






class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('e2', 'E2')],
        tracking=True,
        required=True,
        ondelete={'e2': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )