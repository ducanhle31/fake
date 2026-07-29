from odoo import fields, models

class ResUsers(models.Model):
    _inherit = "res.users"

    th_op_access_token = fields.Char(string="OpenProject Access Token")
