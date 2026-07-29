import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThProductCategoryB2B(models.Model):
    _name = 'product.category'
    _inherit = ['product.category', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/product_categories'
    _TH_CRON_BUILDER = '_th_build_product_category_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'categ_type', 'th_module_ids', 'th_origin_ids', 'parent_id'
    ]

    def _th_build_product_category_payload(self, rec):
        """Xây dựng payload danh mục sản phẩm để đồng bộ sang BPM"""
        try:
            return {
                'th_uuid': rec.th_uuid or None,
                'name': rec.name or None,
                'categ_type': rec.categ_type or None,
                'th_module_names': rec.th_module_ids.mapped('name') if rec.th_module_ids else [],
                'th_origin_ids': rec.th_origin_ids.mapped('th_uuid') if rec.th_origin_ids else [],
                'parent_id': rec.parent_id.th_uuid if rec.parent_id else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload product.category: {str(e)}", {}, '_th_build_product_category_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        """
        Đồng bộ danh mục sản phẩm sang b2b khi tạo mới.
        """
        records = super(ThProductCategoryB2B, self).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/product_categories"

                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning("Danh mục sản phẩm %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue
                    payload_list.append(self._th_build_product_category_payload(record))

                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_product_category',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} danh mục sản phẩm lên BPM.",
                        )
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ batch danh mục sản phẩm: %s", str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ product.category (create): %s", str(e))

        return records

    def write(self, vals):
        """
        Đồng bộ danh mục sản phẩm sang b2b khi cập nhật."""
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals)
        result = super().write(vals)

        if not self.env.context.get('th_sync') and any(field in vals for field in self._TH_SYNC_FIELDS) and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")

                for record in self:
                    if not record.th_uuid:
                        _logger.warning("Danh mục sản phẩm %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/product_categories/{record.th_uuid}"
                    data = self._th_build_product_category_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'update_product_category', headers,
                                       success_msg=f"Danh mục sản phẩm '{record.name}' đã cập nhật trên BPM.")
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ danh mục sản phẩm %s: %s", record.name, str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ product.category (write): %s", str(e))

        return result

    def unlink(self):
        """Đồng bộ xóa danh mục sản phẩm sang b2b khi xóa."""
        if not self._th_is_realtime_mode():
            return super().unlink()

        categ_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type="bpm")

            for th_uuid, name in categ_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/product_categories/{th_uuid}",
                        {},
                        'delete_product_category',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa danh mục sản phẩm %s trên BPM: %s", name, str(e))

        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa product.category: %s", str(e))

        return result
    
