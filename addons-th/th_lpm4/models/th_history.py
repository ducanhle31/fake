# -*- coding: utf-8 -*-
from odoo import models, fields, api

class ThLpm4LevelHistory(models.Model):
    _name = 'th.lpm4.level.history'
    _description = 'Lịch sử chuyển Level LPM4'
    _order = 'th_date desc, id desc'

    th_contract_id = fields.Many2one('th.lpm4.contract', string='Hợp đồng', ondelete='cascade', index=True)
    th_payment_id = fields.Many2one('th.lpm4.payment', string='Phiếu thanh toán', ondelete='cascade', index=True)
    th_user_id = fields.Many2one('res.users', string='Người thực hiện', default=lambda self: self.env.user, readonly=True)
    th_date = fields.Datetime(string='Thời gian', default=fields.Datetime.now, readonly=True)
    th_old_level = fields.Char(string='Level cũ', readonly=True)
    th_new_level = fields.Char(string='Level mới', readonly=True)
    th_old_state = fields.Char(string='Trạng thái cũ', readonly=True)
    th_new_state = fields.Char(string='Trạng thái mới', readonly=True)
    th_note = fields.Text(string='Ghi chú', readonly=True)
