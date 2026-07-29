from odoo import fields, models

class ZaloAccount(models.Model):
    _name = 'th.zalo.account'
    _description = "Zalo Account"

    # Tên OA
    name = fields.Char(string="Tên OA", required=True, store=True)
    # Zalo OA ID
    th_oa_zalo = fields.Char(string="Zalo OA ID", store=True)
    th_daily_message_limit = fields.Integer(string="Giới hạn tin nhắn được gửi trong ngày", store=True)
    th_tag = fields.Selection(
        selection=[
            ("1", "Giao dịch"),
            ("2", "Giao dịch, Chăm sóc khách hàng"),
            ("3", "Giao dịch, Chăm sóc khách hàng, Hậu mãi"),
        ],
        string="Thẻ mẫu",
        store=True
    )