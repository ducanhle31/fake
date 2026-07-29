from odoo import models, fields, api

class PrmLead(models.Model):
    _inherit = 'prm.lead'

    th_new_street = fields.Char('Địa chỉ sau sáp nhập', tracking=True)
    th_new_state_id = fields.Many2one('res.country.state', string='Tỉnh/TP (Mới)')
    th_new_ward_id = fields.Many2one('th.new.wardname', string='Phường/Xã (Mới)',
                                     domain="[('th_new_province_id', '=', th_new_state_id)]")
