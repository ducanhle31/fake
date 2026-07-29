from odoo import fields, models, api
from dateutil.relativedelta import relativedelta

class ThLoyaltyCardOrderPoint(models.Model):
    _name = "th.loyalty.card.order.point"
    _description = "Lịch sử cộng trừ điểm của khách hàng theo chương trình tích điểm thưởng"
    _order = "id desc"

    th_card_id = fields.Many2one(string="Thẻ", comodel_name="loyalty.card", ondelete="cascade")
    th_order_id = fields.Many2one(string="Đơn hàng", comodel_name="sale.order", ondelete="cascade")

    th_partner_id = fields.Many2one(related="th_card_id.partner_id", store=True)
    th_program_id = fields.Many2one(related="th_card_id.program_id", store=True)
    # th_company_id = fields.Many2one(related="card_id.company_id", store=True, index=True)
    th_points_earned = fields.Float(string="Điểm cộng", default=0.0)
    th_points_spent = fields.Float(string="Điểm trừ", default=0.0)
    th_points_net = fields.Float(string="Điểm thay đổi", compute="_compute_points_net", store=True)
    th_balance_after = fields.Float(string="Điểm còn lại", default=0.0)

    state = fields.Selection(
        [("confirmed", "Đã xác nhận"), ("canceled", "Đã hủy"), ("expired", "Đã hết hạn"), ("expired_deducted", "Trừ điểm hết hạn")],
        default="confirmed", required=True)
    th_date_confirm = fields.Date(string="Ngày xác nhận")
    th_date_expire = fields.Date(string="Ngày hết hạn")
    th_note = fields.Char(string="Ghi chú")
    
    _sql_constraints = [
        ("uniq_card_order", "unique(th_card_id, th_order_id)", "This order already exists in card history."),
    ]

    # Hàm tính điểm cộng trừ
    @api.depends("th_points_earned", "th_points_spent")
    def _compute_points_net(self):
        for r in self:
            r.th_points_net = (r.th_points_earned or 0.0) - (r.th_points_spent or 0.0)

