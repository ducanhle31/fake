from odoo import models, fields






class ThApiServerInherit(models.Model):
    _inherit = 'th.api.server'

    th_type = fields.Selection(
        selection_add=[('ecm', 'E-commerce')],
        tracking=True,
        required=True,
        ondelete={'ecm': 'cascade'},
        string='Loại',
        states={
            'deploy': [('readonly', True)],
            'close': [('readonly', True)],
        }
    )
    th_ome_url_api = fields.Char('URL OME server')
    th_vstep_url_api = fields.Char('URL VSTEP server')
