from odoo import api, fields, models

class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    th_lpm3_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Kho giảng viên')
