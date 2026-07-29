import logging
import json
import requests
import time

from odoo import api, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ThB2BSyncMixin(models.AbstractModel):
    """
    Mixin giao tiếp API B2B.

    Trách nhiệm duy nhất: Cung cấp khả năng gọi HTTP API sang hệ thống B2B
    cho bất kỳ model nào kế thừa.
    Cung cấp:
    - _th_get_api_config()      — lấy cấu hình API server
    - _th_call_api()            — gọi API, xử lý response, ghi log, tự động retry
    - _th_log_api()             — ghi log hoạt động API
    - _send_notification()      — gửi thông báo realtime cho user
    - _th_is_realtime_mode()    — kiểm tra chế độ realtime
    - th_cron_global_retry_failed_sync() — cron entry point xử lý outbox toàn hệ thống

    Khi _th_call_api() thất bại, tự động tạo th.b2b.sync.outbox để retry.
    """
    _name = 'th.b2b.sync.mixin'
    _description = 'Mixin đồng bộ dữ liệu sang hệ thống B2B'

    def _th_is_realtime_mode(self):
        """Kiểm tra chế độ đồng bộ

        True  → gọi API trực tiếp (_th_call_api) khi create/write/unlink ở model hoặc đẩy vào outbox (_th_push_to_outbox)
        False → không làm gì ở model, chỉ dùng cho cron batch sync

        th_sync context → luôn False (cron batch không bị chặn)

        Chỉ check th.b2b.realtime.mode.all — bật lên = realtime cho tất cả model.
        """
        if self.env.context.get('th_sync'):
            return False

        cr = self.env.cr
        cache_key = '_th_realtime_mode_b2b_all'
        if not hasattr(cr, cache_key):
            param_sudo = self.env['ir.config_parameter'].sudo()
            all_mode = param_sudo.get_param('th.b2b.realtime.mode.all')
            setattr(cr, cache_key, bool(all_mode and all_mode not in ('0', 'False', 'false')))

        return getattr(cr, cache_key)

    def _th_get_api_timeout(self):
        """Lấy thời gian timeout kết nối API cấu hình từ hệ thống (sử dụng cache trên cursor)."""
        cr = self.env.cr
        cache_key = '_th_api_timeout_b2b'
        if not hasattr(cr, cache_key):
            try:
                param_sudo = self.env['ir.config_parameter'].sudo()
                config_timeout = param_sudo.get_param('th.b2b.time.out')
                timeout_val = int(config_timeout) if config_timeout else 10
            except Exception:
                timeout_val = 10
            setattr(cr, cache_key, timeout_val)

        return getattr(cr, cache_key)

    _TH_GLOBAL_RETRY_BATCH_SIZE = 100
    _TH_GLOBAL_RETRY_MAX_RECORDS_PER_CRON = 1000
    _TH_GLOBAL_RETRY_MAX_BATCHES_PER_CRON = 10


    def _th_log_api(self, state, description, input_data, function_name,
                 status_code=None, th_time_response=None, th_method=None,
                 th_url=None, th_system_source="Sambala", th_system_target="B2B",
                 th_prepare_time=None, th_request_time=None, th_processing_time=None,
                 th_response_size=None, th_error_details=None, th_response_data=None,
                 th_total_time=None):
        """
        Ghi log các hoạt động đồng bộ API B2B.

        Args:
            state (str): Trạng thái log — 'success', 'error', 'warning'. Bắt buộc.
            description (str): Mô tả chi tiết về thao tác. Bắt buộc.
            input_data (dict/list): Dữ liệu đầu vào (payload gửi đi). Bắt buộc.
            function_name (str): Tên hàm gọi API. Bắt buộc.
            status_code (int, optional): HTTP status code từ response.
            th_time_response (float, optional): Tổng thời gian response (ms).
            th_method (str, optional): HTTP method (POST, PUT, DELETE, GET, CRON).
            th_url (str, optional): URL API đầy đủ được gọi.
            th_system_source (str, optional): Hệ thống gửi yêu cầu (VD: 'Sambala').
            th_system_target (str, optional): Hệ thống nhận yêu cầu (VD: 'B2B').
            th_prepare_time (float, optional): Thời gian chuẩn bị payload (ms).
            th_request_time (float, optional): Thời gian gửi/nhận HTTP request (ms).
            th_processing_time (float, optional): Thời gian xử lý tại đích (ms).
            th_response_size (int, optional): Kích thước response (bytes).
            th_error_details (str, optional): Chi tiết lỗi nếu có.
            th_response_data (str, optional): Dữ liệu response trả về.
            th_total_time (float, optional): Tổng thời gian end-to-end (ms).
        """
        try:
            log_data = {
                'state': state,
                'th_model': self._name,
                'th_description': description,
                'th_input_data': str(input_data),
                'th_function_call': function_name,
                'is_log_fast_api': True,
                'th_time_response': th_time_response,
                'th_total_time': th_total_time if th_total_time is not None else th_time_response,
                'th_endpoint': function_name,
            }

            # Thêm các trường tùy chọn nếu được cung cấp
            if status_code:
                log_data['th_description'] = f"{description} (Status: {status_code})"
            if th_method:
                log_data['th_method'] = th_method
            if th_url:
                log_data['th_url'] = th_url
            if th_system_source:
                log_data['th_system_source'] = th_system_source
            if th_system_target:
                log_data['th_system_target'] = th_system_target
            if th_prepare_time is not None:
                log_data['th_prepare_time'] = th_prepare_time
            if th_request_time is not None:
                log_data['th_request_time'] = th_request_time
            if th_processing_time is not None:
                log_data['th_processing_time'] = th_processing_time
            if th_response_size is not None:
                log_data['th_response_size'] = th_response_size
            if th_error_details:
                log_data['th_error_details'] = th_error_details
            if th_response_data:
                log_data['th_response_data'] = th_response_data

            self.env['th.log.api'].create(log_data)
        except Exception as e:
            _logger.error("Lỗi ghi log API [%s]: %s", self._name, str(e))

    def _send_notification(self, title, message, warning=False):
        """Gửi thông báo realtime cho user hiện tại qua bus."""
        notification_type = 'warning' if warning else 'success'
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            'simple_notification',
            {
                'type': notification_type,
                'title': title,
                'message': message,
                'sticky': warning,
            }
        )


    def _th_get_api_config(self, th_type):
        """Lấy cấu hình API server đang deploy theo loại.
        """
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', th_type)],
            limit=1,
            order='id desc',
        )
        if not th_api:
            msg = "Không tìm thấy cấu hình API server B2B đang hoạt động."
            _logger.warning(msg)
            self._th_log_api('error', msg, {}, '_th_get_api_config')
        headers = {
            'api-key': th_api.th_api_key or '',
            'Content-Type': 'application/json',
        }
        return th_api, headers


    def _th_prepare_payload(self, method, data):
        """Chuẩn hóa payload theo từng HTTP method để tránh sai kiểu dữ liệu."""
        if method == 'POST':
            if data is None:
                return []
            return data if isinstance(data, list) else [data]

        if method in ('PUT', 'PATCH'):
            if isinstance(data, list):
                raise ValidationError("Payload cho PUT/PATCH phải là object, không phải list.")
            return data or {}

        if method == 'DELETE':
            return data or {}

        return data

    def _th_extract_processing_time_ms(self, response_data):
        """Lấy processing_time từ response API và trả về ms."""
        if isinstance(response_data, dict):
            data = response_data.get('data') if isinstance(response_data.get('data'), dict) else {}
            try:
                processing_time = data.get('processing_time')
                return round(float(processing_time), 2) if processing_time not in (None, False, '') else None
            except (TypeError, ValueError):
                return None

        if isinstance(response_data, list):
            processing_times = []
            for item in response_data:
                if not isinstance(item, dict):
                    continue
                data = item.get('data') if isinstance(item.get('data'), dict) else {}
                try:
                    processing_time = data.get('processing_time')
                    if processing_time not in (None, False, ''):
                        processing_times.append(round(float(processing_time), 2))
                except (TypeError, ValueError):
                    continue

            if processing_times:
                return round(sum(processing_times), 2)

        return None

    def _th_call_api(self, method, url, data, function_name, headers,
                  timeout=None, success_msg=None):
        """
        Gọi API B2B và xử lý response với đầy đủ tracking thời gian.

        Khi thành công: ghi log + gửi notification.
        Khi thất bại: ghi log + tự động đẩy outbox để retry (trừ khi đang replay).

        Args:
            method (str): HTTP method (POST, PUT, DELETE)
            url (str): URL API đầy đủ
            data (dict/list): Dữ liệu payload
            function_name (str): Tên hàm gọi (dùng cho log)
            headers (dict): HTTP headers
            timeout (int): Timeout kết nối (giây)
            success_msg (str): Thông báo thành công tùy chỉnh
        """
        th_time_start_overall = time.perf_counter()
        response = None
        payload = None

        if timeout is None:
            timeout = self._th_get_api_timeout()

        # Chuẩn bị thông tin cho outbox trước khi gọi API
        # (cần resolve records + api_type từ data/context trước khi request)
        th_outbox_records, th_outbox_payload, th_outbox_api_type = (
            self._th_resolve_outbox_context(method, url, data)
        )

        try:
            th_time_prepare_start = time.perf_counter()
            payload = self._th_prepare_payload(method, data)
            th_time_prepare_end = time.perf_counter()
            th_prepare_time = round((th_time_prepare_end - th_time_prepare_start) * 1000, 2)

            th_time_request_start = time.perf_counter()
            if method in ('POST', 'PUT', 'PATCH', 'DELETE'):
                response = requests.request(method, url, json=payload, headers=headers, timeout=timeout)
            else:
                raise ValueError(f"HTTP method không hợp lệ: {method}")

            response.raise_for_status()
            th_time_request_end = time.perf_counter()
            th_request_time = round((th_time_request_end - th_time_request_start) * 1000, 2)

            th_response_size = len(response.content) if response.content else 0

            try:
                response_data = response.json()
                th_response_data_str = str(response_data)[:2000]
            except ValueError:
                raise ValidationError(f"Response không phải JSON hợp lệ: {response.text}")

            th_processing_time = self._th_extract_processing_time_ms(response_data)

            th_time_end_overall = time.perf_counter()
            th_total_time = round((th_time_end_overall - th_time_start_overall) * 1000, 2)

            # Xử lý response dạng LIST (batch)
            if isinstance(response_data, list):
                failed = [item for item in response_data if item.get('status') != 'success']
                if not failed:
                    msg = success_msg or "Đồng bộ dữ liệu sang B2B thành công."
                    self._th_log_api(
                        'success', msg, payload, function_name,
                        status_code=response.status_code,
                        th_method=method, th_url=url,
                        th_prepare_time=th_prepare_time, th_request_time=th_request_time,
                        th_processing_time=th_processing_time, th_response_size=th_response_size,
                        th_response_data=th_response_data_str, th_total_time=th_total_time,
                    )
                    self._send_notification("Đồng bộ thành công", msg, warning=False)
                else:
                    error_msg = f"Một số bản ghi đồng bộ thất bại: {[f.get('response') for f in failed]}"
                    self._th_log_api(
                        'error', error_msg, payload, function_name,
                        status_code=response.status_code,
                        th_method=method, th_url=url,
                        th_prepare_time=th_prepare_time, th_request_time=th_request_time,
                        th_processing_time=th_processing_time, th_response_size=th_response_size,
                        th_error_details=str(failed), th_response_data=th_response_data_str,
                        th_total_time=th_total_time,
                    )
                return response_data

            # Xử lý response dạng DICT
            if response_data.get('status') == 'success':
                msg = success_msg or "Thao tác trên B2B thành công."
                self._th_log_api(
                    'success', msg, payload, function_name,
                    status_code=response.status_code,
                    th_method=method, th_url=url,
                    th_prepare_time=th_prepare_time, th_request_time=th_request_time,
                    th_processing_time=th_processing_time, th_response_size=th_response_size,
                    th_response_data=th_response_data_str, th_total_time=th_total_time,
                )
                self._send_notification("Đồng bộ thành công", msg, warning=False)
            else:
                error_msg = f"Lỗi từ API: {response_data.get('message', 'Không rõ lỗi')}"
                self._th_log_api(
                    'error', error_msg, payload, function_name,
                    status_code=response.status_code,
                    th_method=method, th_url=url,
                    th_prepare_time=th_prepare_time, th_request_time=th_request_time,
                    th_processing_time=th_processing_time, th_response_size=th_response_size,
                    th_error_details=response_data.get('message'),
                    th_response_data=th_response_data_str, th_total_time=th_total_time,
                )

            return response_data

        except requests.exceptions.Timeout:
            msg = "Timeout khi kết nối đến B2B. Vui lòng thử lại."
            th_total_time = round((time.perf_counter() - th_time_start_overall) * 1000, 2)
            self._th_log_api(
                'error', msg, payload or data, function_name,
                status_code=408,
                th_method=method, th_url=url,
                th_error_details=f'Request timeout after {timeout}s',
                th_total_time=th_total_time,
            )
            self._th_auto_enqueue_outbox(
                th_outbox_records, msg, method, url, th_outbox_payload, th_outbox_api_type,
            )

        except requests.exceptions.HTTPError as e:
            status_code = response.status_code if response else 500
            response_text = ""
            if response is not None:
                try:
                    response_text = (response.text or "")[:2000]
                except Exception:
                    response_text = ""

            error_msg = f"Lỗi HTTP {status_code}: {str(e)}"
            if response_text:
                error_msg = f"{error_msg} | Response: {response_text}"
            th_total_time = round((time.perf_counter() - th_time_start_overall) * 1000, 2)
            th_response_size = len(response.content) if response and response.content else 0
            self._th_log_api(
                'error', error_msg, payload or data, function_name,
                status_code=status_code,
                th_method=method, th_url=url,
                th_response_size=th_response_size,
                th_error_details=error_msg, th_total_time=th_total_time,
                th_response_data=response_text or None,
            )
            self._th_auto_enqueue_outbox(
                th_outbox_records, error_msg, method, url, th_outbox_payload, th_outbox_api_type,
            )

        except requests.RequestException as e:
            msg = f"Lỗi kết nối API B2B: {str(e)}"
            th_total_time = round((time.perf_counter() - th_time_start_overall) * 1000, 2)
            self._th_log_api(
                'error', msg, payload or data, function_name,
                th_method=method, th_url=url,
                th_error_details=str(e), th_total_time=th_total_time,
            )
            self._th_auto_enqueue_outbox(
                th_outbox_records, msg, method, url, th_outbox_payload, th_outbox_api_type,
            )

    def _th_queue_job_call_api(self, method, url, data, function_name, headers, success_msg=None, update_fields_map=None, payload_builder=None, timeout=None):
        """Phương thức chạy ngầm qua queue_job để gọi API và cập nhật trường từ response trả về.
        
        Args:
            method: Phương thức HTTP (GET, POST, PUT, DELETE)
            url: URL đích
            data: Dữ liệu gửi kèm (sẽ được build bởi payload_builder nếu được cung cấp)
            function_name: Tên hàm/đối tượng của việc gọi API (ghi vào log)
            headers: Headers gửi kèm
            success_msg: Thông báo khi thành công
            update_fields_map: Ánh xạ trường để cập nhật từ response
            payload_builder: Tên phương thức để build payload (nếu cần build động)
            timeout: Timeout kết nối (giây)
        """
        
        actual_data = data
        if payload_builder and hasattr(self, payload_builder):
            if len(self) == 1:
                actual_data = getattr(self, payload_builder)(self)
            else:
                actual_data = []
                for record in self:
                    actual_data.append(getattr(record, payload_builder)(record))

        response_data = self._th_call_api(
            method=method,
            url=url,
            data=actual_data,
            function_name=function_name,
            headers=headers,
            timeout=timeout,
            success_msg=success_msg
        )
        
        # Nếu có bản đồ ánh xạ và API trả về thành công, cập nhật trường
        if response_data and update_fields_map:
            # Dùng context th_sync=True để tránh kích hoạt ngược lại các sự kiện đồng bộ tuần hoàn
            self.with_context(th_sync=True)._th_update_fields_from_response(response_data, update_fields_map)
            
        return response_data

    def _th_update_fields_from_response(self, response_data, update_fields_map):
        """ Cập nhật các trường của recordset dựa trên response trả về từ API và ánh xạ.
        
        Args:
            response_data: Dữ liệu response từ API
            update_fields_map: Ánh xạ trường để cập nhật từ response
        """
        if not self or not response_data or not update_fields_map:
            return

        def get_value_by_path(data, path):
            # Lấy giá trị từ dict lồng nhau theo đường dẫn dấu chấm (ví dụ: 'data.id')
            keys = path.split('.')
            val = data
            for key in keys:
                if isinstance(val, dict):
                    val = val.get(key)
                else:
                    return None
            return val

        # Trường hợp recordset chỉ chứa 1 bản ghi
        if len(self) == 1:
            vals = {}
            for field, path in update_fields_map.items():
                if field not in self._fields:
                    continue
                if callable(path):
                    val = path(response_data)
                else:
                    val = get_value_by_path(response_data, path)
                if val is not None:
                    vals[field] = val
            if vals:
                self.write(vals)
        else:
            # Trường hợp recordset chứa nhiều bản ghi (batch)
            results = []
            if isinstance(response_data, list):
                results = response_data
            elif isinstance(response_data, dict):
                data_val = response_data.get('data')
                if isinstance(data_val, list):
                    results = data_val

            if not results:
                return

            # Nhóm kết quả theo th_uuid để lookup khớp nhanh
            results_by_uuid = {}
            for res in results:
                if not isinstance(res, dict):
                    continue
                uuid = res.get('th_uuid')
                if not uuid and isinstance(res.get('data'), dict):
                    uuid = res['data'].get('th_uuid')
                if uuid:
                    results_by_uuid[uuid] = res

            for record in self:
                if not record.th_uuid or record.th_uuid not in results_by_uuid:
                    continue
                res_item = results_by_uuid[record.th_uuid]
                vals = {}
                for field, path in update_fields_map.items():
                    if field not in record._fields:
                        continue
                    if callable(path):
                        val = path(res_item)
                    else:
                        val = get_value_by_path(res_item, path)
                    if val is not None:
                        vals[field] = val
                if vals:
                    record.write(vals)

    def _th_resolve_outbox_context(self, method, url, data):
        """Chuẩn bị thông tin cần thiết cho outbox trước khi gọi API.
        Trả về (records, payload, api_type) để truyền vào _th_auto_enqueue_outbox() khi API thất bại.
        """
        # Resolve records: ưu tiên self nếu có, fallback tìm theo th_uuid trong data
        records = self.exists()
        th_outbox_payload = data
        th_outbox_api_type = getattr(self, '_TH_SYNC_API_TYPE', None) or False

        if not records:
            # Tìm records từ th_uuid trong payload
            items = data if isinstance(data, list) else ([data] if data else [])
            uuids = [
                item['th_uuid'] for item in items
                if isinstance(item, dict) and item.get('th_uuid')
            ]
            if uuids and 'th_uuid' in self._fields:
                records = self.search([('th_uuid', 'in', list(set(uuids)))])

        # Với DELETE: bổ sung th_uuid từ URL vào payload để outbox không mất thông tin
        if method == 'DELETE':
            outbox_model = self.env['th.b2b.sync.outbox']
            uuid_from_url = outbox_model._th_extract_uuid_from_delete_url(url)
            if uuid_from_url:
                if isinstance(data, dict):
                    th_outbox_payload = dict(data)
                    th_outbox_payload.setdefault('th_uuid', uuid_from_url)
                elif not data:
                    th_outbox_payload = {'th_uuid': uuid_from_url}

                if not records and 'th_uuid' in self._fields:
                    records = self.search([('th_uuid', '=', uuid_from_url)], limit=1)

        # Suy luận api_type từ payload nếu chưa có
        if not th_outbox_api_type:
            items_for_type = data if isinstance(data, list) else ([data] if data else [])
            for item in items_for_type:
                if not isinstance(item, dict):
                    continue
                th_outbox_api_type = item.get('api_type') or item.get('th_api_type')
                if th_outbox_api_type:
                    break

        return records, th_outbox_payload, th_outbox_api_type


    def _th_push_to_outbox(self, method, endpoint, payload, api_type=None, th_module=None):
        """Đẩy event vào outbox thay vì gọi API trực tiếp.

        Args:
            method (str): HTTP method (POST, PUT, DELETE)
            endpoint (str): Endpoint path (VD: '/api/students')
            payload: dict cho PUT/DELETE, list cho POST
            api_type (str): Loại API (mặc định lấy từ _TH_SYNC_API_TYPE)
            th_module (str): Tùy chọn, sẽ set field th_module trong outbox.
        """
        if self.env.context.get('th_sync'):
            return

        effective_api_type = api_type or getattr(self, '_TH_SYNC_API_TYPE', None)
        outbox = self.env['th.b2b.sync.outbox']
        operation = outbox._th_get_outbox_operation(method)

        # Lấy API config ngay tại mixin — self đã có sẵn _th_get_api_config()
        try:
            th_api, _headers = self._th_get_api_config(th_type=effective_api_type)
            base_url = f"{th_api.th_url_api.rstrip('/')}{th_api.th_api_root}"
        except Exception as e:
            _logger.error('[Outbox] Không thể lấy cấu hình API %s: %s', effective_api_type, str(e))
            return

        for rec in self:
            if not rec.th_uuid:
                _logger.warning('[Outbox] Bỏ qua %s ID=%s do thiếu th_uuid', rec._name, rec.id)
                continue

            # Xây dựng URL và payload theo method — thông tin đã có trực tiếp từ rec
            if operation == 'post':
                url = f"{base_url}{endpoint}"
                rec_payload = payload
            elif operation in ('put', 'patch'):
                url = f"{base_url}{endpoint}/{rec.th_uuid}"
                # PUT/PATCH: nếu payload là list thì lấy phần tử duy nhất hoặc match theo th_uuid
                if isinstance(payload, list):
                    rec_payload = next(
                        (item for item in payload
                         if isinstance(item, dict) and item.get('th_uuid') == rec.th_uuid),
                        payload[0] if len(payload) == 1 else {},
                    )
                else:
                    rec_payload = payload
            elif operation == 'delete':
                url = f"{base_url}{endpoint}/{rec.th_uuid}"
                rec_payload = payload or {}
            else:
                url = f"{base_url}{endpoint}"
                rec_payload = payload

            payload_str = json.dumps(rec_payload, ensure_ascii=False, default=str) if rec_payload else '{}'
            dedupe_key = f"{rec._name}:{rec.id}:{operation}:{url}"

            vals = {
                'th_source': 'realtime',
                'th_state': 'queued',
                'th_operation': operation,
                'model_name': rec._name,
                'res_id': rec.id,
                'th_uuid': rec.th_uuid,
                'th_endpoint': endpoint,
                'th_url': url,
                'api_type': effective_api_type,
                'payload_json': payload_str,
                'th_dedupe_key': dedupe_key,
            }
            if th_module:
                vals['th_module'] = th_module
                
            outbox.th_upsert_event(vals)

    def _th_auto_enqueue_outbox(self, records, error_message, method, url, data, api_type=None):
        """Tự động đẩy outbox event khi _th_call_api() thất bại."""
        # Chỉ return chặn nếu records bị trống VÀ method không phải DELETE
        if not records and method != 'DELETE':
            return
        # Bảo vệ: tránh vòng lặp vô hạn khi outbox worker đang replay
        if self.env.context.get('th_skip_outbox_enqueue'):
            return

        effective_api_type = api_type or getattr(self, '_TH_SYNC_API_TYPE', None)
        if not effective_api_type:
            _logger.warning('[Outbox] Thiếu api_type khi tự động đẩy vào outbox cho model %s. Mặc định dùng "bpm".', self._name)
            effective_api_type = 'bpm'
        
        # NOTE: Đối với DELETE, records có thể bị rỗng do unlink ở hệ thống.
        # Nhưng outbox cần biết được 'model_name' nên ta fallback records sang chính recordset hiện tại của mixin (có chứa _name object model).
        pass_records = records if records is not None and len(records) > 0 else self.browse()
        
        self.env['th.b2b.sync.outbox'].th_enqueue_for_retry(
            pass_records,
            error_message,
            method=method,
            url=url,
            payload=data,
            api_type=effective_api_type,
        )


    @api.model
    def th_cron_global_retry_failed_sync(self, limit_per_model=200):
        """Cron action TOÀN HỆ THỐNG: xử lý outbox theo method đã lưu.

        Ghi chú:
        - Replay đúng POST/PUT/DELETE từ outbox để tránh sai thao tác.
        - Giới hạn số lượng theo cấu hình max batch/max records mỗi lần cron.
        """
        self.env['th.b2b.sync.outbox'].th_cron_process_outbox(
            max_records=self._TH_GLOBAL_RETRY_MAX_RECORDS_PER_CRON,
            max_batches=self._TH_GLOBAL_RETRY_MAX_BATCHES_PER_CRON,
            batch_size=self._TH_GLOBAL_RETRY_BATCH_SIZE,
        )
        return True
