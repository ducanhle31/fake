from odoo import api, fields, models, tools, _
from collections import defaultdict


class ContractHistory(models.Model):
    _inherit = 'hr.contract.history'

    contract_count = fields.Integer(string="Number of Contracts")