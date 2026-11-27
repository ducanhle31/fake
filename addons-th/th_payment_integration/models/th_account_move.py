from odoo import fields, models, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    _TH_QR_CODE_BATCH_SIZE = 100

    th_user_reference = fields.Char("Mã tài khoản tham chiếu", copy=False, readonly=True)
    th_qr_code_raw = fields.Text("Chuỗi QR", readonly=True)
    th_qr_code_invoice = fields.Binary("Mã QR thanh toán", readonly=True)
    th_payment_gateway_response = fields.Text("Kết quả trả về từ cồng thanh toán", readonly=True)
            
    @api.model
    def _get_qr_code_batch_size(self):
        batch_size = self.env['ir.config_parameter'].sudo().get_param(
            'th_payment_integration.qr_code_batch_size',
            default=self._TH_QR_CODE_BATCH_SIZE,
        )

        try:
            batch_size = int(batch_size)
        except (TypeError, ValueError):
            _logger.warning(
                "Invalid QR code batch size config: %s. Fallback to %s.",
                batch_size,
                self._TH_QR_CODE_BATCH_SIZE,
            )
            batch_size = self._TH_QR_CODE_BATCH_SIZE

        return max(batch_size, 1)

    @api.model
    def _split_qr_code_batches(self, invoice_ids, batch_size=False):
        invoice_ids = list(dict.fromkeys(invoice_ids or []))
        batch_size = batch_size or self._get_qr_code_batch_size()

        return [
            invoice_ids[index:index + batch_size]
            for index in range(0, len(invoice_ids), batch_size)
        ]

    @api.model
    def job_generate_qr_code_batch(
        self,
        invoice_ids,
        period_ids=False,
        ticket_count=False,
        batch_index=1,
        batch_count=1,
    ):
        """Queue Job: tạo mã QR cho danh sách hóa đơn."""
        period_ids = period_ids or []
        invoice_batches = self._split_qr_code_batches(invoice_ids)

        if batch_count == 1 and len(invoice_batches) > 1:
            invoice_ids = list(dict.fromkeys(invoice_ids or []))
            period_key = '_'.join(map(str, sorted(period_ids)))
            if not period_key:
                period_key = 'invoices_%s_%s_%s' % (
                    len(invoice_ids),
                    invoice_ids[0],
                    invoice_ids[-1],
                )
            total_batches = len(invoice_batches)

            for child_index, batch_invoice_ids in enumerate(invoice_batches, start=1):
                self.with_delay(
                    description="Generate QR code batch %s/%s (%s invoices)" % (
                        child_index,
                        total_batches,
                        len(batch_invoice_ids),
                    ),
                    identity_key='generate_qr_code_period_%s_batch_%s' % (
                        period_key,
                        child_index,
                    ),
                ).job_generate_qr_code_batch(
                    batch_invoice_ids,
                    period_ids,
                    ticket_count,
                    child_index,
                    total_batches,
                )

            result = {
                'queued_batch_count': total_batches,
                'total_count': len(list(dict.fromkeys(invoice_ids or []))),
                'batch_size': self._get_qr_code_batch_size(),
            }
            _logger.info(
                "Split QR code generation into %s batches. result=%s, period_ids=%s, ticket_count=%s",
                total_batches,
                result,
                period_ids,
                ticket_count,
            )
            return result

        invoices = self.sudo().browse(invoice_ids).exists().filtered(
            lambda move: move.move_type == 'out_invoice'
        )

        total_count = len(invoices)
        period_ids = period_ids or []

        _logger.info(
            "Start QR code batch %s/%s with %s invoices. period_ids=%s, ticket_count=%s",
            batch_index,
            batch_count,
            total_count,
            period_ids,
            ticket_count,
        )

        if not invoices:
            _logger.warning(
                "Queue Job tạo QR không còn hóa đơn hợp lệ để xử lý. period_ids=%s",
                period_ids,
            )

            return {
                'success_count': 0,
                'skipped_count': 0,
                'failed_count': 0,
                'total_count': 0,
                'batch_index': batch_index,
                'batch_count': batch_count,
            }

        success_count = 0
        skipped_count = 0
        failed_count = 0

        for invoice in invoices:
            journal = invoice.th_journal_id
            gateway = journal.th_payment_gateway_id if journal else False

            if not gateway:
                skipped_count += 1
                _logger.info(
                    "Bỏ qua tạo QR cho hóa đơn %s vì chưa có cổng thanh toán.",
                    invoice.name or invoice.id,
                )
                continue

            try:
                with self.env.cr.savepoint():
                    gateway.sudo().create_qr_code_request(invoice)
                success_count += 1

            except NotImplementedError:
                failed_count += 1
                _logger.exception(
                    "Cổng thanh toán %s chưa hỗ trợ tạo QR cho hóa đơn %s.",
                    gateway.name,
                    invoice.name or invoice.id,
                )

            except Exception:
                failed_count += 1
                _logger.exception(
                    "Lỗi khi tạo QR từ gateway %s cho hóa đơn %s.",
                    gateway.name,
                    invoice.name or invoice.id,
                )

        result = {
            'success_count': success_count,
            'skipped_count': skipped_count,
            'failed_count': failed_count,
            'total_count': total_count,
            'batch_index': batch_index,
            'batch_count': batch_count,
        }

        _logger.info(
            "Hoàn tất job tạo QR: %s. period_ids=%s, ticket_count=%s",
            result,
            period_ids,
            ticket_count,
        )

        return result

    @api.model
    def create(self, vals):
        """Ghi đè phương thức tạo để tự động gán các thông tin cho hóa đơn."""
        record = super().create(vals)

        sale_orders = record.line_ids.sale_line_ids.order_id
        if not sale_orders:
            return record

        # Liên kết hóa đơn với phiếu chăm sóc học phí nếu có
        sale_orders = sale_orders.filtered(lambda so: so.tuition_ticket_id)
        if sale_orders:
            sale_orders.mapped('tuition_ticket_id').write({
                'th_invoice_id': record.id
            })

        # Liên kết sổ nhật ký dựa vào Trường học khi tạo hóa đơn SRM
        if record.move_type == 'out_invoice' and vals.get('th_account_move') == 'srm' and vals.get('th_srm_major'):
            journal = self.env['account.journal'].search([
                ('th_origin_id', '=', vals['th_srm_major']),
                ('th_payment_gateway_id', '!=', False)
            ], limit=1)

            if journal:
                record.th_journal_id = journal.id
        return record

    # Ghi đè "Xác nhận" hóa đơn để tự động tạo mã QR khi xác nhận hóa đơn SRM
    # def action_post(self):
    #     res = super().action_post()
    #     for rec in self:
    #         if (rec.move_type == 'out_invoice' and rec.th_account_move == 'srm' and rec.th_srm_major
    #                 and not rec.th_user_reference and rec.th_journal_id):
    #             gateway = rec.th_journal_id.th_payment_gateway_id
    #             try:
    #                 gateway.create_qr_code_request(rec)
    #             except NotImplementedError:
    #                 _logger.warning(f"Cổng thanh toán {gateway.name} không hỗ trợ tạo mã QR cho hoá đơn {rec.name}.")
    #             except Exception as e:
    #                 _logger.error(f"Lỗi khi tạo QR code từ gateway {gateway.name} cho hoá đơn {rec.name}: {e}")
    #         return res

    def action_create_qr_code(self):
        """Tạo mã QR cho hóa đơn (hiện tại mới tạo cho SRM)."""
        self.ensure_one()

        if not self.th_srm_major:
            raise UserError(_("Trường học không được thiết lập cho hóa đơn này."))

        journal = self.env['account.journal'].search([
            ('th_origin_id', '=', self.th_srm_major.id),
            ('th_payment_gateway_id', '!=', False)
        ], limit=1)

        if not journal:
            raise UserError(_("Không tìm thấy sổ nhật ký liên kết với Trường học cho hóa đơn này."))

        # Dùng sudo() để đọc cổng thanh toán liên kết với sổ nhật ký
        gateway = journal.sudo().th_payment_gateway_id
        if not gateway:
            raise UserError(_("Sổ nhật ký này chưa được liên kết với cổng thanh toán."))

        try:
            # (th_private_key, th_secret_key, th_access_token...) đã được giới hạn groups='base.group_system'.
            # Người dùng thường (Kế toán/CSKH) khi tạo mã QR cần quyền thực thi ngầm để ký điện tử RSA-SHA256
            # và gọi API ngân hàng/OnePay mà không làm rò rỉ khóa bí mật ra giao diện người dùng.
            gateway.sudo().create_qr_code_request(self)
        except NotImplementedError:
            raise UserError(_("Cổng thanh toán %s chưa hỗ trợ tạo mã QR.") % gateway.name)
        except Exception as e:
            raise UserError(_("Lỗi khi tạo mã QR từ cổng thanh toán %s: %s") % (gateway.name, str(e)))

    def download_qr_image(self):
        self.ensure_one()
        if self.th_qr_code_invoice:
            # Tạo action download file
            return {
                'type': 'ir.actions.act_url',
                'url': '/web/content/account.move/{}/th_qr_code_invoice?download=true'.format(self.id),
                'target': 'self',
            }
        return True
