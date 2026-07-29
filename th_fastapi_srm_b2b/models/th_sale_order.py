import logging
from odoo import api, fields, models

_logger = logging.getLogger(__name__)

def _get_name(value):
    if not value:
        return False
    try:
        return value[:1].name if hasattr(value, 'ids') else value
    except Exception:
        return False


class ThSaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ["sale.order", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/sale_orders'
    _TH_CRON_BUILDER = '_th_build_sale_order_payload'
    _TH_SYNC_API_TYPE = 'bsm'

    def _th_get_cron_sync_domain(self):
        """Loại trừ đơn hàng của AUM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain += [
            ('th_srm_lead_id', '!=', False),
            ('th_srm_lead_id.th_owner_id', '!=', False),
            ('th_srm_lead_id.th_owner_id.th_type', '!=', 'aum'),
        ]
        return domain

    def _th_filter_syncable_domain(self):
        """Loại trừ phiếu học tập AUM khi sync sang B2B."""
        return self.sudo().filtered_domain([
            ('th_srm_lead_id', '!=', False),
            ('th_srm_lead_id.th_owner_id', '!=', False),
            ('th_srm_lead_id.th_owner_id.th_type', '!=', 'aum'),
        ])

    SYNC_FIELDS = {
        'name',

        'partner_id',
        'th_customer_code_aum',
        'th_total_received',
        'th_total_received_excessive',
        'th_total_missing',
        'th_customer_phone',
        'th_customer_email',
        'th_customer_birthday',

        'th_uuid',
        'company_id',
        'th_srm_lead_id',
        'th_sale_order',
        'th_date_paid',
        'th_admissions_station_id',
        'th_payment_invoice_status',
        'th_student_code',
        'th_crm_lead_name_srm',
        'th_srm_school',
        'th_srm_major',
        'th_srm_class',
        'th_srm_specialization_class',
        'th_semester',
        'tuition_ticket_id',
    }

# Kiểm tra các trường thông tin đồng bộ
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

    def _th_get_order_line_payload(self, rec):
        """Map chi tiết đơn hàng."""
        if not hasattr(rec, 'order_line') or not rec.order_line:
            return None

        line_commands = [(5, 0, 0)]

        for line in rec.order_line:
            line_commands.append((0, 0, {
                'th_uuid': getattr(line, 'th_uuid', None) or None,
                'th_order_id': getattr(rec, 'th_uuid', None) if getattr(rec, 'th_uuid', None) else None,
                'th_product_template': getattr(line.product_id, 'display_name', False) or None,
                'th_product_uom_qty': str(getattr(line, 'product_uom_qty', 0.0) or 0.0),
                'th_price_unit': str(getattr(line, 'price_unit', 0.0) or 0.0),
                'th_discount': str(getattr(line, 'discount', 0.0) or 0.0),
                'th_price_subtotal': str(getattr(line, 'price_subtotal', 0.0) or 0.0),
            }))

        return line_commands

    def _th_build_sale_order_payload(self, rec):
        """
        Xây dựng dict dữ liệu theo schema của bsm_router.
        """
        try:
            data = {
                'name': getattr(rec, 'name', None),

                'th_partner': _get_name(rec.partner_id) if getattr(rec, 'partner_id', None) else False,
                'th_customer_code': getattr(rec, 'th_customer_code_aum', None),

                'th_total_received': float(rec.th_total_received or 0.0),
                'th_total_received_excessive': float(rec.th_total_received_excessive or 0.0),
                'th_total_missing': float(rec.th_total_missing or 0.0),

                'th_customer_phone': getattr(rec, 'th_customer_phone', None),
                'th_customer_email': getattr(rec, 'th_customer_email', None),

                'th_customer_birthday': rec.th_customer_birthday.isoformat()
                if getattr(rec, 'th_customer_birthday', None) else False,

                'th_order_line_ids': self._th_get_order_line_payload(rec),

                'th_uuid': getattr(rec, 'th_uuid', None),

                'th_company_id': getattr(rec.company_id, 'id', None)
                if getattr(rec, 'company_id', None) else False,

                'th_partner_id': getattr(rec.partner_id, 'id', None)
                if getattr(rec, 'partner_id', None) else False,

                'th_student_id': getattr(rec.th_srm_lead_id, 'th_uuid', None)
                if getattr(rec, 'th_srm_lead_id', None) else False,

                'th_module': getattr(rec, 'th_sale_order', None),
                'th_date_paid': getattr(rec, 'th_date_paid', None),

                'th_admissions_station': _get_name(rec.th_admissions_station_id)
                if getattr(rec, 'th_admissions_station_id', None) else False,

                'th_payment_status': getattr(rec, 'th_payment_invoice_status', None),
                'th_student_code': getattr(rec, 'th_student_code', None),
                'th_crm_lead_name_srm': getattr(rec, 'th_crm_lead_name_srm', None),

                'th_srm_school': _get_name(rec.th_srm_school)
                if getattr(rec, 'th_srm_school', None) else False,

                'th_srm_major': _get_name(rec.th_srm_major)
                if getattr(rec, 'th_srm_major', None) else False,

                'th_srm_class': getattr(rec, 'th_srm_class', None),
                'th_srm_specialization_class': getattr(rec, 'th_srm_specialization_class', None),
                'th_semester': getattr(rec, 'th_semester', None),

                'th_tuition_ticket_id': getattr(rec.tuition_ticket_id, 'id', None)
                if getattr(rec, 'tuition_ticket_id', None) else False,

                'th_tuition_ticket_uuid': getattr(rec.tuition_ticket_id, 'th_uuid', None)
                if getattr(rec, 'tuition_ticket_id', None) else False,
            }
            return data
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload đơn hàng: {str(e)}", {}, '_th_build_sale_order_payload')

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để đẩy event đồng bộ vào outbox khi tạo đơn hàng"""
        records = super().create(vals_list)

        if not self.env.context.get('th_sync'):
            for record in records._th_filter_syncable_domain():
                data = self._th_build_sale_order_payload(record)
                record._th_push_to_outbox('POST', '/api/sale_orders', [data], th_module='srm')

        return records

    def write(self, vals):
        """Override write để đẩy event đồng bộ vào outbox khi cập nhật đơn hàng"""
        need_sync = self._need_sync_field(vals)
        result = super().write(vals)

        if not need_sync or self.env.context.get('th_sync'):
            return result
        for record in self._th_filter_syncable_domain():
            if not record.th_uuid:
                _logger.warning("Đơn hàng %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue

            data = self._th_build_sale_order_payload(record)
            record._th_push_to_outbox('PUT', '/api/sale_orders', data, th_module='srm')

        return result

    def unlink(self):
        """Override unlink để đẩy event đồng bộ xóa vào outbox"""

        if not self.env.context.get('th_sync'):
            for rec in self._th_filter_syncable_domain():
                if not rec.th_uuid:
                    continue
                rec._th_push_to_outbox('DELETE', '/api/sale_orders', {}, th_module='srm')

        return super().unlink()
