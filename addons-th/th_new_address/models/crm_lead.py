from odoo import models, fields, api

class CrmLead(models.Model):
    _inherit = 'crm.lead'

    th_new_label_street = fields.Char(string='Địa chỉ sau sáp nhập', tracking=True, readonly=True)
    partner_id = fields.Many2one()
    th_new_ward_id = fields.Many2one('th.new.wardname', string="Phường/Xã (Mới)", related="partner_id.th_new_wardname_id")
    th_new_state_id = fields.Many2one('res.country.state', string='Tỉnh/TP (Mới)', related="partner_id.th_new_province_id")

    th_permanent_new_label_street = fields.Char(string='Hộ khẩu thường trú sau sáp nhập', tracking=True, readonly=True)
    th_permanent_new_ward_id = fields.Many2one('th.new.wardname', string="Phường/Xã (Mới)",
                                     related="partner_id.th_permanent_new_wardname_id")
    th_permanent_new_state_id = fields.Many2one('res.country.state', string='Tỉnh/TP (Mới)',
                                      related="partner_id.th_permanent_new_province_id")
