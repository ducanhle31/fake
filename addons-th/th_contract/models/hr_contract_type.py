from odoo import fields, models

class HrContractType(models.Model):
    _inherit = "hr.contract.type"

    code = fields.Char(string="Code")
    name = fields.Char(translate=True)