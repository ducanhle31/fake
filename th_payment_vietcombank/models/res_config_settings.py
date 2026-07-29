from odoo import fields, models

from ..utils.va_number import DEFAULT_VA_PREFIX


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_vcb_va_prefix = fields.Char(
        string='VCB VA prefix',
        config_parameter='th_payment_vietcombank.va_prefix',
        default=DEFAULT_VA_PREFIX,
        help='Tiền tố MID/VA number Vietcombank, mặc định IEDU.',
    )
