# -*- coding: utf-8 -*-
import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

def th_filter_valid_uuids(records):
        return [th_uuid for th_uuid in records.mapped('th_uuid') if th_uuid]

class ThStatusCategorySync(models.Model):
    _name = "th.status.category"
    _inherit = ["th.status.category", "th.b2b.cron.sync.mixin"]
    _description = "Đồng bộ nhóm trạng thái sang B2B"

    _TH_CRON_ENDPOINT = '/api/status_category'
    _TH_CRON_BUILDER = '_th_build_status_category_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    def _th_build_status_category_payload(self, rec):
        """Xây dựng payload cho nhóm trạng thái khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
                "th_type": rec.th_type or None,
                "active": rec.active,
                "th_categ_after_sale": rec.th_categ_after_sale,
                "th_crm_level_ids": th_filter_valid_uuids(rec.th_crm_level_ids) if rec.th_crm_level_ids else [],
                "th_apm_level_ids": th_filter_valid_uuids(rec.th_apm_level_category) if rec.th_apm_level_category else [],
                "th_status_detail_ids": th_filter_valid_uuids(rec.th_status_detail_ids) if rec.th_status_detail_ids else [],
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload status.category: {str(e)}", {}, '_th_build_status_category_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        if not self.env.context.get("th_sync"):
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/status_category"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning('th.status.category id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    payload_list.append(self._th_build_status_category_payload(record))

                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_status_category',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} nhóm trạng thái lên B2B.",
                        )
                    except UserError as e:
                        _logger.warning('Không thể đồng bộ batch nhóm trạng thái: %s', str(e))
            except Exception as e:
                _logger.error('Lỗi đồng bộ status.category (create): %s', str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync"):
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        _logger.warning('th.status.category id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/status_category/{record.th_uuid}"
                    data = self._th_build_status_category_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_status_category', headers,
                                       success_msg=f"Nhóm trạng thái '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        _logger.warning('Không thể đồng bộ nhóm trạng thái %s: %s', record.name, str(e))

            except Exception as e:
                _logger.error('Lỗi đồng bộ status.category (write): %s', str(e))

        return result

    def unlink(self):
        category_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in category_data:
                try:
                    self._th_call_api(
                        "DELETE",
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/status_category/{th_uuid}",
                        {},
                        "delete_status_category",
                        headers,
                    )
                except UserError as e:
                    _logger.warning('Không thể xóa nhóm trạng thái %s trên B2B: %s', name, str(e))

        except Exception as e:
            _logger.error('Lỗi đồng bộ xóa status.category: %s', str(e))

        return result


class ThStatusDetailSync(models.Model):
    _name = "th.status.detail"
    _inherit = ["th.status.detail", "th.b2b.cron.sync.mixin"]
    _description = "Đồng bộ trạng thái chi tiết sang B2B"

    _TH_CRON_ENDPOINT = '/api/status_detail'
    _TH_CRON_BUILDER = '_th_build_status_detail_payload'
    _TH_SYNC_API_TYPE = 'b2b'
    
    def _th_build_status_detail_payload(self, rec):
        """
        Xây dựng payload cho trạng thái chi tiết khi đồng bộ lên B2B
        """
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "sequence": rec.sequence,
                "th_description": rec.th_description or None,
                "th_uuid_category": (
                    rec.th_status_category_id.th_uuid
                    if rec.th_status_category_id and rec.th_status_category_id.th_uuid
                    else None
                ),
                "move_into_warehouse": rec.move_into_warehouse,
                "th_can_be_lead": rec.th_can_be_lead,
                "th_domain_level": rec.th_domain_level or None,
                "th_is_new_stage_lead": rec.th_is_new_stage_lead,
                "th_crm_level_ids": th_filter_valid_uuids(rec.th_crm_level_ids) if rec.th_crm_level_ids else [],
                "th_apm_level_ids": th_filter_valid_uuids(rec.th_apm_level_ids) if rec.th_apm_level_ids else [],            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload status.detail: {str(e)}", {}, '_th_build_status_detail_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThStatusDetailSync, self.with_context(th_sync=True)).create(vals_list)

        if not self.env.context.get("th_sync"):
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/status_detail"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning('th.status.detail id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    payload_list.append(self._th_build_status_detail_payload(record))

                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_status_detail',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} trạng thái chi tiết lên B2B.",
                        )
                    except UserError as e:
                        _logger.warning('Không thể đồng bộ batch trạng thái chi tiết: %s', str(e))
            except Exception as e:
                _logger.error('Lỗi đồng bộ status.detail (create): %s', str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync"):
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        _logger.warning('th.status.detail id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/status_detail/{record.th_uuid}"
                    data = self._th_build_status_detail_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_status_detail', headers,
                                       success_msg=f"Trạng thái chi tiết '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        _logger.warning('Không thể đồng bộ trạng thái chi tiết %s: %s', record.name, str(e))

            except Exception as e:
                _logger.error('Lỗi đồng bộ status.detail (write): %s', str(e))

        return result

    def unlink(self):
        detail_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in detail_data:
                try:
                    self._th_call_api(
                        "DELETE",
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/status_detail/{th_uuid}",
                        {},
                        "delete_status_detail",
                        headers,
                    )
                except UserError as e:
                    _logger.warning('Không thể xóa trạng thái chi tiết %s trên B2B: %s', name, str(e))

        except Exception as e:
            _logger.error('Lỗi đồng bộ xóa status.detail: %s', str(e))

        return result
    
