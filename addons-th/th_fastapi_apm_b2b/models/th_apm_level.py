import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThApmLevelB2B(models.Model):
    _name = 'th.apm.level'
    _inherit = ['th.apm.level', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/levels'
    _TH_CRON_BUILDER = '_th_build_level_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'th_sequence', 'th_last_status', 'th_first_status', 'th_description', 'th_vstep_status', 'th_can_create_order', 'th_origin_ids'
    ]


    def _th_build_level_payload(self, rec):
        try:
            return {
                'name': rec.name or None,
                'th_sequence': rec.th_sequence if rec.th_sequence is not None else 1,
                'th_last_status': rec.th_last_status,
                'th_first_status': rec.th_first_status,
                'th_description': rec.th_description or None,
                'th_vstep_status': rec.th_vstep_status,
                'th_can_create_order': rec.th_can_create_order,
                'th_origin_ids': rec.th_origin_ids.mapped('th_uuid') if rec.th_origin_ids else [],
                'th_uuid': rec.th_uuid or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload level: {str(e)}", {}, '_th_build_level_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/levels"

                payload_list = [self._th_build_level_payload(record) for record in records]
                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_level',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} level lên B2B.",
                        )
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ batch level: %s", str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ level (create): %s", str(e))

        return records

    def write(self, vals):
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals)
        result = super().write(vals)

        if not self.env.context.get('th_sync') and any(field in vals for field in self._TH_SYNC_FIELDS) and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")

                for record in self:
                    if not record.th_uuid:
                        _logger.warning("Level %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/levels/{record.th_uuid}"
                    data = self._th_build_level_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'update_level', headers,
                                       success_msg=f"Level '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ level %s: %s", record.name, str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ level (write): %s", str(e))

        return result

    def unlink(self):
        if not self._th_is_realtime_mode():
            return super().unlink()

        level_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type="bpm")

            for th_uuid, name in level_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/levels/{th_uuid}",
                        {},
                        'delete_level',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa level %s trên B2B: %s", name, str(e))

        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa level: %s", str(e))

        return result