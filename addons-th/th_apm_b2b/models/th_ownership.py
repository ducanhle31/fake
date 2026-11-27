from odoo import api, fields, models


class Ownership(models.Model):
    _inherit = "th.ownership.unit"

    th_user_apm_b2b_ids = fields.Many2many(comodel_name='res.users',relation="th_user_apm_b2b_ids_users_apm_ref", string="Đối tác APM")

