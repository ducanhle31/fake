import logging

from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

_SALE_ORDER_API_TYPE_MAP = {
    'apm': 'bpm',
    'srm': 'bsm',
}
_SALE_ORDER_ENDPOINT = '/api/sale_orders'

def _get_name(value):
    if not value:
        return None
    try:
        return value[:1].name if hasattr(value, 'ids') else value
    except Exception:
        return None


class SaleOrderSyncMixin(models.Model):
    _name = 'sale.order'
    _inherit = ['sale.order', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = _SALE_ORDER_ENDPOINT
    _TH_CRON_BUILDER = None

    _TH_BPM_PAYLOAD_FIELDS = [
        'name', 'partner_id', 'th_origin_id', 'th_apm_id', 'amount_total',
        'th_status', 'th_payment_invoice_status', 'th_payment_status',
        'th_sale_order', 'th_module', 'th_customer_code', 'th_customer_email',
        'th_customer_phone', 'th_customer_birthday', 'th_total_received_excessive',
        'th_total_received', 'th_total_missing', 'th_source_group',
        'th_status_category', 'th_date_paid', 'th_apm_lead_name',
        'th_status_refund', 'order_line',
    ]

    _TH_BSM_SYNC_FIELDS = {
        'name', 'partner_id', 'th_customer_code_aum', 'th_total_received',
        'th_total_received_excessive', 'th_total_missing', 'th_customer_phone',
        'th_customer_email', 'th_customer_birthday', 'th_uuid', 'company_id',
        'th_srm_lead_id', 'th_sale_order', 'th_date_paid',
        'th_admissions_station_id', 'th_payment_invoice_status',
        'th_student_code', 'th_crm_lead_name_srm', 'th_srm_school',
        'th_srm_major', 'th_srm_class', 'th_srm_specialization_class',
        'th_semester', 'tuition_ticket_id', 'date_order', 'th_tuition_completion_date_srm'
    }


    def _th_get_sync_api_type_for_record(self, record):
        """Trả về api_type ('bpm' hoặc 'bsm') dựa trên th_sale_order của record."""
        return _SALE_ORDER_API_TYPE_MAP.get(record.th_sale_order)

    def _th_get_sync_api_type(self):
        """Override: unified model không có api_type cố định ở class level.
        """
        raise UserError(
            "SaleOrderSyncMixin không khai báo _TH_SYNC_API_TYPE cố định. "
            "Dùng _th_get_sync_api_type_for_record(record) để lấy api_type cho từng bản ghi."
        )

    def _th_get_bpm_sale_order_cron_domain(self):
        """Domain lọc đơn hàng thuộc luồng BPM (APM)."""
        return [('th_sale_order', '=', 'apm')]

    def _th_get_bsm_sale_order_cron_domain(self):
        """Domain lọc đơn hàng thuộc luồng BSM (SRM)."""
        return [
            ('th_srm_lead_id', '!=', False),
            ('th_srm_lead_id.th_owner_id', '!=', False),
            ('th_srm_lead_id.th_owner_id.th_type', '!=', 'aum'),
        ]

    def _th_get_domain_for_api_type(self, api_type):
        """Trả về domain lọc tương ứng với api_type."""
        if api_type == 'bpm':
            return self._th_get_bpm_sale_order_cron_domain()
        if api_type == 'bsm':
            return self._th_get_bsm_sale_order_cron_domain()
        return []

    def _th_get_cron_sync_domain(self):
        """Override: thêm domain lọc theo api_type từ context cron."""
        base_domain = super()._th_get_cron_sync_domain()
        api_type = self.env.context.get('th_sync_api_type')
        if api_type:
            extra = self._th_get_domain_for_api_type(api_type)
            return base_domain + extra
        return base_domain

    def _th_filter_syncable(self, api_type=None):
        """Lọc các record hợp lệ để sync"""
        domain = self._th_get_domain_for_api_type(api_type) if api_type else []
        return self.filtered_domain(domain)

    def _th_get_cron_sync_builder(self):
        """Override: trả về dispatcher, không dùng builder đơn lẻ."""
        return self._th_dispatch_build_payload

    def _th_dispatch_build_payload(self, rec):
        """Dispatcher: chọn builder phù hợp theo api_type của record."""
        api_type = self._th_get_sync_api_type_for_record(rec)
        if api_type == 'bpm':
            return self._th_build_sale_order_payload_bpm(rec)
        if api_type == 'bsm':
            return self._th_build_sale_order_payload_bsm(rec)
        _logger.warning(
            "Không xác định được api_type cho sale.order %s (th_sale_order=%s), bỏ qua.",
            rec.name, rec.th_sale_order,
        )
        return None

    def _th_get_order_line_payload(self, rec):
        """Map order_line sang command list cho B2B."""
        if not hasattr(rec, 'order_line') or not rec.order_line:
            return None

        line_commands = [(5, 0, 0)]
        for line in rec.order_line:
            line_commands.append((0, 0, {
                'th_uuid': getattr(line, 'th_uuid', None) or None,
                'th_order_id': getattr(rec, 'th_uuid', None) or None,
                'th_product_template': getattr(line.product_id, 'display_name', False) or None,
                'th_product_uom_qty': str(getattr(line, 'product_uom_qty', 0.0) or 0.0),
                'th_price_unit': str(getattr(line, 'price_unit', 0.0) or 0.0),
                'th_discount': str(getattr(line, 'discount', 0.0) or 0.0),
                'th_price_subtotal': str(getattr(line, 'price_subtotal', 0.0) or 0.0),
            }))
        return line_commands

    def _th_build_sale_order_payload_bpm(self, rec):
        """Xây dựng payload đơn hàng APM để đồng bộ sang BPM."""
        try:
            th_payment_status = None

            if rec.invoice_ids:
                # Lấy hóa đơn có ngày thanh toán gần nhất
                paid_invoices = rec.invoice_ids.filtered(lambda inv: inv.th_final_payment_date)
                if paid_invoices:
                    latest_paid = paid_invoices.sorted(key=lambda inv: inv.th_final_payment_date, reverse=True)[0]

                first_invoice = rec.invoice_ids[0]
                th_payment_status = first_invoice.th_payment_status if hasattr(first_invoice, 'th_payment_status') else None

            return {
                'th_uuid': getattr(rec, 'th_uuid', False) or None,
                'name': rec.name or None,
                'th_partner': getattr(rec.partner_id, 'name', False) or None if rec.partner_id else None,
                'th_customer_code': rec.th_customer_code or None if hasattr(rec, 'th_customer_code') else None,
                'th_total_received_excessive': float(rec.th_total_received_excessive or 0.0),
                'th_total_received': float(rec.th_total_received or 0.0),
                'th_total_missing': float(rec.th_total_missing or 0.0),
                'th_customer_email': rec.th_customer_email or None if hasattr(rec, 'th_customer_email') else None,
                'th_customer_phone': rec.th_customer_phone or None if hasattr(rec, 'th_customer_phone') else None,
                'th_customer_birthday': rec.th_customer_birthday.strftime('%Y-%m-%d') if getattr(rec, 'th_customer_birthday', None) else None,
                'th_order_line_ids': self._th_get_order_line_payload(rec),
                'th_source_group': rec.th_apm_source_group_id.name or None if hasattr(rec, 'th_apm_source_group_id') else None,
                'th_channel': rec.th_channel_id.name or None if hasattr(rec, 'th_channel_id') else None,
                'th_origin_id': getattr(rec.th_origin_id, 'th_uuid', False) or None if hasattr(rec, 'th_origin_id') and rec.th_origin_id else None,
                'th_apm_id': rec.th_apm_id.th_uuid or None if hasattr(rec, 'th_apm_id') and rec.th_apm_id else None,
                'amount_total': rec.amount_total if hasattr(rec, 'amount_total') else 0.0,
                'th_date_paid': getattr(rec, 'th_final_payment_date', None).strftime('%Y-%m-%d') if getattr(rec, 'th_final_payment_date', None) else None,
                'th_payment_status': th_payment_status,
                'th_apm_lead_name': rec.th_apm_lead_name or None if hasattr(rec, 'th_apm_lead_name') else None,
                'th_module': rec.th_sale_order if rec.th_sale_order else None,
                'th_status_refund': rec.th_status_refund or None if hasattr(rec, 'th_status_refund') else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload BPM sale.order: {str(e)}", {}, '_th_build_sale_order_payload_bpm')
            raise

    def _th_build_sale_order_payload_bsm(self, rec):
        """Xây dựng payload đơn hàng SRM để đồng bộ sang BSM."""
        try:
            return {
                'name': getattr(rec, 'name', None) or None,
                'th_partner': getattr(rec, 'partner_id', None) and _get_name(rec.partner_id) or None,
                'th_customer_code': getattr(rec, 'th_customer_code', None) or None,
                'th_total_received': float(rec.th_total_received or 0.0),
                'th_total_received_excessive': float(rec.th_total_received_excessive or 0.0),
                'th_total_missing': float(rec.th_total_missing or 0.0),
                'th_customer_phone': getattr(rec, 'th_customer_phone', None) or None,
                'th_customer_email': getattr(rec, 'th_customer_email', None) or None,
                'th_customer_birthday': rec.th_customer_birthday.strftime('%Y-%m-%d') if getattr(rec, 'th_customer_birthday', None) else None,
                'th_order_line_ids': self._th_get_order_line_payload(rec),
                'th_uuid': getattr(rec, 'th_uuid', None) or None,
                'th_company_id': getattr(rec.company_id, 'id', None) if getattr(rec, 'company_id', None) else None,
                'th_partner_id': getattr(rec.partner_id, 'id', None) if getattr(rec, 'partner_id', None) else None,
                'th_student_id': getattr(rec.th_srm_lead_id, 'th_uuid', None) if getattr(rec, 'th_srm_lead_id', None) else None,
                'th_module': getattr(rec, 'th_sale_order', None) or None,
                'th_date_paid': getattr(rec, 'th_final_payment_date', None).strftime('%Y-%m-%d') if getattr(rec, 'th_final_payment_date', None) else None,
                'date_order': getattr(rec, 'date_order', None).strftime('%Y-%m-%d') if getattr(rec, 'date_order', None) else None,
                'th_tuition_completion_date_srm': getattr(rec, 'th_tuition_completion_date_srm', None).strftime('%Y-%m-%d') if getattr(rec, 'th_tuition_completion_date_srm', None) else None,
                'th_admissions_station': getattr(rec, 'th_admissions_station_id', None) and _get_name(rec.th_admissions_station_id) or None,
                'th_payment_status': getattr(rec, 'th_payment_invoice_status', None) or None,
                'th_student_code': getattr(rec, 'th_student_code', None) or None,
                'th_crm_lead_name_srm': getattr(rec, 'th_crm_lead_name_srm', None) or None,
                'th_srm_school': getattr(rec, 'th_srm_school', None) and _get_name(rec.th_srm_school) or None,
                'th_srm_major': getattr(rec, 'th_srm_major', None) and _get_name(rec.th_srm_major) or None,
                'th_srm_class': getattr(rec, 'th_srm_class', None) or None,
                'th_srm_specialization_class': getattr(rec, 'th_srm_specialization_class', None) or None,
                'th_semester': getattr(rec, 'th_semester', None) or None,
                'th_tuition_ticket_id': getattr(rec.tuition_ticket_id, 'id', None) if getattr(rec, 'tuition_ticket_id', None) else None,
                'th_tuition_ticket_uuid': getattr(rec.tuition_ticket_id, 'th_uuid', None) if getattr(rec, 'tuition_ticket_id', None) else None,
                'amount_total': rec.amount_total if hasattr(rec, 'amount_total') else 0.0,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload BSM sale.order: {str(e)}", {}, '_th_build_sale_order_payload_bsm')
            raise

    @api.model
    def th_job_sync_b2b_batch(self, record_ids):
        """Override: tách records theo api_type rồi xử lý từng nhóm riêng.
        """
        endpoint = self._th_get_cron_sync_endpoint()
        if not endpoint:
            _logger.info('Bỏ qua cron sync sale.order do chưa cấu hình endpoint')
            return True

        records = self.browse(record_ids).exists()
        if not records:
            return True

        records = records.filtered(lambda r: r.th_b2b_sync_state in (False, 'queued'))
        if not records:
            return True

        groups = {}
        for rec in records:
            api_type = self._th_get_sync_api_type_for_record(rec)
            if not api_type:
                _logger.warning(
                    "sale.order %s (th_sale_order=%s) không xác định được api_type, bỏ qua.",
                    rec.name, rec.th_sale_order,
                )
                rec.with_context(th_sync=True).write({'th_b2b_sync_state': 'error'})
                continue
            groups.setdefault(api_type, self.browse())
            groups[api_type] |= rec

        for api_type, group_records in groups.items():
            self._th_process_cron_batch_for_api_type(group_records, api_type, endpoint)

        return True

    def _th_process_cron_batch_for_api_type(self, records, api_type, endpoint):
        """Thực thi sync một nhóm records cùng api_type."""
        th_api, headers = self._th_get_api_config(th_type=api_type)
        url = f"{th_api.th_url_api}{th_api.th_api_root}{endpoint}"

        payload_list = []
        payload_records = self.browse()
        skipped_records = self.browse()

        for rec in records:
            if not rec.th_uuid:
                skipped_records |= rec
                continue

            payload = self._th_dispatch_build_payload(rec)
            if not payload:
                skipped_records |= rec
                continue

            payload_list.append(payload)
            payload_records |= rec

        if skipped_records:
            skipped_records.with_context(th_sync=True).write({'th_b2b_sync_state': 'error'})

        if not payload_list:
            return

        function_name = f"cron_sync_sale_order_{api_type}"
        success_msg = f"Cron đồng bộ thành công {len(payload_list)} sale.order ({api_type})"

        try:
            self._th_call_api(
                'POST', url, payload_list, function_name, headers,
                timeout=300, success_msg=success_msg,
            )
            self._th_mark_sync_done(payload_records)
        except (UserError, Exception) as error:
            self.env['th.b2b.sync.outbox'].th_enqueue_for_retry(
                payload_records,
                str(error),
                method='POST',
                url=url,
                payload=payload_list,
                api_type=api_type,
            )
            _logger.warning(
                'Cron đồng bộ sale.order (%s) thất bại, đã đánh dấu retry cho %s bản ghi: %s',
                api_type, len(payload_records), str(error),
            )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        if self.env.context.get('th_sync'):
            return records

        for record in records:
            api_type = self._th_get_sync_api_type_for_record(record)
            if not api_type:
                continue

            if not record.th_uuid:
                _logger.warning("sale.order %s không có th_uuid, bỏ qua đồng bộ outbox", record.name)
                continue

            if api_type == 'bpm':
                self._th_outbox_create_bpm(record)
            elif api_type == 'bsm':
                self._th_outbox_create_bsm(record)

        return records

    def _th_outbox_create_bpm(self, record):
        """Đẩy vào outbox khi tạo đơn hàng APM (thay cho realtime)."""
        if not record._th_filter_syncable(api_type='bpm') & record:
            return
        data = self._th_build_sale_order_payload_bpm(record)
        if not data:
            return
        record._th_push_to_outbox('POST', _SALE_ORDER_ENDPOINT, [data],api_type='bpm', th_module='apm')

    def _th_outbox_create_bsm(self, record):
        """Đẩy vào outbox khi tạo đơn hàng SRM."""
        if not record._th_filter_syncable(api_type='bsm') & record:
            return
        data = self._th_build_sale_order_payload_bsm(record)
        if not data:
            return
        record._th_push_to_outbox('POST', _SALE_ORDER_ENDPOINT, [data],api_type='bsm', th_module='srm')

    def write(self, vals):
        vals = self._th_prepare_vals_mark_pending_cron_sync(
            vals, tracked_fields=self._TH_BPM_PAYLOAD_FIELDS
        )
        result = super().write(vals)

        if self.env.context.get('th_sync'):
            return result

        for record in self:
            api_type = self._th_get_sync_api_type_for_record(record)
            if not api_type:
                continue

            if not record.th_uuid:
                _logger.warning("sale.order %s không có th_uuid, bỏ qua đồng bộ outbox", record.name)
                continue

            if api_type == 'bpm':
                if any(field in vals for field in self._TH_BPM_PAYLOAD_FIELDS):
                    self._th_outbox_write_bpm(record)
            elif api_type == 'bsm':
                if any(field in vals for field in self._TH_BSM_SYNC_FIELDS):
                    self._th_outbox_write_bsm(record)

        return result

    def _th_outbox_write_bpm(self, record):
        """Đẩy vào outbox khi cập nhật đơn hàng APM (thay cho realtime)."""
        if not record._th_filter_syncable(api_type='bpm') & record:
            return
        data = self._th_build_sale_order_payload_bpm(record)
        if not data:
            return
        record._th_push_to_outbox('PUT', _SALE_ORDER_ENDPOINT, data, api_type='bpm', th_module='apm')

    def _th_outbox_write_bsm(self, record):
        """Đẩy vào outbox khi cập nhật đơn hàng SRM."""
        if not record._th_filter_syncable(api_type='bsm') & record:
            return
        data = self._th_build_sale_order_payload_bsm(record)
        if not data:
            return
        record._th_push_to_outbox('PUT', _SALE_ORDER_ENDPOINT, data, api_type='bsm', th_module='srm')

    def unlink(self):
        if not self.env.context.get('th_sync'):
            bpm_records = self.filtered(lambda r: r.th_uuid and r.th_sale_order == 'apm')
            bsm_records = self._th_filter_syncable(api_type='bsm').filtered(lambda r: r.th_uuid)

            for rec in bpm_records:
                rec._th_push_to_outbox('DELETE', _SALE_ORDER_ENDPOINT, {}, api_type='bpm', th_module='apm')

            for rec in bsm_records:
                rec._th_push_to_outbox('DELETE', _SALE_ORDER_ENDPOINT, {}, api_type='bsm', th_module='srm')

        return super().unlink()
    
    @api.depends('invoice_ids.th_final_payment_date')
    def _compute_th_tuition_completion_date_srm(self):
        for rec in self:
            if rec.th_sale_order == 'srm' and len(rec.invoice_ids) == 1:
                old_date = rec._origin.th_tuition_completion_date_srm
                new_date = rec.invoice_ids.th_final_payment_date
                rec.th_tuition_completion_date_srm = new_date
                
                if isinstance(rec.id, int) and not rec.env.context.get('onchange') and old_date != new_date:
                    if not rec.env.context.get('th_sync'):
                        rec._th_outbox_write_bsm(rec)

