# -*- coding: utf-8 -*-
from typing import Callable, List, Optional

import logging
import time

from fastapi import HTTPException
from odoo.exceptions import UserError

from ..schemas import ResponseEndpoint

_logger = logging.getLogger(__name__)


class ThSyncRouterMixin:
    """Mixin xử lý đồng bộ cấu hình và ghi log endpoint theo chuẩn mới."""

    def _th_duration_ms(self, start_time: float) -> float:
        """Tính tổng thời gian xử lý từ thời điểm bắt đầu đến hiện tại (ms)."""
        return round((time.perf_counter() - start_time) * 1000, 2)

    def _th_log_api(self, fastapi, data: object, state: str, total_time_ms: float, model_name: str, function_name: str = None,
                    description: str = None, method: str = None, endpoint_path: str = None, status_code: int = None, prepare_time_ms: float = None,
                    request_time_ms: float = None, processing_time_ms: float = None, response_size: int = None, error_details: str = None,
                    response_data: object = None, system_source: str = 'B2B', system_target: str = 'Sambala',
    ):
        """
        Ghi log các hoạt động đồng bộ API B2B.
        
        Args:
            state (str): Trạng thái log - 'success', 'error', 'warning'. Bắt buộc.
            description (str): Mô tả chi tiết về thao tác. Bắt buộc.
            data (dict/list): Dữ liệu đầu vào (payload gửi đi). Bắt buộc.
            function_name (str): Tên hàm gọi API. Bắt buộc.
            status_code (int, optional): HTTP status code từ response. Mặc định None.
            th_time_response (float, optional): Tổng thời gian response (ms). Mặc định None.
            th_method (str, optional): HTTP method (POST, PUT, DELETE, GET, CRON). Mặc định None.
            th_url (str, optional): URL API đầy đủ được gọi. Mặc định None.
            th_system_source (str, optional): Hệ thống gửi yêu cầu (ví dụ: 'Sambala'). Mặc định None.
            th_system_target (str, optional): Hệ thống nhận yêu cầu (ví dụ: 'B2B'). Mặc định None.
            th_prepare_time (float, optional): Thời gian chuẩn bị payload (ms). Mặc định None.
            th_request_time (float, optional): Thời gian gửi/nhận HTTP request (ms). Mặc định None.
            th_processing_time (float, optional): Thời gian xử lý tại đích (ms). Mặc định None.
            th_response_size (int, optional): Kích thước response (bytes). Mặc định None.
            th_error_details (str, optional): Chi tiết lỗi nếu có. Mặc định None.
            th_response_data (str, optional): Dữ liệu response trả về. Mặc định None.
            th_total_time (float, optional): Tổng thời gian end-to-end (ms). Mặc định None.
            
        """
        log_data = {
            'state': state,
            'th_model': model_name,
            'th_description': description,
            'th_input_data': str(data),
            'th_function_call': function_name,
            'th_endpoint': function_name,
            'th_method': method,
            'th_system_source': system_source,
            'th_system_target': system_target,
            'th_url': endpoint_path,
            'th_prepare_time': prepare_time_ms,
            'th_request_time': request_time_ms,
            'th_processing_time': processing_time_ms,
            'th_total_time': total_time_ms,
            'th_response_size': response_size,
            'th_error_details': error_details,
            'th_response_data': str(response_data) if response_data is not None else None,
        }

        if status_code:
            log_data['th_description'] = f"{description} (Status: {status_code})"

        try:
            fastapi.env['th.log.api'].create(log_data)
        except Exception as e:
            _logger.error(f"Lỗi ghi log API: {e}")

    def _th_check_auth(self, fastapi):
        """Kiểm tra xác thực, raise 401 nếu không hợp lệ."""
        if not fastapi:
            raise HTTPException(
                status_code=401,
                detail={"status": "error", "message": "Xác thực không thành công", "error_code": "401"},
            )

    def _th_execute_create_items(
        self,
        fastapi,
        items: list,
        model_name: str,
        entity_label: str,
        start_time: float,
        endpoint_path: str,
        build_vals_fn: Optional[Callable] = None,
    ) -> List[ResponseEndpoint]:
        """Tạo mới danh sách bản ghi đồng bộ từ dữ liệu API."""
        results: List[ResponseEndpoint] = []
        function_name = f"th_sync_{model_name.replace('.', '_')}"

        for item in items:
            values = item.model_dump(exclude_none=True, exclude_unset=True)
            th_uuid = values.get('th_uuid')
            warning_message = ""

            try:
                with fastapi.env.cr.savepoint():
                    vals = values.copy()
                    if build_vals_fn:
                        vals = build_vals_fn(vals, fastapi.env)
                        if 'th_warning_message' in vals:
                            warning_message = vals.pop('th_warning_message')
                    if th_uuid:
                        # Kiểm tra bản ghi đã tồn tại theo th_uuid để tránh tạo trùng
                        # khi request bị gọi lại (retry mạng, queue job lặp...).
                        existing_record = False
                        if 'th_uuid' in fastapi.env[model_name]._fields:
                            existing_record = fastapi.env[model_name].sudo().search(
                                [('th_uuid', '=', th_uuid)], limit=1
                            )

                        if existing_record:
                            existing_record.with_context(th_sync=True).sudo().write(vals)
                            total_time_ms = self._th_duration_ms(start_time)
                            self._th_log_api(
                                fastapi,
                                values,
                                'success',
                                total_time_ms,
                                model_name,
                                function_name,
                                f"Cập nhật {entity_label} do đã tồn tại bản ghi (th_uuid={th_uuid}) thành công" + (f", {warning_message}" if warning_message else ""),
                                method='POST',
                                endpoint_path=endpoint_path,
                                status_code=200,
                                processing_time_ms=total_time_ms,
                            )
                            results.append(ResponseEndpoint(
                                status='success',
                                message=f"Cập nhật {entity_label} thành công",
                                data={
                                    'id': existing_record.id,
                                    'processing_time': total_time_ms,
                                },
                            ))
                            continue

                        new_rec = (
                            fastapi.env[model_name]
                            .with_context(th_sync=True)
                            .create(vals)
                        )
                        total_time_ms = self._th_duration_ms(start_time)
                        self._th_log_api(
                            fastapi,
                            values,
                            'success',
                            total_time_ms,
                            model_name,
                            function_name,
                            f"Tạo mới {entity_label} th_uuid={th_uuid} thành công" + (f", {warning_message}" if warning_message else ""),
                            method='POST',
                            endpoint_path=endpoint_path,
                            status_code=200,
                            processing_time_ms=total_time_ms,
                        )
                        results.append(ResponseEndpoint(
                            status='success',
                            message=f"Tạo mới {entity_label} thành công",
                            data={
                                'id': new_rec.id,
                                'processing_time': total_time_ms,
                            },
                        ))
                    else:
                        total_time_ms = self._th_duration_ms(start_time)
                        self._th_log_api(
                            fastapi,
                            values,
                            'error',
                            total_time_ms,
                            model_name,
                            function_name,
                            "Thiếu th_uuid, không thể xác định bản ghi",
                            method='POST',
                            endpoint_path=endpoint_path,
                            status_code=400,
                            error_details='Thiếu th_uuid trong payload',
                        )
                        results.append(ResponseEndpoint(
                            status='error',
                            message="Thiếu th_uuid, không thể xác định bản ghi",
                            error_code='400',
                        ))

            except UserError as e:
                total_time_ms = self._th_duration_ms(start_time)
                self._th_log_api(
                    fastapi,
                    values,
                    'error',
                    total_time_ms,
                    model_name,
                    function_name,
                    str(e),
                    method='POST',
                    endpoint_path=endpoint_path,
                    status_code=400,
                    error_details=str(e),
                )
                results.append(ResponseEndpoint(status='error', message=str(e), error_code='400'))

            except Exception as e:
                total_time_ms = self._th_duration_ms(start_time)
                _logger.error("Lỗi tạo mới %s th_uuid=%s: %s", entity_label, th_uuid, str(e))
                self._th_log_api(
                    fastapi,
                    values,
                    'error',
                    total_time_ms,
                    model_name,
                    function_name,
                    f"Lỗi hệ thống: {str(e)}",
                    method='POST',
                    endpoint_path=endpoint_path,
                    status_code=500,
                    error_details=str(e),
                )
                results.append(ResponseEndpoint(
                    status='error', message=f"Lỗi hệ thống: {str(e)}", error_code='500',
                ))

        return results

    def _th_execute_update(
        self,
        fastapi,
        th_uuid: str,
        values: dict,
        model_name: str,
        function_name: str,
        entity_label: str,
        start_time: float,
        endpoint_path: str,
        build_vals_fn: Optional[Callable] = None,
    ) -> ResponseEndpoint:
        """Cập nhật một bản ghi theo th_uuid cho luồng đồng bộ."""
        try:
            vals = values.copy()
            warning_message = ""
            if build_vals_fn:
                vals = build_vals_fn(vals, fastapi.env)
                if 'th_warning_message' in vals:
                    warning_message = vals.pop('th_warning_message')
            existing = fastapi.env[model_name].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail={
                        "status": "error",
                        "message": f"Không tìm thấy {entity_label} với th_uuid: {th_uuid}",
                        "error_code": "404",
                    },
                )
            existing.with_context(th_sync=True).sudo().write(vals)
            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi,
                values,
                'success',
                total_time_ms,
                model_name,
                function_name,
                f"Cập nhật {entity_label} th_uuid={th_uuid} thành công" + (f", {warning_message}" if warning_message else ""),
                method='PUT',
                endpoint_path=endpoint_path,
                status_code=200,
                processing_time_ms=total_time_ms,
            )
            return ResponseEndpoint(
                status='success',
                message=f"Cập nhật {entity_label} thành công",
                data={
                    'id': existing.id,
                    'processing_time': total_time_ms,
                },
            )

        except HTTPException:
            raise

        except UserError as e:
            fastapi.env.cr.rollback()
            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi,
                values,
                'error',
                total_time_ms,
                model_name,
                function_name,
                str(e),
                method='PUT',
                endpoint_path=endpoint_path,
                status_code=400,
                error_details=str(e),
            )
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": str(e), "error_code": "400"},
            )

        except Exception as e:
            fastapi.env.cr.rollback()
            total_time_ms = self._th_duration_ms(start_time)
            _logger.error("Lỗi cập nhật %s th_uuid=%s: %s", entity_label, th_uuid, str(e))
            self._th_log_api(
                fastapi,
                values,
                'error',
                total_time_ms,
                model_name,
                function_name,
                f"Lỗi hệ thống: {str(e)}",
                method='PUT',
                endpoint_path=endpoint_path,
                status_code=500,
                error_details=str(e),
            )
            raise HTTPException(
                status_code=500,
                detail={"status": "error", "message": f"Lỗi hệ thống: {str(e)}", "error_code": "500"},
            )

    def _th_execute_delete(
        self,
        fastapi,
        th_uuid: str,
        model_name: str,
        function_name: str,
        entity_label: str,
        start_time: float,
        endpoint_path: str,
    ) -> ResponseEndpoint:
        """Xóa một bản ghi theo th_uuid cho luồng đồng bộ."""
        try:
            existing = fastapi.env[model_name].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail={
                        "status": "error",
                        "message": f"Không tìm thấy {entity_label} với th_uuid: {th_uuid}",
                        "error_code": "404",
                    },
                )
            record_name = existing.name
            existing.with_context(th_sync=True).sudo().unlink()
            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi,
                {'th_uuid': th_uuid},
                'success',
                total_time_ms,
                model_name,
                function_name,
                f"Xóa {entity_label} th_uuid={th_uuid} thành công",
                method='DELETE',
                endpoint_path=endpoint_path,
                status_code=200,
                processing_time_ms=total_time_ms,
            )
            return ResponseEndpoint(
                status='success',
                message=f"Xóa {entity_label} '{record_name}' thành công",
                data={
                    'th_uuid': th_uuid,
                    'processing_time': total_time_ms,
                },
            )

        except HTTPException:
            raise

        except UserError as e:
            fastapi.env.cr.rollback()
            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi,
                {'th_uuid': th_uuid},
                'error',
                total_time_ms,
                model_name,
                function_name,
                str(e),
                method='DELETE',
                endpoint_path=endpoint_path,
                status_code=400,
                error_details=str(e),
            )
            raise HTTPException(
                status_code=400,
                detail={"status": "error", "message": str(e), "error_code": "400"},
            )

        except Exception as e:
            fastapi.env.cr.rollback()
            total_time_ms = self._th_duration_ms(start_time)
            _logger.error("Lỗi xóa %s th_uuid=%s: %s", entity_label, th_uuid, str(e))
            self._th_log_api(
                fastapi,
                {'th_uuid': th_uuid},
                'error',
                total_time_ms,
                model_name,
                function_name,
                f"Lỗi hệ thống: {str(e)}",
                method='DELETE',
                endpoint_path=endpoint_path,
                status_code=500,
                error_details=str(e),
            )
            raise HTTPException(
                status_code=500,
                detail={"status": "error", "message": f"Lỗi hệ thống: {str(e)}", "error_code": "500"},
            )
