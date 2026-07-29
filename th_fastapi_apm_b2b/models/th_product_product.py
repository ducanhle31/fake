import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThProductProductB2B(models.Model):
    _name = 'product.product'
    _inherit = ['product.product', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/product_products'
    _TH_CRON_BUILDER = '_th_build_product_product_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'default_code', 'categ_id', 'th_origin_id'
    ]

    def _th_build_product_product_payload(self, rec):
        """Xây dựng payload biến thể sản phẩm để đồng bộ sang BPM"""
        try:
            return {
                'th_uuid': rec.th_uuid or None,
                'name': rec.name or None,
                'default_code': rec.default_code or None,
                'categ_id': rec.categ_id.th_uuid if rec.categ_id else None,
                'th_origin_id': rec.th_origin_id.th_uuid if rec.th_origin_id else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload product.product: {str(e)}", {}, '_th_build_product_product_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        """
        Đồng bộ biến thể sản phẩm sang b2b khi tạo mới.
        """
        records = super(ThProductProductB2B, self).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/product_products"

                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning("Biến thể sản phẩm %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue
                    payload_list.append(self._th_build_product_product_payload(record))

                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_product_product',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} biến thể sản phẩm lên BPM.",
                        )
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ batch biến thể sản phẩm: %s", str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ product.product (create): %s", str(e))

        return records

    def write(self, vals):
        """
        Đồng bộ biến thể sản phẩm sang b2b khi cập nhật.
        """
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals)
        result = super().write(vals)

        if not self.env.context.get('th_sync') and any(field in vals for field in self._TH_SYNC_FIELDS) and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")

                for record in self:
                    if not record.th_uuid:
                        _logger.warning("Biến thể sản phẩm %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/product_products/{record.th_uuid}"
                    data = self._th_build_product_product_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'update_product_product', headers,
                                       success_msg=f"Biến thể sản phẩm '{record.name}' đã cập nhật trên BPM.")
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ biến thể sản phẩm %s: %s", record.name, str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ product.product (write): %s", str(e))

        return result

    def unlink(self):
        """
        Đồng bộ xóa biến thể sản phẩm sang b2b khi xóa.
        """
        if not self._th_is_realtime_mode():
            return super().unlink()

        product_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type="bpm")

            for th_uuid, name in product_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/product_products/{th_uuid}",
                        {},
                        'delete_product_product',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa biến thể sản phẩm %s trên BPM: %s", name, str(e))

        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa product.product: %s", str(e))

        return result
