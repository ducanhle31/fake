from odoo import models, fields

class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('zns_template', 'ZNS Template'), ('zns_campaign', 'ZNS Campaign')],
        tracking=True,
        required=True,
        ondelete={'zns_template': 'cascade', 'zns_campaign': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )