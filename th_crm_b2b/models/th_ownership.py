from odoo import api, fields, models


class Ownership(models.Model):
    _inherit = "th.ownership.unit"


    th_user_partner_b2b_ids = fields.Many2many(comodel_name='res.users', string="Đối tác CRM")