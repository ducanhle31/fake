from odoo import fields, models, api
from dateutil.relativedelta import relativedelta

from odoo.exceptions import ValidationError

class LoyaltyCard(models.Model):
    _inherit = "loyalty.card"

    th_order_point_ids = fields.One2many(
        "th.loyalty.card.order.point",
        "th_card_id",
        string="Lịch sử điểm theo đơn hàng",
        readonly=True,
    )
    state = fields.Selection([
        ('new', 'Mới'),
        ('used', 'Đã sử dụng'),
        ('cancelled', 'Đã hủy'),
        ('expired', 'Đã hết hạn')
    ], default='new', tracking=True)

    @api.constrains('partner_id', 'program_id', 'state')
    def _check_unique_coupon(self):
        for rec in self:
            if rec.state != 'new' or not rec.partner_id:
                continue

            existing = self.search([
                ('id', '!=', rec.id),
                ('partner_id', '=', rec.partner_id.id),
                ('program_id', '=', rec.program_id.id),
                ('state', '=', 'new')
            ], limit=1)

            if existing:
                raise ValidationError(
                    "Khách hàng đã có coupon chưa sử dụng cho chương trình này."
                )

    # Hàm cron tự động trừ điểm hết hạn tháng trước vào cuối tháng sau
    def cron_compute_last_month_points(self):

        today = fields.Date.today()
        # Chỉ chạy ngày cuối tháng
        last_day = (today.replace(day=1) + relativedelta(months=1, days=-1))
        if today != last_day:
            return

        # ngày 1 tháng trước
        start_prev = (today.replace(day=1) - relativedelta(months=1))
        # ngày cuối tháng trước      
        end_prev = (today.replace(day=1) - relativedelta(days=1))

        # Lấy lịch sử tích điểm
        hist = self.env["th.loyalty.card.order.point"].sudo()

        # Lấy thẻ tích điểm
        cards = self.search([
            ("program_id.program_type", "=", "loyalty")
        ])

        for card in cards:
            # Lấy danh sách bản ghi đơn hàng đã xác nhận ở tháng trước
            records = hist.search([
                ("th_card_id", "=", card.id),
                ("state", "=", "confirmed"),
                ("th_date_confirm", ">=", start_prev),
                ("th_date_confirm", "<=", end_prev),
            ], order="id desc")
            if not records:
                continue
            # Lấy số điểm dư tháng trước
            balance_last_month = records[0].th_balance_after or 0
            # Lấy số điểm hiện tại
            points = card.points

            # Logic tính lại điểm theo điểm hết hạn
            new_blance = max(points - balance_last_month, 0)

            # Cập nhật lại trạng thái các bản ghi tháng trước thành Đã hết hạn
            records.write({"state": "expired"})

            # Update lại số điểm và ghi log
            card.write({"points": new_blance})
            card.message_post(
                body=f"Đã xóa {balance_last_month} điểm của tháng {end_prev.strftime('%m/%Y')}, còn lại {new_blance} điểm",
                message_type="comment",
                subtype_xmlid="mail.mt_note",
            )

            # Thêm lịch sử trừ điểm hết hạn tháng trước
            self.env["th.loyalty.card.order.point"].create(
                {
                    "th_card_id": card.id,
                    "th_points_spent": balance_last_month,
                    "th_balance_after": new_blance,
                    "state": "expired_deducted",
                    "th_date_confirm": fields.Date.today(),
                    "th_note": f"Hệ thống đã tự động trừ điểm hết hạn tháng {end_prev.strftime('%m/%Y')}"
                }
            )
            