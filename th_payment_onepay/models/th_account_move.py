from odoo import models, _
import logging

from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    def unlink(self):
        """Ghi đè phương thức xóa để tự động hủy mã QR trên cổng thanh toán nếu có."""

        for rec in self:
            if rec.th_user_reference and rec.th_journal_id and rec.th_journal_id.th_payment_gateway_id:
                gateway = rec.th_journal_id.th_payment_gateway_id
                try:
                    gateway.cancel_qrcode(
                        user_reference=rec.th_user_reference,
                        journal_id=rec.th_journal_id.id,
                    )
                except NotImplementedError:
                    _logger.warning(
                        "Cổng thanh toán %s không hỗ trợ hủy mã QR cho hoá đơn %s.",
                        gateway.name,
                        rec.name,
                    )
                except Exception:
                    _logger.exception(
                        "Lỗi khi hủy QR code từ gateway %s cho hoá đơn %s",
                        gateway.name,
                        rec.name,
                    )
        return super().unlink()
