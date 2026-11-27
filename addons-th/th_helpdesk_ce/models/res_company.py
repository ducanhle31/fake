from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    th_company_code = fields.Char(string="Mã trường")
