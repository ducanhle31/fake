import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThDividingRingSync(models.Model):
    _name = 'th.dividing.ring'
    _inherit = ['th.dividing.ring', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/dividing_rings'
    _TH_CRON_BUILDER = '_th_build_dividing_ring_payload'
    _TH_SYNC_API_TYPE = 'bcm'
    _TH_REALTIME_SYNC_FIELDS = {
        'th_uuid',
        'name',
        'th_is_partner_dividing',
        'th_is_css_dividing',
        'th_is_crm_lead_dividing',
        'th_origin_id',
    }

    def _th_build_dividing_ring_payload(self, rec):
        """Xây dựng payload vòng chia để đồng bộ sang B2B"""
        try:
            return {
                'th_uuid': rec.th_uuid or None,
                'name': rec.name or None,
                # 'th_user_ids': rec.th_user_ids.mapped('th_uuid') if rec.th_user_ids else [],
                'th_is_partner_dividing': rec.th_is_partner_dividing,
                'th_is_css_dividing': rec.th_is_css_dividing,
                'th_is_crm_lead_dividing': rec.th_is_crm_lead_dividing,
                'th_origin_id': rec.th_origin_id.th_uuid if rec.th_origin_id else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload dividing.ring: {str(e)}", {}, '_th_build_dividing_ring_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThDividingRingSync, self).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bcm")
            except UserError as e:
                if str(e):
                    _logger.warning("Không thể đồng bộ batch vòng chia: %s", str(e))
                return records
            except Exception as e:
                _logger.error("Lỗi lấy cấu hình API dividing.ring (create): %s", str(e))
                return records
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings"

            payload_list = []
            # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa tạo bản ghi
            for record in records.sudo():
                if not record.th_uuid:
                    _logger.warning("Vòng chia %s không có th_uuid, bỏ qua đồng bộ", record.name)
                    continue
                payload_list.append(self._th_build_dividing_ring_payload(record))

            if payload_list:
                try:
                    self._th_call_api(
                        'POST',
                        url,
                        payload_list,
                        'create_dividing_ring',
                        headers,
                        success_msg=f"Đã đồng bộ {len(payload_list)} vòng chia lên B2B.",
                    )
                except UserError as e:
                    _logger.warning("Không thể đồng bộ batch vòng chia: %s", str(e))
                except Exception as e:
                    _logger.error("Lỗi đồng bộ dividing.ring (create): %s", str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        # th_flag chỉ lưu vị trí người tiếp theo trong vòng chia. Mỗi lần chia
        # cơ hội đều cập nhật trường này nhưng payload B2B không sử dụng nó.
        if not set(vals) & self._TH_REALTIME_SYNC_FIELDS:
            return result

        if self.env.context.get('th_sync') or not self._th_is_realtime_mode():
            return result

        try:
            th_api, headers = self._th_get_api_config(th_type="bcm")
        except UserError as e:
            if str(e):
                _logger.warning("Không thể đồng bộ vòng chia %s: %s", self.mapped('name'), str(e))
            return result
        except Exception as e:
            _logger.error("Lỗi lấy cấu hình API dividing.ring (write): %s", str(e))
            return result

        for record in self:
            if not record.th_uuid:
                _logger.warning("Vòng chia %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue

            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings/{record.th_uuid}"
            # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa cập nhật bản ghi
            data = self._th_build_dividing_ring_payload(record.sudo())
            try:
                self._th_call_api('PUT', url, data, 'update_dividing_ring', headers,
                               success_msg=f"Vòng chia '{record.name}' đã được cập nhật sang B2B.")
            except UserError as e:
                _logger.warning("Không thể đồng bộ vòng chia %s: %s", record.name, str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ dividing.ring (write): %s", str(e))

        return result

    def unlink(self):
        ring_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bcm")
            except UserError as e:
                if str(e):
                    _logger.warning("Không thể xóa vòng chia trên B2B: %s", str(e))
                return result
            except Exception as e:
                _logger.error("Lỗi lấy cấu hình API dividing.ring (unlink): %s", str(e))
                return result

            for th_uuid, ring_name in ring_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings/{th_uuid}",
                        {},
                        'delete_dividing_ring',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa vòng chia %s trên B2B: %s", ring_name, str(e))
                except Exception as e:
                    _logger.error("Lỗi đồng bộ xóa dividing.ring: %s", str(e))

        return result
