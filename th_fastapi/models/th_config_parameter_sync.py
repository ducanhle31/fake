# -*- coding: utf-8 -*-
import logging
import time
from odoo import api, models, fields
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThOriginSync(models.Model):
    _name = "th.origin"
    _inherit = ["th.origin", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/origin'
    _TH_CRON_BUILDER = '_th_build_origin_payload'
    _TH_SYNC_API_TYPE = 'b2b'
    
    _TH_SYNC_FIELDS = [
        'name', 'th_code', 'th_description', 'color', 'active', 'th_api_state', 'is_vstep', 'th_module_ids'
    ]

    # Trạng thái đồng bộ dữ liệu Sam -> B2B
    th_state_sync = fields.Selection([
        ('synced', 'Đã đồng bộ'),
        ('to_sync', 'Cần đồng bộ'),
        ('sync_fail', 'Lỗi đồng bộ')
    ], string="Trạng thái đồng bộ", default='to_sync', copy=False)

    def _th_build_origin_payload(self, rec):
        """Xây dựng payload cho xuất xứ khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_code": rec.th_code or None,
                "th_description": rec.th_description or None,
                "color": rec.color,
                "active": rec.active,
                "th_api_state": rec.th_api_state,
                "is_vstep": rec.is_vstep,
                "th_module_names": rec.th_module_ids.mapped('name') if rec.th_module_ids else [],
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload origin: {str(e)}", {}, '_th_build_origin_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThOriginSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/origin"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning('th.origin id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    payload_list.append(self._th_build_origin_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST',url,payload_list,'create_origin',headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} xuất xứ lên B2B.",
                        )
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ batch xuất xứ: %s', str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ batch xuất xứ lên B2B: {str(e)}',
                            payload_list,
                            'create_origin',
                            th_method='POST',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ origin (create): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ origin (create): {str(e)}',
                    {},
                    'create_origin',
                    th_method='POST',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        _logger.warning('th.origin id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/origin/{record.th_uuid}"
                    data = self._th_build_origin_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_origin', headers,
                                       success_msg=f"Xuất xứ '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ xuất xứ %s: %s', record.name, str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ xuất xứ {record.name} lên B2B: {str(e)}',
                            data,
                            'write_origin',
                            th_method='PUT',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ origin (write): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ origin (write): {str(e)}',
                    {},
                    'write_origin',
                    th_method='PUT',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return result

    def unlink(self):
        origin_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in origin_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/origin/{th_uuid}"
                    self._th_call_api("DELETE",url,{},"delete_origin",headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    _logger.warning('Không thể xóa xuất xứ %s trên B2B: %s', name, str(e))
                    self._th_log_api(
                        'warning',
                        f'Không thể xóa xuất xứ {name} trên B2B: {str(e)}',
                        {'th_uuid': th_uuid},
                        'delete_origin',
                        th_method='DELETE',
                        th_url=url,
                        th_system_source='Sambala',
                        th_system_target='B2B',
                        th_time_response=total_time,
                        th_error_details=str(e)
                    )

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            _logger.error('Lỗi đồng bộ xóa origin: %s', str(e))
            self._th_log_api(
                'error',
                f'Lỗi đồng bộ xóa origin: {str(e)}',
                {'origins': origin_data},
                'delete_origin',
                th_method='DELETE',
                th_system_source='Sambala',
                th_system_target='B2B',
                th_time_response=total_time,
                th_error_details=str(e)
            )

        return result

    def _th_cron_sync_origin(self):
        """Cron job để đồng bộ xuất xứ sang B2B (th_state_sync != 'synced')"""
        unsynced_records = self.search([('th_state_sync', '!=', 'synced')], limit=100)
        if not unsynced_records:
            return

        try:
            th_api, headers = self._th_get_api_config('b2b')
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/origin"

            for rec in unsynced_records:
                data = self._th_build_origin_payload(rec)
                if not data:
                    continue

                try:
                    self._th_call_api('POST', url, data, 'cron_sync_th_origin', headers)
                    rec.with_context(th_sync=True).write({'th_state_sync': 'synced'})
                except Exception as e:
                    _logger.error("Lỗi đồng bộ origin ID %s: %s", rec.id, str(e))
                    rec.with_context(th_sync=True).write({'th_state_sync': 'sync_fail'})

        except Exception as e:
            _logger.error("Lỗi cron job đồng bộ trường học: %s", str(e))

class ThOwnershipUnitSync(models.Model):
    _name = "th.ownership.unit"
    _inherit = ["th.ownership.unit", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/ownership_unit'
    _TH_CRON_BUILDER = '_th_build_ownership_unit_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_code', 'th_description', 'color', 'active', 'th_is_sync', 'th_type'
    ]

    # Trạng thái đồng bộ dữ liệu Sam -> B2B
    th_state_sync = fields.Selection([
        ('synced', 'Đã đồng bộ'),
        ('to_sync', 'Cần đồng bộ'),
        ('sync_fail', 'Lỗi đồng bộ')
    ], string="Trạng thái đồng bộ", default='to_sync', copy=False)

    def _th_build_ownership_unit_payload(self, rec):
        """Xây dựng payload cho đơn vị sở hữu khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_code": rec.th_code or None,
                "th_description": rec.th_description or None,
                "color": rec.color,
                "active": rec.active,
                "th_is_sync": rec.th_is_sync,
                "th_type": rec.th_type or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload ownership.unit: {str(e)}", {}, '_th_build_ownership_unit_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThOwnershipUnitSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/ownership_unit"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning('th.ownership.unit id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    payload_list.append(self._th_build_ownership_unit_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST',url,payload_list,'create_ownership_unit',headers,success_msg=f"Đã đồng bộ {len(payload_list)} đơn vị sở hữu lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ batch đơn vị sở hữu: %s', str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ batch đơn vị sở hữu lên B2B: {str(e)}',
                            payload_list,
                            'create_ownership_unit',
                            th_method='POST',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ ownership.unit (create): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ ownership.unit (create): {str(e)}',
                    {},
                    'create_ownership_unit',
                    th_method='POST',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        _logger.warning('th.ownership.unit id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/ownership_unit/{record.th_uuid}"
                    data = self._th_build_ownership_unit_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_ownership_unit', headers,
                                       success_msg=f"Đơn vị sở hữu '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ đơn vị sở hữu %s: %s', record.name, str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ đơn vị sở hữu {record.name} lên B2B: {str(e)}',
                            data,
                            'write_ownership_unit',
                            th_method='PUT',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ ownership.unit (write): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ ownership.unit (write): {str(e)}',
                    {},
                    'write_ownership_unit',
                    th_method='PUT',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return result

    def unlink(self):
        unit_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in unit_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/ownership_unit/{th_uuid}"
                    self._th_call_api("DELETE",url,{},"delete_ownership_unit",headers,
                    )
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    _logger.warning('Không thể xóa đơn vị sở hữu %s trên B2B: %s', name, str(e))
                    self._th_log_api(
                        'warning',
                        f'Không thể xóa đơn vị sở hữu {name} trên B2B: {str(e)}',
                        {'th_uuid': th_uuid},
                        'delete_ownership_unit',
                        th_method='DELETE',
                        th_url=url,
                        th_system_source='Sambala',
                        th_system_target='B2B',
                        th_time_response=total_time,
                        th_error_details=str(e)
                    )

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            _logger.error('Lỗi đồng bộ xóa ownership.unit: %s', str(e))
            self._th_log_api(
                'error',
                f'Lỗi đồng bộ xóa ownership.unit: {str(e)}',
                {'units': unit_data},
                'delete_ownership_unit',
                th_method='DELETE',
                th_system_source='Sambala',
                th_system_target='B2B',
                th_time_response=total_time,
                th_error_details=str(e)
            )

        return result

    def _th_cron_sync_ownership_unit(self):
        """Cron job để đồng bộ đơn vị sở hữu sang B2B (th_state_sync != 'synced')"""
        unsynced_records = self.search([('th_state_sync', '!=', 'synced')], limit=100)
        if not unsynced_records:
            return

        try:
            th_api, headers = self._th_get_api_config('b2b')
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/ownership_unit"

            for rec in unsynced_records:
                data = self._th_build_ownership_unit_payload(rec)
                if not data:
                    continue

                try:
                    self._th_call_api('POST', url, data, 'cron_sync_th_ownership_unit', headers)
                    rec.with_context(th_sync=True).write({'th_state_sync': 'synced'})
                except Exception as e:
                    _logger.error("Lỗi đồng bộ ownership_unit ID %s: %s", rec.id, str(e))
                    rec.with_context(th_sync=True).write({'th_state_sync': 'sync_fail'})

        except Exception as e:
            _logger.error("Lỗi cron job đồng bộ trường học: %s", str(e))

class ThInfoChannelSync(models.Model):
    _name = "th.info.channel"
    _inherit = ["th.info.channel", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/info_channel'
    _TH_CRON_BUILDER = '_th_build_info_channel_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_description', 'active'
    ]

    def _th_build_info_channel_payload(self, rec):
        """Xây dựng payload cho kênh thông tin khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
                "active": rec.active,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload info.channel: {str(e)}", {}, '_th_build_info_channel_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThInfoChannelSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/info_channel"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        _logger.warning('th.info.channel id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    payload_list.append(self._th_build_info_channel_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST',url,payload_list,'create_info_channel',headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} kênh thông tin lên B2B.",
                        )
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ batch kênh thông tin: %s', str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ batch kênh thông tin lên B2B: {str(e)}',
                            payload_list,
                            'create_info_channel',
                            th_method='POST',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ info.channel (create): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ info.channel (create): {str(e)}',
                    {},
                    'create_info_channel',
                    th_method='POST',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        _logger.warning('th.info.channel id=%s không có th_uuid, bỏ qua đồng bộ', record.id)
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/info_channel/{record.th_uuid}"
                    data = self._th_build_info_channel_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_info_channel', headers,
                                       success_msg=f"Kênh thông tin '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        _logger.warning('Không thể đồng bộ kênh thông tin %s: %s', record.name, str(e))
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ kênh thông tin {record.name} lên B2B: {str(e)}',
                            data,
                            'write_info_channel',
                            th_method='PUT',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                _logger.error('Lỗi đồng bộ info.channel (write): %s', str(e))
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ info.channel (write): {str(e)}',
                    {},
                    'write_info_channel',
                    th_method='PUT',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return result

    def unlink(self):
        channel_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in channel_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/info_channel/{th_uuid}"
                    self._th_call_api("DELETE",url,{},"delete_info_channel",headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    _logger.warning('Không thể xóa kênh thông tin %s trên B2B: %s', name, str(e))
                    self._th_log_api(
                        'warning',
                        f'Không thể xóa kênh thông tin {name} trên B2B: {str(e)}',
                        {'th_uuid': th_uuid},
                        'delete_info_channel',
                        th_method='DELETE',
                        th_url=url,
                        th_system_source='Sambala',
                        th_system_target='B2B',
                        th_time_response=total_time,
                        th_error_details=str(e)
                    )

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            _logger.error('Lỗi đồng bộ xóa info.channel: %s', str(e))
            self._th_log_api(
                'error',
                f'Lỗi đồng bộ xóa info.channel: {str(e)}',
                {'channels': channel_data},
                'delete_info_channel',
                th_method='DELETE',
                th_system_source='Sambala',
                th_system_target='B2B',
                th_time_response=total_time,
                th_error_details=str(e)
            )

        return result

#_____________________________________________________th major_____________________________________________________#

class ThMajorSync(models.Model):
    _name = "th.major"
    _inherit = ["th.major", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/major'
    _TH_CRON_BUILDER = '_th_build_major_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_description', 'th_major_code_aum'
    ]

    def _th_build_major_payload(self, rec):
        """
        Xây dựng payload cho ngành học
        """
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
                "th_major_code_aum": rec.th_major_code_aum or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload major: {str(e)}", {}, '_th_build_major_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThMajorSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/major"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_major_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST', url, payload_list, 'create_major', headers, success_msg=f"Đã đồng bộ {len(payload_list)} ngành học lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ batch ngành học lên B2B: {str(e)}', payload_list, 'create_major', th_method='POST', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ major (create): {str(e)}', {}, 'create_major', th_method='POST', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/major/{record.th_uuid}"
                    data = self._th_build_major_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_major', headers, success_msg=f"Ngành học '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ ngành học {record.name} lên B2B: {str(e)}', data, 'write_major', th_method='PUT', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ major (write): {str(e)}', {}, 'write_major', th_method='PUT', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result

    def unlink(self):
        major_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in major_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/major/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_major", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api('warning', f'Không thể xóa ngành học {name} trên B2B: {str(e)}', {'th_uuid': th_uuid}, 'delete_major', th_method='DELETE', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api('error', f'Lỗi đồng bộ xóa major: {str(e)}', {'majors': major_data}, 'delete_major', th_method='DELETE', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result


#_____________________________________________________th graduation system_____________________________________________________#


class ThGraduationSystemSync(models.Model):
    _name = "th.graduation.system"
    _inherit = ["th.graduation.system", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/graduation_system'
    _TH_CRON_BUILDER = '_th_build_graduation_system_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_description'
    ]

    def _th_build_graduation_system_payload(self, rec):
        """Xây dựng payload cho hệ tốt nghiệp khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload graduation.system: {str(e)}", {}, '_th_build_graduation_system_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThGraduationSystemSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/graduation_system"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_graduation_system_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST', url, payload_list, 'create_graduation_system', headers, success_msg=f"Đã đồng bộ {len(payload_list)} hệ tốt nghiệp lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ batch hệ tốt nghiệp lên B2B: {str(e)}', payload_list, 'create_graduation_system', th_method='POST', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ graduation.system (create): {str(e)}', {}, 'create_graduation_system', th_method='POST', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/graduation_system/{record.th_uuid}"
                    data = self._th_build_graduation_system_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_graduation_system', headers, success_msg=f"Hệ tốt nghiệp '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ hệ tốt nghiệp {record.name} lên B2B: {str(e)}', data, 'write_graduation_system', th_method='PUT', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ graduation.system (write): {str(e)}', {}, 'write_graduation_system', th_method='PUT', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result

    def unlink(self):
        system_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in system_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/graduation_system/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_graduation_system", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api('warning', f'Không thể xóa hệ tốt nghiệp {name} trên B2B: {str(e)}', {'th_uuid': th_uuid}, 'delete_graduation_system', th_method='DELETE', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api('error', f'Lỗi đồng bộ xóa graduation.system: {str(e)}', {'systems': system_data}, 'delete_graduation_system', th_method='DELETE', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result


#_____________________________________________________th admissions region_____________________________________________________#


class ThAdmissionsRegionSync(models.Model):
    _name = "th.admissions.region"
    _inherit = ["th.admissions.region", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/admissions_region'
    _TH_CRON_BUILDER = '_th_build_admissions_region_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_description'
    ]

    def _th_build_admissions_region_payload(self, rec):
        """
        Xây dựng payload cho vùng tuyển sinh khi đồng bộ lên B2B
        """
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload admissions.region: {str(e)}", {}, '_th_build_admissions_region_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThAdmissionsRegionSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_region"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_admissions_region_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST', url, payload_list, 'create_admissions_region', headers, success_msg=f"Đã đồng bộ {len(payload_list)} vùng TS lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ batch vùng TS lên B2B: {str(e)}', payload_list, 'create_admissions_region', th_method='POST', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ admissions.region (create): {str(e)}', {}, 'create_admissions_region', th_method='POST', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_region/{record.th_uuid}"
                    data = self._th_build_admissions_region_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_admissions_region', headers, success_msg=f"Vùng TS '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ vùng TS {record.name} lên B2B: {str(e)}', data, 'write_admissions_region', th_method='PUT', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ admissions.region (write): {str(e)}', {}, 'write_admissions_region', th_method='PUT', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result

    def unlink(self):
        region_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in region_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_region/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_admissions_region", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api('warning', f'Không thể xóa vùng TS {name} trên B2B: {str(e)}', {'th_uuid': th_uuid}, 'delete_admissions_region', th_method='DELETE', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api('error', f'Lỗi đồng bộ xóa admissions.region: {str(e)}', {'regions': region_data}, 'delete_admissions_region', th_method='DELETE', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result


#_____________________________________________________th admissions station_____________________________________________________#


class ThAdmissionsStationSync(models.Model):
    _name = "th.admissions.station"
    _inherit = ["th.admissions.station", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/admissions_station'
    _TH_CRON_BUILDER = '_th_build_admissions_station_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_name', 'th_description'
    ]

    def _th_build_admissions_station_payload(self, rec):
        """Xây dựng payload cho trạm tuyển sinh khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_name": rec.th_name or None,
                "th_description": rec.th_description or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload admissions.station: {str(e)}", {}, '_th_build_admissions_station_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThAdmissionsStationSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_station"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_admissions_station_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST', url, payload_list, 'create_admissions_station', headers, success_msg=f"Đã đồng bộ {len(payload_list)} trạm TS lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ batch trạm TS lên B2B: {str(e)}', payload_list, 'create_admissions_station', th_method='POST', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ admissions.station (create): {str(e)}', {}, 'create_admissions_station', th_method='POST', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_station/{record.th_uuid}"
                    data = self._th_build_admissions_station_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_admissions_station', headers, success_msg=f"Trạm TS '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ trạm TS {record.name} lên B2B: {str(e)}', data, 'write_admissions_station', th_method='PUT', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ admissions.station (write): {str(e)}', {}, 'write_admissions_station', th_method='PUT', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result

    def unlink(self):
        station_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in station_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/admissions_station/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_admissions_station", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api('warning', f'Không thể xóa trạm TS {name} trên B2B: {str(e)}', {'th_uuid': th_uuid}, 'delete_admissions_station', th_method='DELETE', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api('error', f'Lỗi đồng bộ xóa admissions.station: {str(e)}', {'stations': station_data}, 'delete_admissions_station', th_method='DELETE', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result


#___________________________________________ Endpoints th.source group___________________________________________

class THSourceGroupSync(models.Model):
    _name = "th.source.group"
    _inherit = ["th.source.group", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/source_group'
    _TH_CRON_BUILDER = '_th_build_source_group_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'th_description'
    ]

    def _th_build_source_group_payload(self, rec):
        """Xây dựng payload cho nhóm nguồn khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "th_description": rec.th_description or None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload source.group: {str(e)}", {}, '_th_build_source_group_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(THSourceGroupSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/source_group"
                payload_list = []
                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_source_group_payload(record))

                if payload_list:
                    try:
                        self._th_call_api('POST', url, payload_list, 'create_source_group', headers, success_msg=f"Đã đồng bộ {len(payload_list)} nhóm nguồn lên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ batch nhóm nguồn lên B2B: {str(e)}', payload_list, 'create_source_group', th_method='POST', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ source.group (create): {str(e)}', {}, 'create_source_group', th_method='POST', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/source_group/{record.th_uuid}"
                    data = self._th_build_source_group_payload(record)
                    try:
                        self._th_call_api('PUT', url, data, 'write_source_group', headers, success_msg=f"Nhóm nguồn '{record.name}' đã cập nhật trên B2B.")
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api('warning', f'Không thể đồng bộ nhóm nguồn {record.name} lên B2B: {str(e)}', data, 'write_source_group', th_method='PUT', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api('error', f'Lỗi đồng bộ source.group (write): {str(e)}', {}, 'write_source_group', th_method='PUT', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result

    def unlink(self):
        group_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in group_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/source_group/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_source_group", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api('warning', f'Không thể xóa nhóm nguồn {name} trên B2B: {str(e)}', {'th_uuid': th_uuid}, 'delete_source_group', th_method='DELETE', th_url=url, th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api('error', f'Lỗi đồng bộ xóa source.group: {str(e)}', {'groups': group_data}, 'delete_source_group', th_method='DELETE', th_system_source='Sambala', th_system_target='B2B', th_time_response=total_time, th_error_details=str(e))

        return result


class ThUserSync(models.Model):
    _name = "res.users"
    _inherit = ["res.users", "th.b2b.cron.sync.mixin"]
    
    _TH_CRON_ENDPOINT = '/api/user_b2b'
    _TH_CRON_BUILDER = '_th_build_user_payload'
    _TH_SYNC_API_TYPE = 'b2b'

    _TH_SYNC_FIELDS = [
        'name', 'login', 'active'
    ]

    def _th_build_user_payload(self, rec):
        """Xây dựng payload cho user khi đồng bộ lên B2B"""
        try:
            return {
                "th_uuid": rec.th_uuid or None,
                "name": rec.name or None,
                "login": rec.login or None,
                "th_is_user_sam": True,
                "active": rec.active if rec.active is not None else True,
            }
        except Exception as e:
            self._th_log_api(
                'error',
                f"Lỗi xây dựng payload user: {str(e)}",
                {},
                '_th_build_user_payload'
            )
            raise

    @api.model_create_multi
    def create(self, vals_list):
        records = super(ThUserSync, self).create(vals_list)

        if not self.env.context.get("th_sync"):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/user_b2b"
                payload_list = []

                for record in records:
                    if not record.th_uuid:
                        continue
                    payload_list.append(self._th_build_user_payload(record))

                if payload_list:
                    try:
                        self._th_call_api(
                            'POST',
                            url,
                            payload_list,
                            'create_user',
                            headers,
                            success_msg=f"Đã đồng bộ {len(payload_list)} người dùng lên B2B."
                        )
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ batch người dùng lên B2B: {str(e)}',
                            payload_list,
                            'create_user',
                            th_method='POST',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )
            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ user (create): {str(e)}',
                    {},
                    'create_user',
                    th_method='POST',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return records

    def write(self, vals):
        result = super().write(vals)

        if not self.env.context.get("th_sync") and any(field in vals for field in self._TH_SYNC_FIELDS):
            time_start = time.perf_counter()
            try:
                th_api, headers = self._th_get_api_config('b2b')

                for record in self:
                    if not record.th_uuid:
                        continue
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/user_b2b/{record.th_uuid}"
                    data = self._th_build_user_payload(record)
                    try:
                        self._th_call_api(
                            'PUT',
                            url,
                            data,
                            'write_user',
                            headers,
                            success_msg=f"Người dùng '{record.name}' đã cập nhật trên B2B."
                        )
                    except UserError as e:
                        time_end = time.perf_counter()
                        total_time = round((time_end - time_start) * 1000, 2)
                        self._th_log_api(
                            'warning',
                            f'Không thể đồng bộ người dùng {record.name} lên B2B: {str(e)}',
                            data,
                            'write_user',
                            th_method='PUT',
                            th_url=url,
                            th_system_source='Sambala',
                            th_system_target='B2B',
                            th_time_response=total_time,
                            th_error_details=str(e)
                        )

            except Exception as e:
                time_end = time.perf_counter()
                total_time = round((time_end - time_start) * 1000, 2)
                self._th_log_api(
                    'error',
                    f'Lỗi đồng bộ user (write): {str(e)}',
                    {},
                    'write_user',
                    th_method='PUT',
                    th_system_source='Sambala',
                    th_system_target='B2B',
                    th_time_response=total_time,
                    th_error_details=str(e)
                )

        return result

    def unlink(self):
        user_data = [(rec.th_uuid, rec.name) for rec in self if rec.th_uuid]
        result = super().unlink()

        time_start = time.perf_counter()
        try:
            th_api, headers = self._th_get_api_config('b2b')

            for th_uuid, name in user_data:
                try:
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/user_b2b/{th_uuid}"
                    self._th_call_api("DELETE", url, {}, "delete_user", headers)
                except UserError as e:
                    time_end = time.perf_counter()
                    total_time = round((time_end - time_start) * 1000, 2)
                    self._th_log_api(
                        'warning',
                        f'Không thể xóa người dùng {name} trên B2B: {str(e)}',
                        {'th_uuid': th_uuid},
                        'delete_user',
                        th_method='DELETE',
                        th_url=url,
                        th_system_source='Sambala',
                        th_system_target='B2B',
                        th_time_response=total_time,
                        th_error_details=str(e)
                    )

        except Exception as e:
            time_end = time.perf_counter()
            total_time = round((time_end - time_start) * 1000, 2)
            self._th_log_api(
                'error',
                f'Lỗi đồng bộ xóa user: {str(e)}',
                {'users': user_data},
                'delete_user',
                th_method='DELETE',
                th_system_source='Sambala',
                th_system_target='B2B',
                th_time_response=total_time,
                th_error_details=str(e)
            )

        return result
    