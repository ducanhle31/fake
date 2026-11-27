import traceback
import re
import json
import logging
from unidecode import unidecode

from odoo import models, _
from ..services.th_onepay_client import ThOnePayAPIClient

_logger = logging.getLogger(__name__)


class ThPaymentGatewayOnepay(models.Model):
    _inherit = "th.payment.gateway"

    @staticmethod
    def sanitize_name(name):
        return re.sub(r'[^A-Za-z0-9 ]+', '', unidecode(name or '')).strip() or "Unknown"

    @staticmethod
    def _safe_dump(obj):
        try:
            return json.dumps(obj, ensure_ascii=False, default=str)
        except Exception:
            return str(obj)

    def _notify(self, msg, title="OnePay", warning=True, sticky=True, partner=None):
        partner = partner or self.env.user.partner_id
        self.env["bus.bus"].sudo()._sendone(
            partner,
            "simple_notification",
            {
                "title": title,
                "message": msg,
                "sticky": sticky,
                "warning": warning,
            },
        )

    # OVERRIDE: Tạo QR Code cho hóa đơn
    def create_qr_code_request(self, invoice):
        """Tạo QR code cho hóa đơn qua OnePay, gọi lại hàm create_user_and_invoice()."""
        self.ensure_one()
        invoice.ensure_one()

        if self.th_payment_gateway != "onepay":
            return super().create_qr_code_request(invoice)

        user_reference = invoice.th_reference_invoice
        partner = invoice.partner_id

        partner_name = self.sanitize_name(partner.name or "")
        user_name = f"AUM {partner_name} {user_reference}".strip() or "Unknown"
        status = "failure"

        request_data = {
            "user_reference": user_reference,
            "user_data": {
                "name": user_name,
                "gender": getattr(partner, "gender", None),
                "address": partner.contact_address or partner.street or "",
            },
            "invoice_reference": user_reference,
            "amount": float(invoice.amount_residual),
            "description": f"{user_reference} {partner_name} {partner.th_birthday and partner.th_birthday.strftime('%d%m%Y') or ''}".strip(),
            "journal_id": invoice.th_journal_id.id,
        }
        log_vals = {
            'th_payment_gateway': self.name,
            'th_request_data': self._safe_dump(request_data),
            'th_reference_id': invoice.th_reference_invoice,
            "th_status": status,
        }
        response = None
        invoice_body = {}
        qr_img_b64 = ""
        err_msg = ""

        try:
            # Chuẩn bị thông tin gửi tới OnePay
            _logger.info("[OnePay] → Tạo QR cho hóa đơn %s", invoice.name)

            client = ThOnePayAPIClient(self.env)
            response = client.create_user_and_invoice(
                user_reference=request_data["user_reference"],
                user_data=request_data["user_data"],
                invoice_reference=request_data["invoice_reference"],
                amount=request_data["amount"],
                description=request_data["description"],
                journal_id=request_data["journal_id"],
            )

            # Kiểm tra phản hồi
            if isinstance(response, dict) and response.get("error"):
                err_msg = response.get("message") or str(response.get("error"))
            elif isinstance(response, list) and response:
                inv_resp = response[1] if len(response) > 1 else response[0]
                inv_status = int((inv_resp or {}).get("status") or 0)
                invoice_body = (inv_resp or {}).get("body") or {}

                if inv_status in (200, 201):
                    status = "success"
                    log_vals["th_status"] = "success"
                    qr_img_b64 = ((invoice_body.get("qr") or {}).get("image") or "")
                else:
                    status = "failure"
                    err_msg = (
                            (invoice_body.get("message") if isinstance(invoice_body, dict) else None)
                            or (inv_resp or {}).get("message")
                            or _("OnePay trả về HTTP %s") % inv_status
                    )
            else:
                err_msg = _("Kiểu phản hồi không hợp lệ: %s") % type(response)

            # Update invoice
            update_vals = {
                "th_payment_gateway_response": self._safe_dump(response),
            }
            if invoice_body.get("reference"):
                update_vals["th_user_reference"] = invoice_body.get("reference")
            if qr_img_b64:
                update_vals["th_qr_code_invoice"] = qr_img_b64
            # sudo(): hóa đơn đã posted, user thường không có ACL write; ghi ảnh QR và mã tham chiếu.
            invoice.sudo().write(update_vals)

            # Thông báo kết quả
            if status == "success":
                self._notify(
                    msg=_("✅ OnePay: Tạo QR thành công cho hóa đơn %s.") % invoice.name,
                    title="Success",
                    warning=False,
                    sticky=False,
                )
            else:
                self._notify(
                    msg=_("❌ OnePay: Tạo QR thất bại cho hóa đơn %s.") % invoice.name,
                    title="Warning",
                    warning=True,
                    sticky=True,
                )
        except Exception as e:
            status = "failure"
            err_msg = str(e)
            self._notify(
                msg=_("❌ OnePay: Exception khi tạo QR cho %s.\nLý do: %s") % (invoice.name, err_msg),
                title="Error",
                warning=True,
                sticky=True,
            )
            log_vals["th_response_data"] = self._safe_dump({
                "error": err_msg,
                "traceback": traceback.format_exc(),
            })
        else:
            log_vals["th_response_data"] = self._safe_dump(response if response is not None else {"error": err_msg})
        finally:
            # Luôn ghi log
            if "th_response_data" not in log_vals:
                log_vals["th_response_data"] = self._safe_dump(response if response is not None else {"error": err_msg})
                log_vals["th_status"] = status
            self.env["th.payment.log"].sudo().create(log_vals)

        return status == "success"

    def cancel_qrcode(self, user_reference, journal_id):
        self.ensure_one()

        client = ThOnePayAPIClient(self.env)
        return client.update_user_state(
            user_reference=user_reference,
            state='INACTIVE',
            journal_id=journal_id,
        )
