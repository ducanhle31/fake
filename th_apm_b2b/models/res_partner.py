from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class ResPartner(models.Model):
    _inherit = "res.partner"





    def action_create_onepay_user(self):
      pass