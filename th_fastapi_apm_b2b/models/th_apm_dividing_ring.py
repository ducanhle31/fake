import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThApmDividingRingSync(models.Model):
    _name = 'th.apm.dividing.ring'
    _inherit = ['th.apm.dividing.ring', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/dividing_rings'
    _TH_CRON_BUILDER = '_th_build_dividing_ring_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'th_is_partner_dividing', 'th_is_opportunity_dividing', 'th_origin_id', 'th_user_ids'
    ]

    def _th_build_dividing_ring_payload(self, rec):
        """Xây dựng payload vòng chia APM để đồng bộ sang BPM"""
        try:
            return {
                'th_uuid': rec.th_uuid or None,
                'name': rec.name or None,
                'th_user_ids': rec.th_user_ids.mapped('th_uuid') if rec.th_user_ids else [],
                'th_is_partner_dividing': rec.th_is_partner_dividing,
                'th_is_opportunity_dividing': rec.th_is_opportunity_dividing,
                'th_origin_id': rec.th_origin_id.th_uuid if rec.th_origin_id else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload dividing.ring: {str(e)}", {}, '_th_build_dividing_ring_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThApmDividingRingSync, self).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings"

                payload_list = []
                for record in records:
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
                            success_msg=f"Đã đồng bộ {len(payload_list)} vòng chia lên BPM.",
                        )
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ batch vòng chia: %s", str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ dividing.ring (create): %s", str(e))

        return records

    def write(self, vals):
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals)
        result = super().write(vals)

        if not self.env.context.get('th_sync') and any(field in vals for field in self._TH_SYNC_FIELDS) and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")

                for record in self:
                    if not record.th_uuid:
                        _logger.warning("Vòng chia %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings/{record.th_uuid}"
                    data = self._th_build_dividing_ring_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'update_dividing_ring', headers,
                                       success_msg=f"Vòng chia '{record.name}' đã cập nhật trên BPM.")
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ vòng chia %s: %s", record.name, str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ dividing.ring (write): %s", str(e))

        return result

    def unlink(self):
        if not self._th_is_realtime_mode():
            return super().unlink()

        ring_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type="bpm")

            for th_uuid, name in ring_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/dividing_rings/{th_uuid}",
                        {},
                        'delete_dividing_ring',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa vòng chia %s trên BPM: %s", name, str(e))

        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa dividing.ring: %s", str(e))

        return result
    