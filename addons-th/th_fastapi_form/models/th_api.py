from odoo import models, fields






class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('form', 'Form')],
        tracking=True,
        required=True,
        ondelete={'form': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )