from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

from ..utils.va_number import VCB_REFERENCE_PATTERN, VCB_REFERENCE_SIZE


VCB_REFERENCE_SEQUENCE_CODE = "th_payment_vietcombank.reference"


class AccountMove(models.Model):
    _inherit = "account.move"

    th_vcb_reference = fields.Char(
        string="Mã tham chiếu VCB",
        size=VCB_REFERENCE_SIZE,
        copy=False,
        readonly=True,
        index=True,
        help="Mã tham chiếu riêng cho Vietcombank, cấu trúc I + năm + 7 số tuần tự.",
    )

    _sql_constraints = [
        (
            "th_vcb_reference_unique",
            "unique(th_vcb_reference)",
            "Mã tham chiếu Vietcombank đã tồn tại.",
        ),
    ]

    @api.constrains("th_vcb_reference")
    def _check_th_vcb_reference(self):
        for invoice in self.filtered("th_vcb_reference"):
            if not VCB_REFERENCE_PATTERN.fullmatch(invoice.th_vcb_reference):
                raise ValidationError(
                    _("Mã tham chiếu Vietcombank phải có cấu trúc I + năm (4 số) + 7 số tuần tự.")
                )

    def _ensure_vcb_reference(self):
        """Gán mã tham chiếu riêng của VCB một lần và giữ nguyên sau đó."""
        sequence = self.env["ir.sequence"].sudo()
        for invoice in self:
            if invoice.th_vcb_reference:
                continue

            sequence_date = fields.Date.context_today(invoice)
            reference = sequence.next_by_code(
                VCB_REFERENCE_SEQUENCE_CODE,
                sequence_date=sequence_date,
            )
            if not reference or not VCB_REFERENCE_PATTERN.fullmatch(reference):
                raise ValidationError(
                    _("Không thể sinh mã tham chiếu Vietcombank hợp lệ. Vui lòng kiểm tra cấu hình sequence.")
                )
            invoice.write({"th_vcb_reference": reference})
        return self.mapped("th_vcb_reference")

    def action_post(self):
        result = super().action_post()
        vcb_invoices = self.filtered(
            lambda invoice: invoice.move_type == "out_invoice"
            and invoice.th_journal_id
            and invoice.th_journal_id.th_payment_gateway_id.th_payment_gateway == "vcb"
        )
        vcb_invoices._ensure_vcb_reference()
        return result
