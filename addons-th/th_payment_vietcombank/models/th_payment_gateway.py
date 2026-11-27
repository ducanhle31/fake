from odoo import models, fields, api, _
import logging
from ..services.th_vcb_client import ThVietcombankAPIClient
from ..services.signature import generate_rsa_keypair

_logger = logging.getLogger(__name__)

class ThPaymentGateway(models.Model):
    _inherit = "th.payment.gateway"

    th_access_token = fields.Char(string="Access Token")
    th_token_type = fields.Char(string="Token Type", default="Bearer")
    th_grant_type = fields.Char(string="Grant Type", default="client_credentials")
    th_expires_in = fields.Integer(string="Expires in(s)", default=3600)
    th_expires_at = fields.Datetime('Expires at')
    th_public_key_vcb = fields.Text(string="Public Key")
    th_app_id = fields.Char(string="App id", size=15)
    th_service_code = fields.Char(string="Mã dịch vụ", size=20)
    th_master_code = fields.Char(string="Mã doanh nghiệp", default="970436", size=100)

    th_public_key = fields.Text(string="Public key")
    th_private_key = fields.Text(string="Private key")
    th_provider_id = fields.Char(string="Mã nhà cung cấp", size=35)
    th_service_id = fields.Char(string="Mã dịch vụ", default="QR", size=35)
    th_secret_key_vcb = fields.Char(string="Secret Key Signature", size=255)


    # OVERRIDE: Tạo QR Code cho hóa đơn
    def create_qr_code_request(self, invoice):
        self.ensure_one()
        
        if self.th_payment_gateway != "vcb":
            return super().create_qr_code_request(invoice)
        # Gọi dịch vụ tạo QR Code
        return ThVietcombankAPIClient(self.env)._request_get_vcb_qrcode(invoice)

    def action_generate_rsa_keypair(self):
        self.ensure_one()
        private_pem, public_pem = generate_rsa_keypair()
        self.write({
            'th_private_key': private_pem,
            'th_public_key': public_pem,
        })
