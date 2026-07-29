from odoo import api, fields, models


class Ownership(models.Model):
    _inherit = "th.ownership.unit"

    th_user_partner_srm_b2b_ids = fields.Many2many(comodel_name='res.users', relation="srm_partner_th_ownership_unit_rel",string="Đối tác SRM")