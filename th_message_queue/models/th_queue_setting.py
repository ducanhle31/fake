from odoo import models, fields, api
import pika,ssl
import threading
import logging
context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
import textwrap
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class THQueueSetting(models.Model):
    _name = "th.queue.setting"

    name = fields.Char("Name")
    th_username = fields.Char("Username", required=True)
    th_password = fields.Char("Password", required=True)
    th_host = fields.Char("Host", required=True)
    th_vhost = fields.Char("Vhost", required=True)
    th_user_access_id = fields.Many2one('res.users', required=True)
    th_status = fields.Selection([('draft', 'Draft'), ('connect', 'Connected'), ('cancel', 'Cancel')], "Status",
                                 default="draft")
    th_type_queue = fields.Selection([('form', 'Form'), ('e2', 'E2'), ('b2b', 'B2B'), ('b2c', 'B2C')], "Loại")
    th_port = fields.Integer("Port", required=True)
    th_ca_data = fields.Text("CA DATA")


    def test_connect_queue(self):
        try:
            config = self.env['th.queue.setting'].sudo().search([('id', '=', self.id)], limit=1)
            if not config:
                raise UserError("Chưa có cấu hình RabbitMQ")

            credentials = pika.PlainCredentials(config.th_username, config.th_password)
            if config.th_port == 5671:
                context = ssl.create_default_context()  # Cung cấp CA certificate nếu có
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                credentials = pika.PlainCredentials("admin", "admin")
                port = 5671

                if port == 5671:
                    params = pika.ConnectionParameters(
                        host=config.th_host,  # Sử dụng tên miền thay vì địa chỉ IP
                        port=config.th_port,
                        virtual_host=config.th_vhost,
                        credentials=credentials,
                        ssl_options=pika.SSLOptions(context, config.th_host),

                    )
            elif config.th_port == 5672:
                params = pika.ConnectionParameters(
                    host=config.th_host,
                    port=int(config.th_port),
                    virtual_host=config.th_vhost,
                    credentials=credentials,
                    heartbeat=30,
                )

            with pika.BlockingConnection(params) as conn:
                channel = conn.channel()

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': "✅ Kết nối thành công",
                    'type': 'success',
                    'sticky': False,
                    'next': {'type': 'ir.actions.act_window_close'},
                },
            }

        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': f"❌ Kết nối thất bại: {e}",
                    'type': 'danger',
                    'sticky': False,
                    'next': {'type': 'ir.actions.act_window_close'},
                },
            }

    def deploy_config_queue(self):
        for record in self:
            record.write({"th_status": "connect"})
        return



