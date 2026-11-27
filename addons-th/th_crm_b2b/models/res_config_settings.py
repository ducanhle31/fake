from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_readonly_lock_crm_b2b = fields.Boolean(
        string='Khóa chỉnh sửa CRM-B2B (chỉ xem)',
        config_parameter='th_readonly_lock_crm_b2b',
    )
