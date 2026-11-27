# -*- coding: utf-8 -*-
import logging
import requests
from odoo import api, fields, models
from odoo.exceptions import ValidationError, UserError
import time

_logger = logging.getLogger(__name__)


class CRMStage(models.Model):
    _name = 'crm.stage'
    _inherit = ['crm.stage', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/crm_stages'
    _TH_CRON_BUILDER = '_th_build_payload'
    _TH_SYNC_API_TYPE = 'bcm'

    def _th_build_payload(self, rec):
        """
        Xây dựng dict dữ liệu gửi lên B2B theo schema của bcm_router.
        """
        try:
            return {
                'name': rec.name or None,
                'th_type': rec.th_type or None,
                'th_uuid': rec.th_uuid or None,
                'th_required_fill': rec.th_required_fill if rec.th_required_fill is not None else None,
                'is_won': rec.is_won if rec.is_won is not None else None,
                'th_auto': rec.th_auto if rec.th_auto is not None else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload mối quan hệ: {str(e)}", {}, '_th_build_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        """ Override create để đồng bộ bảng mối quan hệ CRM. """
        records = super().create(vals_list)

        if self.env.context.get('th_sync') or not self._th_is_realtime_mode():
            return records

        try:
            th_api, headers = self._th_get_api_config(th_type="bcm")
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/crm_stages"

            payloads = []
            # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa tạo bản ghi
            for rec in records.sudo():
                if not rec.th_uuid:
                    _logger.warning("Mối quan hệ %s không có th_uuid, bỏ qua đồng bộ", rec.name)
                    continue
                payloads.append(self._th_build_payload(rec))

            if payloads:
                try:
                    self._th_call_api('POST', url, payloads, 'create_crm_stage', headers, success_msg=f"Đã đồng bộ {len(payloads)} mối quan hệ CRM lên B2B.",
                                      )
                except UserError as e:
                    _logger.warning(
                        "Không thể đồng bộ mối quan hệ CRM: %s",
                        str(e)
                    )

        except Exception as e:
            _logger.error(
                "Lỗi đồng bộ mối quan hệ CRM (create): %s",
                str(e)
            )
        return records

    def write(self, vals):
        """ Override write để đồng bộ bảng mối quan hệ CRM. """
        res = super().write(vals)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bcm")

                # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa cập nhật bản ghi
                for rec in self.sudo():
                    if not rec.th_uuid:
                        _logger.warning("Mối quan hệ %s không có th_uuid, bỏ qua đồng bộ", rec.name)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/crm_stages/{rec.th_uuid}"
                    payloads = self._th_build_payload(rec)

                    try:
                        self._th_call_api('PUT', url, payloads, 'update_crm_stage', headers, success_msg=f"Đã đồng bộ cập nhật {len(payloads)} mối quan hệ CRM lên B2B.")
                    except UserError as e:
                        _logger.warning(
                            "Không thể đồng bộ cập nhật mối quan hệ CRM: %s",
                            str(e)
                        )

            except Exception as e:
                _logger.error(
                    "Lỗi đồng bộ mối quan hệ CRM (write): %s",
                    str(e)
                )
        return res

    def unlink(self):
        """ Override unlink để đồng bộ xóa bảng mối quan hệ CRM. """
        stage_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        if self.env.context.get('th_sync') or not self._th_is_realtime_mode():
            return result

        try:
            th_api, headers = self._th_get_api_config(th_type="bcm")

            for th_uuid, name in stage_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/crm_stages/{th_uuid}",
                        {},
                        'delete_crm_stage',
                        headers,
                    )
                except UserError as e:
                    _logger.warning(
                        "Không thể đồng bộ xóa mối quan hệ CRM: %s",
                        str(e)
                    )

        except Exception as e:
            _logger.error(
                "Lỗi đồng bộ mối quan hệ CRM (unlink): %s",
                str(e)
            )
        return result
