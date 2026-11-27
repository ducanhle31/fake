from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ZnsRecipient(models.Model):
    _name = "th.zns.recipient"
    _description = "ZNS Recipient"
    _rec_name = "th_customer_name"

    # Liên kết với campaign
    th_campaign_id = fields.Many2one(comodel_name="th.zns.campaign", string="Chiến dịch", required=True, ondelete="cascade", domain=[('state', '=', 'draft')])

    # Các trường thông tin người nhận
    th_customer_name = fields.Char(string="Tên khách hàng", size=30)
    th_phone_number = fields.Char(string="Số điện thoại", size=15)
    th_address = fields.Char(string="Địa chỉ", size=200)
    th_code = fields.Char(string="Mã số", size=30)
    th_custom_label = fields.Char(string="Nhãn tùy chỉnh", size=30)
    th_transaction_status = fields.Char(string="Trạng thái giao dịch", size=30)
    th_contact_info = fields.Char(string="Thông tin liên hệ", size=50)
    th_gender_title = fields.Char(string="Giới tính / Danh xưng", size=5)
    th_product_name = fields.Char(string="Tên sản phẩm / Thương hiệu", size=200)
    th_quantity_amount = fields.Char(string="Số lượng / Số tiền", size=20)
    th_time = fields.Char(string="Thời gian", size=20)
    th_otp = fields.Char(string="OTP", size=10)
    th_url = fields.Char(string="URL", size=200)
    th_currency = fields.Char(string="Tiền tệ (VND)", size=12)
    th_bank_transfer_note = fields.Char(string="Bank transfer note", size=90)

    # Trạng thái gửi tin
    th_state_message_zns = fields.Selection(
        selection=[
            ("-1", "Gửi lên server ZCA thất bại"),
            ("0", "Server ZCA đã tiếp nhận tin ZNS (chờ gửi đến user)"),
            ("1", "Gửi thành công tin ZNS đến người dùng"),
        ],
        string="Trạng thái gửi tin",
        store=True
    )
    th_sending_time = fields.Datetime(string="Thời gian gửi tin", store=True)
    th_receiving_time = fields.Datetime(string="Thời gian nhận tin", store=True)

    def action_remove_from_campaign(self):
        """Hàm gốc: chỉ xóa bản ghi người nhận"""
        for rec in self:
            rec.unlink()

    @api.constrains("th_campaign_id", "th_phone_number")
    def _check_duplicate_phone_in_campaign(self):
        for rec in self:
            if not rec.th_campaign_id or not rec.th_phone_number:
                continue

            # Tìm bản ghi khác cùng campaign + cùng phone
            dup = self.search([
                ("th_campaign_id", "=", rec.th_campaign_id.id),
                ("th_phone_number", "=", rec.th_phone_number),
                ("id", "!=", rec.id),
            ], limit=1)

            if dup:
                raise ValidationError("Trong chiến dịch %s đã tồn tại người nhận có số điện thoại này!" % rec.th_campaign_id.name)
