import json
import logging
import re
from unidecode import unidecode
from datetime import date, datetime

from odoo import http, fields
from odoo.http import request
_logger = logging.getLogger(__name__)

class ThTransactionProcessing(http.Controller):
    @staticmethod
    def _get_nested(data, *keys):
        current = data
        for key in keys:
            if not isinstance(current, dict):
                return None
            current = current.get(key)
        return current

    @staticmethod
    def _parse_gateway_payment_date(value):
        if not value:
            return False

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        raw = str(value).strip()
        if not raw:
            return False

        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%d-%m-%Y %H:%M:%S",
            "%Y-%m-%d",
            "%d-%m-%Y",
        ):
            try:
                return datetime.strptime(raw, fmt).date()
            except ValueError:
                continue

        _logger.warning("Cannot parse gateway payment date: %s", raw)
        return False

    def _get_gateway_payment_date(self, env, data_dict):
        raw_data = data_dict.get("raw_data") or {}
        candidates = [
            data_dict.get("payment_date"),
            self._get_nested(raw_data, "create_time"),
            self._get_nested(raw_data, "context", "requestDateTime"),
        ]

        for candidate in candidates:
            payment_date = self._parse_gateway_payment_date(candidate)
            if payment_date:
                return payment_date

        return fields.Date.context_today(env.user)

    @staticmethod
    def _sanitize_payment_partner_name(name):
        return re.sub(r'[^A-Za-z0-9 ]+', '', unidecode(name or '')).strip() or "Unknown"

    def _get_invoice_qr_payment_purpose(self, invoice):
        partner = invoice.partner_id
        partner_name = self._sanitize_payment_partner_name(partner.name or "")
        birthday = partner.th_birthday and partner.th_birthday.strftime('%d%m%Y') or ''

        return f"{invoice.th_reference_invoice} {partner_name} {birthday}".strip()

    def _get_content_statement(self, invoice, data_dict):
        message = (data_dict.get('message') or '').strip()
        reference_invoice = (invoice.th_reference_invoice or '').strip()

        if (
            (data_dict.get("payment_gateway") or "").lower() == "vcb"
            and message
            and reference_invoice
            and message != reference_invoice
            and message.endswith(reference_invoice)
        ):
            return self._get_invoice_qr_payment_purpose(invoice)

        return message

    def action_job_create_receipt(self, env, record, data, account_journal, is_order=True):
        """Hàm job tạo phiếu thu cho đơn hàng hoặc hóa đơn từ tất cả cổng thanh toán (VCB, OnePay...)."""
        data_dict = data.dict() if hasattr(data, "dict") else data
        gateway = data_dict.get("payment_gateway", "unknown").upper()
        payment_date = self._get_gateway_payment_date(env, data_dict)
        try:
            # Kiểm tra xem là đơn hàng hay hoá đơn
            if is_order:
                order = record
                # Tạo phiếu thu chi cho đơn hàng
                env['th.receipt.expenditure.book'].sudo().create_payment_receipt(
                    order, data, account_journal
                )
                _logger.info(f"Tạo phiếu thu {gateway} thành công cho đơn {order.name}")
            else:
                # Hoá đơn
                account_move = record
                # Lấy các thông tin từ account_move
                receipt_vals = {
                    'th_account_move_id': account_move.id,
                    'th_reference_invoice': account_move.th_reference_invoice,
                    'th_bill_date': payment_date,
                    'th_accounting_date': payment_date,
                    'th_amount': data_dict.get('amount', 0),
                    'th_payment_type': 'inbound' if account_move.move_type in (
                    'out_invoice', 'out_refund', 'out_receipt') else 'outbound',
                    'th_account_journal_id': account_move.th_journal_id.id,
                    'th_content_statement': self._get_content_statement(account_move, data_dict)
                }

                # Tạo phiếu thu chi tự động cho hoá đơn
                env['th.receipt.expenditure.book'].sudo().create(receipt_vals)
                _logger.info(f"Tạo phiếu thu chi tự động cho hoá đơn {account_move.name}")

        except Exception as e:
            _logger.exception(f"Lỗi khi tạo phiếu thu {gateway} cho {'đơn' if is_order else 'hoá đơn'} {record.name}: {str(e)}")

    # Tạo sao kê cho giao dịch OnePay không thành công
    def _create_failed_onepay_statement(self, env, gateway, data):
        account_journal = env["account.journal"].sudo().search([("th_payment_auto", "=", gateway)], limit=1)
        if not account_journal:
            _logger.warning("Không tìm thấy sổ kế toán cho gateway=%s, bỏ qua tạo sao kê thất bại", gateway)
            return False

        vals = {
            "th_account_journal_id": account_journal.id,
            "th_payment_date": self._get_gateway_payment_date(env, data),
            "th_amount": float(data.get("amount") or 0.0),
            "th_description": data.get("message")
                              or f"ONEPAY: Giao dịch không thành công (stage={data.get('stage')})",
            "th_note": json.dumps(data or {}, ensure_ascii=False),
            "th_state_link_invoice": "failed",
            "th_link_status": "missing_reference",
        }
        env["th.account.statement"].sudo().create(vals)
        return True

    @http.route('/transaction/processing', type='json', auth='public', methods=['POST'], csrf=False)
    def transaction_processing(self, **kwargs):
        """
        Endpoint chung cho các thông báo từ cổng thanh toán.
        Xử lý kết quả thanh toán và tạo phiếu thu, cập nhật trạng thái đơn hàng/hoá đơn.
        """
        env = request.env
        raw_body = request.httprequest.data.decode('utf-8') if request.httprequest.data else '{}'
        try:
            data = json.loads(raw_body)
        except json.JSONDecodeError:
            _logger.error("JSON decode error: %s", raw_body)
            data = {}

        gateway = data.get('payment_gateway', '').lower().strip()

        try:
            if data.get("stage") in ("success", "successful"):
                if data.get("th_order_ecm_id"):
                    order = env["sale.order"].sudo().search([
                        ("th_order_ecm_id", "=", data["th_order_ecm_id"]),
                        ("ecm_type", "=", data.get("ecm_type"))
                    ], limit=1)

                    if not order:
                        return self._log_and_return(env, gateway, data,
                                                    {"error": "Không tìm thấy đơn hàng"},
                                                    "failure", "Không tìm thấy đơn hàng", 404)

                    account_journal = env["account.journal"].sudo().search([("th_payment_auto", "=", gateway)], limit=1)
                    if not account_journal:
                        return self._log_and_return(env, gateway, data,
                                                    {"error": f"Không tìm thấy sổ kế toán: {gateway}"},
                                                    "failure", f"Không tìm thấy sổ kế toán: {gateway}", 400)

                    # Gọi hàm tạo phiếu thu
                    self.action_job_create_receipt(env, order, data, account_journal, is_order=True)

                    return self._log_and_return(env, gateway, data,
                                                {"message": f"Thanh toán {gateway.upper()} thành công"},
                                                "success", f"Thanh toán {gateway.upper()} thành công")

                else:
                    reference_id = data.get("reference_id")
                    if not reference_id:
                        # OnePay thiếu mã tham chiếu -> đẩy về Sao kê
                        if gateway == "onepay":
                            self._create_failed_onepay_statement(env, gateway, data)
                        return self._log_and_return(env, gateway, data,
                                                    {"error": "Thiếu reference_id"},
                                                    "failure", "Thiếu reference_id", 400)

                    account_move = env["account.move"].sudo().search([("th_reference_invoice", "=", reference_id)], limit=1)

                    if not account_move:
                        if gateway == "onepay":
                            self._create_failed_onepay_statement(env, gateway, data)
                        return self._log_and_return(env, gateway, data,
                                                    {"error": "Không tìm thấy hóa đơn"},
                                                    "failure", "Không tìm thấy hóa đơn", 404)

                    self.action_job_create_receipt(env, account_move, data, account_move.th_journal_id, is_order=False)

                    return self._log_and_return(env, gateway, data,
                                                {"message": f"Thanh toán {gateway.upper()} thành công"},
                                                "success", f"Thanh toán {gateway.upper()} thành công")

            else:
                return self._log_and_return(env, gateway, data,
                                            {"error": f"Giao dịch {gateway} thất bại"},
                                            "failure", f"Giao dịch {gateway} thất bại (stage={data.get('stage')})")

        except Exception as e:
            _logger.exception("Lỗi khi xử lý %s: %s", gateway, str(e))
            self._log_payment(env, gateway, data,{"error": str(e)}, "failure",
                              reference_id=data.get("th_order_ecm_id") or data.get("reference_id"))
            return {"status_code": 500, "message": f"Lỗi hệ thống khi xử lý {gateway}"}

    @staticmethod
    def _log_payment(env, gateway, request_data=None, response_data=None,status="pending", reference_id=None):
        """Ghi log giao dịch thanh toán vào th.payment.log"""
        try:
            env["th.payment.log"].sudo().create({
                "th_payment_gateway": gateway,
                "th_request_data": json.dumps(request_data or {}, ensure_ascii=False),
                "th_response_data": json.dumps(response_data or {}, ensure_ascii=False),
                "th_status": status,
                "th_reference_id": reference_id,
            })
        except Exception as log_err:
            _logger.error("Không thể ghi log payment: %s", str(log_err))

    def _log_and_return(self, env, gateway, req, res, status, msg, code=200):
        """Helper vừa ghi log vừa trả response"""
        self._log_payment(env, gateway, req, res, status, reference_id=req.get("th_order_ecm_id") or req.get("reference_id"))
        return {"status_code": code, "message": msg}
