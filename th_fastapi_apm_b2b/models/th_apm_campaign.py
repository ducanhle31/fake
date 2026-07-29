import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThApmCampaignB2B(models.Model):
    _name = 'th.apm.campaign'
    _inherit = ['th.apm.campaign', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/campaigns'
    _TH_CRON_BUILDER = '_th_build_campaign_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'state', 'th_origin_id', 'is_campaign_auto'
    ]


    def _th_build_campaign_payload(self, rec):
        try:
            return {
                'name': rec.name or None,
                'state': rec.state or None,
                'th_uuid': rec.th_uuid or None,
                'th_origin_id': rec.th_origin_id.th_uuid if rec.th_origin_id else None,
                'is_campaign_auto': rec.is_campaign_auto if hasattr(rec, 'is_campaign_auto') else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload campaign: {str(e)}", {}, '_th_build_campaign_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThApmCampaignB2B, self.with_context(th_sync=True)).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/campaigns"

                payload_list = [self._th_build_campaign_payload(record) for record in records]
                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_campaign',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} chiến dịch lên B2B.",
                        )
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ batch chiến dịch: %s", str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ chiến dịch (create): %s", str(e))

        return records

    def write(self, vals):
        """Override write để đồng bộ chiến dịch lên B2B sau khi cập nhật"""
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals)
        result = super().write(vals)

        if not self.env.context.get('th_sync') and any(field in vals for field in self._TH_SYNC_FIELDS) and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bpm")

                for record in self:
                    if not record.th_uuid:
                        _logger.warning("Chiến dịch %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/campaigns/{record.th_uuid}"
                    data = self._th_build_campaign_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'update_campaign', headers,
                                       success_msg=f"Chiến dịch '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        _logger.warning("Không thể đồng bộ chiến dịch %s: %s", record.name, str(e))

            except Exception as e:
                _logger.error("Lỗi đồng bộ chiến dịch (write): %s", str(e))

        return result

    def unlink(self):
        if not self._th_is_realtime_mode():
            return super().unlink()

        campaign_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type="bpm")

            for th_uuid, name in campaign_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/campaigns/{th_uuid}",
                        {},
                        'delete_campaign',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa chiến dịch %s trên B2B: %s", name, str(e))

        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa chiến dịch: %s", str(e))

        return result
