from odoo import models, fields


class HrWorkLocation(models.Model):
    _inherit = 'hr.work.location'

    address_id = fields.Many2one(required=0)
    th_address = fields.Char(string="Địa chỉ làm việc")
