from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)

class ThPaymentGateway(models.Model):
    _name = "th.payment.gateway"
    _description = "Payment Gateway"
    _rec_name = "name"

    name = fields.Char(string="Tên cổng thanh toán", required=True)
    th_secret_id = fields.Char(string="Secret ID", required=True)
    th_secret_key = fields.Char(string="Secret Key", required=True, groups="base.group_system")
    th_payment_gateway = fields.Selection(
        [
            ("onepay", "OnePay"),
            ("vcb", "Vietcombank"),
        ],
        string="Cổng thanh toán",
        required=True,
        help="Chọn cổng thanh toán, ví dụ: OnePay, Vietcombank...",
    )
    th_payment_gateway_url = fields.Char(string='URL Cổng thanh toán', required=True)
    th_payment_gateway_region = fields.Char(string='Region')
    th_payment_gateway_service = fields.Char(string='Service')
    th_payment_gateway_timeout = fields.Integer(string='Timeout (seconds)', default=30)
    th_payment_gateway_expires_time = fields.Char(string='Expires Time (seconds)', default='3600')
    th_payment_gateway_sign_url = fields.Char(string='URL ký IPN OnePay')
    th_payment_gateway_verify_account = fields.Many2one('res.users', string="Tài khoản xác thực Onepay")
    th_payment_gateway_verify_password = fields.Char(string="Mật khẩu xác thực Onepay", groups="base.group_system")
    active = fields.Boolean(default=True)

    def create_qr_code_request(self, journal_id):
        """Abstract method to be overridden by each gateway module"""
        raise NotImplementedError(_("Chưa được triển khai."))

    def cancel_qrcode(self, user_reference, invoice_name, journal_id):
        """Abstract method to cancel QR code, to be overridden by each gateway module if supported."""
        raise NotImplementedError(_("Gateway này chưa được triển khai hủy QR code."))
