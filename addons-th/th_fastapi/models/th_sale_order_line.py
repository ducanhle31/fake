import logging
from odoo import models

_logger = logging.getLogger(__name__)

_TH_CRON_ENDPOINT = '/api/sale_order_lines'

def _get_name(value):
    if not value:
        return None
    try:
        return value[:1].name if hasattr(value, 'ids') else value
    except Exception:
        return None


class ThSaleOrderLine(models.Model):
    _name = "sale.order.line"
    _inherit = ["sale.order.line", "th.b2b.sync.mixin"]

    SYNC_FIELDS = {
        'order_id',
        'product_template_id',
        'product_uom_qty',
        'price_unit',
        'discount',
        'price_subtotal',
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

    def _th_build_sale_order_line_payload(self, rec):
        """Xây dựng payload chi tiết đơn hàng dùng chung."""
        try:
            data = {
                'th_order_id': getattr(rec.order_id, 'th_uuid', None) if getattr(rec, 'order_id', None) else None,
                'th_product_template': _get_name(rec.product_template_id) if getattr(rec, 'product_template_id', None) else None,
                'th_product_uom_qty': str(rec.product_uom_qty) if getattr(rec, 'product_uom_qty', None) is not None else None,
                'th_price_unit': str(rec.price_unit) if getattr(rec, 'price_unit', None) is not None else None,
                'th_discount': str(rec.discount) if getattr(rec, 'discount', None) is not None else None,
                'th_price_subtotal': str(rec.price_subtotal) if getattr(rec, 'price_subtotal', None) is not None else None,
                'th_uuid': getattr(rec, 'th_uuid', None) or None,
            }
            return data
        except Exception as e:
            self._th_log_api(
                'error',
                f"Lỗi xây dựng payload chi tiết đơn hàng: {str(e)}",
                {},
                '_th_build_sale_order_line_payload'
            )
            return {}

    def write(self, vals):
        need_sync = self._need_sync_field(vals)
        result = super().write(vals)

        if not need_sync or self.env.context.get('th_sync'):
            return result
        for record in self:
            if not record.th_uuid:
                _logger.warning("chi tiết đơn hàng %s không có th_uuid, bỏ qua đồng bộ", record.id)
                continue
            if any(field in vals for field in self.SYNC_FIELDS):
                data = self._th_build_sale_order_line_payload(record)
                if data:
                    record._th_push_to_outbox('PUT', _TH_CRON_ENDPOINT, data, api_type='b2b', th_module='srm')

        return result

    def unlink(self):
        if not self.env.context.get('th_sync'):
            for rec in self:
                if not rec.th_uuid:
                    continue
                rec._th_push_to_outbox('DELETE', _TH_CRON_ENDPOINT, {}, api_type='b2b', th_module='srm')

        return super().unlink()