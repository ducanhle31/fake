from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)

class ThPaymentLog(models.Model):
    _name = "th.payment.log"
    _description = "Payment Log"
    _order = "create_date desc"

    th_payment_gateway = fields.Char(string="Cổng thanh toán")
    th_request_data = fields.Text(string="Dữ liệu yêu cầu", help="Dữ liệu gửi đến cổng thanh toán.")
    th_response_data = fields.Text(string="Dữ liệu phản hồi", help="Dữ liệu nhận từ cổng thanh toán.")
    th_status = fields.Selection(
        [("success", "Thành công"), ("failure", "Thất bại"), ("pending", "Đang chờ")],
        string="Trạng thái",
        default="pending",
        help="Trạng thái của giao dịch thanh toán.",
    )
    th_reference_id = fields.Char(string="Mã tham chiếu")
