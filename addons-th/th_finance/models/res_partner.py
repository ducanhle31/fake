from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError


class ResPartner(models.Model):
    _inherit = "res.partner"

    th_company = fields.Char("Công ty")
    th_address_company = fields.Char("Địa chỉ công ty")
