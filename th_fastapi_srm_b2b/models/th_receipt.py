import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)


class ThReceiptExpenditureBook(models.Model):
    _name = "th.receipt.expenditure.book"
    _inherit = ["th.receipt.expenditure.book", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/receipts'
    _TH_CRON_BUILDER = '_th_build_receipt_payload'
    _TH_SYNC_API_TYPE = 'bsm'

    def _th_get_cron_sync_domain(self):
        """Loại trừ phiếu thu không phải của SRM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain.append(('th_module', '=', 'srm'))
        domain.append(('th_payment_type', '=', 'inbound'))
        domain += [
            ('th_account_move_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id.th_owner_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id.th_owner_id.th_type', '!=', 'aum'),
        ]
        return domain

    def _th_filter_syncable_domain(self):
        return self.sudo().filtered_domain([
            # ('th_uuid', '!=', False),
            # ('th_module', '=', 'srm'),
            ('th_payment_type', '=', 'inbound'),
            ('th_account_move_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id.th_owner_id', '!=', False),
            ('th_account_move_id.th_srm_lead_id.th_owner_id.th_type', '!=', 'aum'),
        ])

    SYNC_FIELDS = {
        'th_accounting_date',
        'th_amount',
        'th_reference_invoice',
        'th_account_move_id',
        'th_uuid',
    }

    def _need_sync_field(self, vals):
        if not vals:
            return False

        sync_fields = getattr(self, 'SYNC_FIELDS', set())

        if isinstance(vals, dict):
            return bool(set(vals.keys()) & sync_fields)

        if isinstance(vals, list):
            return any(
                isinstance(item, dict) and bool(set(item.keys()) & sync_fields)
                for item in vals
            )

        return False
    
    def _th_build_receipt_payload(self, rec):
        """
        Xây dựng dict dữ liệu theo schema của bsm_router.
        """
        try:
            data = {
                'th_accounting_date': rec.th_accounting_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_accounting_date', None) else False,
                'th_amount_totals': getattr(rec, 'th_amount', None) if getattr(rec, 'th_amount', None) is not None else 0,
                'th_reference_invoice': getattr(rec, 'th_reference_invoice', None),
                'th_student_code': (getattr(rec.th_account_move_id, 'th_student_code', None)) if getattr(rec, 'th_account_move_id', None) else False,
                'th_uuid': getattr(rec, 'th_uuid', None),
                'th_student_uuid': (getattr(rec.th_account_move_id.th_srm_lead_id, 'th_uuid', None) if getattr(rec.th_account_move_id, 'th_srm_lead_id', None) else False ) if getattr(rec, 'th_account_move_id', None) else False,
            }
            return data
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload phiếu thu: {str(e)}", {}, '_th_build_receipt_payload')

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để đẩy event đồng bộ vào outbox khi tạo phiếu thu"""
        records = super().create(vals_list)

        if not self.env.context.get('th_sync'):
            for record in records._th_filter_syncable_domain():
                data = self._th_build_receipt_payload(record)
                record._th_push_to_outbox('POST', '/api/receipts', data, th_module='srm')

        return records

    def write(self, vals):
        """Override write để đẩy event đồng bộ vào outbox khi cập nhật phiếu thu"""
        need_sync = self._need_sync_field(vals)
        result = super().write(vals)
        if not need_sync or self.env.context.get('th_sync'):
            return result
        for record in self._th_filter_syncable_domain():
            if not record.th_uuid:
                _logger.warning("Phiếu thu %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue
            data = self._th_build_receipt_payload(record)
            record._th_push_to_outbox('PUT', '/api/receipts', data, th_module='srm')

        return result

    def unlink(self):
        """Override unlink để đẩy event đồng bộ xóa vào outbox"""
        if not self.env.context.get('th_sync'):
            for rec in self._th_filter_syncable_domain():
                if not rec.th_uuid:
                    continue
                rec._th_push_to_outbox('DELETE', '/api/receipts', {}, th_module='srm')

        return super().unlink()
