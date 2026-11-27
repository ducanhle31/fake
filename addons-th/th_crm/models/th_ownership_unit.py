import json
from odoo import models, fields, api, _


class ThOwnershipUnit(models.Model):
    _inherit = 'th.ownership.unit'
    _description = "Đơn vị sở hữu"

    th_active_team = fields.Many2one("crm.team", string="Đội giám sát")
    th_customer_care_team = fields.Many2one("crm.team", string="Đội chăm sóc khách hàng")
