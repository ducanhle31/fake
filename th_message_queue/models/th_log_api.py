from odoo import models, fields, api, _
from odoo.exceptions import UserError
from ..dependencies import send_to_rabbitmq
import json

class ThLogAPI(models.Model):
    _inherit = 'th.log.api'
    _description = "Log API của odoo"

    th_message = fields.Text('message lấy từ Queue lỗi', tracking=True)
    is_log_message_queue = fields.Boolean("Là Log của Message queue")

    def action_send_to_queue(self):
        for rec in self:
            try:
                msg = json.loads(rec.th_message) if rec.th_message else {}
            except Exception:
                raise UserError(_("Nội dung th_message không phải JSON hợp lệ."))

            headers = msg.get('headers') or {}
            body = msg.get('body') or {}

            if not headers or not body:
                raise UserError(_("Thiếu headers hoặc body trong th_message."))

            send_to_rabbitmq(
                payload=body,
                queue="queue.data_sync",
                th_type_queue="e2",
                headers=headers,
            )
            rec.message_post(
                body=_("Đã gửi lại payload tới RabbitMQ."),
                message_type="comment",
                subtype_xmlid="mail.mt_note",
            )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Gửi RabbitMQ"),
                "message": _("Đã gửi payload thành công."),
                "type": "success",
            },
        }
