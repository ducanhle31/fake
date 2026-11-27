import json
import logging
import psycopg2
from ..sync_response import classify_response
from odoo.addons.queue_job.exception import RetryableJobError
from datetime import timedelta
from urllib.parse import urlparse

from odoo import api, fields, models
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ThB2BSyncOutbox(models.Model):
    """
    Outbox pattern cho đồng bộ B2B.

    Trách nhiệm duy nhất: Quản lý hàng đợi retry cho các sync thất bại.
    - Lưu trữ event cần retry (operation, endpoint, payload)
    - Xử lý retry theo lịch (queue job)
    - Theo dõi số lần retry, trạng thái

    Entry point duy nhất từ bên ngoài: th_enqueue_for_retry()
    """
    _name = 'th.b2b.sync.outbox'
    _description = 'Outbox đồng bộ B2B theo thao tác'
    _order = 'priority desc, id asc'

    _TH_OUTBOX_JOB_CHANNEL = 'root.default'
    _TH_OUTBOX_JOB_PRIORITY = 30
    _TH_OUTBOX_JOB_MAX_RETRIES = 3

    _TH_OUTBOX_RETRY_BASE_DELAY = 86400   
    _TH_OUTBOX_RETRY_MAX_DELAY = 432000   


    th_source = fields.Selection(
        [('legacy', 'Legacy'), ('realtime', 'Realtime')],
        string='Nguồn tạo sự kiện', default='realtime', required=True, index=True,
    )
    th_state = fields.Selection(
        [
            ('queued', 'Chờ đồng bộ'),
            ('pending', 'Chờ xử lý'),
            ('processing', 'Đang xử lý'),
            ('retry', 'Chờ retry'),
            ('done', 'Hoàn tất'),
            ('manual', 'Cần xử lý thủ công'),
            ('canceled', 'Đã hủy'),
        ],
        string='Trạng thái outbox', default='pending',  index=True,
    )
    th_operation = fields.Selection(
        [('post', 'POST'), ('put', 'PUT'), ('patch', 'PATCH'), ('delete', 'DELETE')],
        string='Loại thao tác', index=True,
    )

    model_name = fields.Char('Model nguồn', index=True)
    res_id = fields.Integer('ID bản ghi nguồn', index=True)
    th_uuid = fields.Char('UUID bản ghi', index=True)
    th_endpoint = fields.Char('Endpoint',)
    th_url = fields.Char('URL API', required=True)
    api_type = fields.Char('Loại API')
    payload_json = fields.Text('Payload JSON')

    th_dedupe_key = fields.Char('Khóa chống trùng', index=True)
    priority = fields.Integer('Độ ưu tiên', default=30, index=True)
    th_retry_count = fields.Integer('Số lần retry', default=0)
    th_max_retries = fields.Integer('Số lần retry tối đa', default=5)
    th_next_retry_at = fields.Datetime('Retry tiếp theo', index=True)
    th_last_error = fields.Text('Lỗi gần nhất')
    th_module = fields.Selection([
        ('srm', 'SRM'),
        ('crm', 'CRM'),
        ('apm', 'APM'),
        ('other', 'Khác'),
    ], string='Module', index=True)

    _sql_constraints = [
        (
            'th_b2b_sync_outbox_dedupe_key_uniq',
            'unique(th_dedupe_key)',
            'Sự kiện outbox đã tồn tại (trùng th_dedupe_key).',
        )
    ]

    # ======================================= Private helpers ===================================================

    def _th_extract_uuid_from_delete_url(self, url):
        """Tách th_uuid từ URL DELETE (segment cuối sau /api/)."""
        if not url:
            return False

        parsed_url = urlparse(url)
        path = parsed_url.path or url
        if '/api/' not in path:
            return False

        api_path = path.split('/api/', 1)[1]
        segments = [s for s in api_path.split('/') if s]
        if len(segments) < 2:
            return False

        return segments[-1]

    def _th_get_outbox_operation(self, method):
        """Chuẩn hóa HTTP method về operation lưu trong outbox."""
        method_lower = (method or '').strip().lower()
        if method_lower in ('post', 'put', 'patch', 'delete'):
            return method_lower
        return 'post'

    def _th_extract_endpoint_from_url(self, url):
        """Tách path endpoint từ URL đầy đủ."""
        if not url:
            return '/'
        path = urlparse(url).path or '/'
        return path or '/'


    def _th_parse_payload(self):
        """Parse payload_json thành dict/list. Trả về {} nếu lỗi."""
        if not self.payload_json:
            return {}
        try:
            return json.loads(self.payload_json)
        except Exception:
            return {}


    def _th_write_back_record_state(self, state):
        """Phản ánh trạng thái outbox về bản ghi nguồn nếu model có field sync state."""
        self.ensure_one()
        if not self.model_name or not self.res_id:
            return

        model = self.env[self.model_name]
        record = model.browse(self.res_id).exists()
        if not record or 'th_b2b_sync_state' not in record._fields:
            return

        if state == 'done' and self.search_count([
            ('model_name', '=', self.model_name), ('res_id', '=', self.res_id),
            ('id', '!=', self.id), ('th_state', 'not in', ('done', 'canceled')),
        ]):
            return
        values = {'th_b2b_sync_state': state}
        if state in ('done', 'manual') and 'th_b2b_sync_next_retry_at' in record._fields:
            values['th_b2b_sync_next_retry_at'] = False
        record.with_context(th_sync=True).write(values)


    def _th_compute_retry_delay(self, retry_count):
        """Tính delay retry theo cấu hình nội bộ của outbox.
        """
        retry_count = max(1, retry_count)
        delay = self._TH_OUTBOX_RETRY_BASE_DELAY * retry_count
        return min(delay, self._TH_OUTBOX_RETRY_MAX_DELAY)


    @api.model
    def _th_is_sync_mixin_model(self, model_name):
        """Kiểm tra model có kế thừa th.b2b.sync.mixin hay không."""
        if not model_name:
            return False
        if model_name not in self.env.registry.models:
            return False

        model_class = self.env.registry.models[model_name]
        inherited_names = set()
        for cls in getattr(model_class, '__mro__', ()):
            cls_name = getattr(cls, '_name', None)
            if cls_name:
                inherited_names.add(cls_name)

            inherit_def = getattr(cls, '_inherit', None)
            if isinstance(inherit_def, str) and inherit_def:
                inherited_names.add(inherit_def)
            elif isinstance(inherit_def, (list, tuple)):
                inherited_names.update(
                    item for item in inherit_def if isinstance(item, str) and item
                )

        return 'th.b2b.sync.mixin' in inherited_names

    # ======================================== Public API — Entry point từ bên ngoài ==============================

    @api.model
    def th_upsert_event(self, vals):
        """Tạo mới hoặc cập nhật outbox event theo dedupe_key.

        Chỉ cho phép model kế thừa th.b2b.sync.mixin.
        """
        vals = dict(vals)
        model_name = vals.get('model_name')
        if not model_name:
            raise ValidationError('Thiếu model_name khi upsert outbox event.')

        if not self._th_is_sync_mixin_model(model_name):
            raise ValidationError(
                f"Model {model_name} không kế thừa th.b2b.sync.mixin, không thể upsert outbox event."
            )

        # EVENT FOLDING LOGIC
        # Giữ lại payload/thao tác cho các event xếp hàng (giải quyết lỗi queue ordering)
        # Bao gồm cả trạng thái 'queued' để tránh tạo trùng PUT/DELETE khi POST chưa được gửi
        operation = vals.get('th_operation')
        res_id = vals.get('res_id')

        if res_id and operation in ('put', 'patch', 'delete'):
            pending_post = self.search([
                ('model_name', '=', model_name),
                ('res_id', '=', res_id),
                ('th_operation', '=', 'post'),
                ('th_state', 'in', ['pending', 'retry', 'queued'])
            ], limit=1)

            if pending_post:
                if operation in ('put', 'patch'):
                    # Có cập nhật (PUT/PATCH): Làm mới payload cho sự kiện POST đang kẹt
                    new_payload_str = vals.get('payload_json')
                    final_payload_str = pending_post.payload_json

                    if new_payload_str:
                        if operation == 'patch':
                            # PATCH: Merge dữ liệu mới vào dữ liệu POST gốc
                            try:
                                old_dict = json.loads(pending_post.payload_json or '{}')
                                patch_dict = json.loads(new_payload_str)
                                if isinstance(old_dict, dict) and isinstance(patch_dict, dict):
                                    old_dict.update(patch_dict)
                                    final_payload_str = json.dumps(old_dict, ensure_ascii=False)
                                else:
                                    final_payload_str = new_payload_str
                            except Exception:
                                final_payload_str = new_payload_str
                        else:
                            # PUT: Đè toàn bộ dữ liệu POST gốc
                            final_payload_str = new_payload_str

                    # Bảo toàn state gốc của event:
                    # - 'queued': vẫn giữ 'queued' để luồng th_cron_process_queued_outbox xử lý
                    # - 'pending'/'retry': reset về 'pending' như hành vi cũ
                    preserved_state = pending_post.th_state if pending_post.th_state == 'queued' else 'pending'
                    write_vals = {
                        'payload_json': final_payload_str,
                        'th_state': preserved_state,
                        'th_last_error': f'Dữ liệu POST đã được làm mới từ thao tác cập nhật ({operation.upper()}), chờ thử lại...',
                    }
                    # Chỉ reset retry_count nếu không phải queued (luồng retry)
                    if preserved_state != 'queued':
                        write_vals['th_retry_count'] = 0
                    pending_post.write(write_vals)
                    return pending_post

                if operation == 'delete':
                    pending_post.unlink()
                    return self.browse()

            # Không có POST kẹt/xếp hàng, check xem có PUT/PATCH kẹt không
            if operation == 'delete':
                pending_put_patch = self.search([
                    ('model_name', '=', model_name),
                    ('res_id', '=', res_id),
                    ('th_operation', 'in', ['put', 'patch']),
                    ('th_state', 'in', ['pending', 'retry', 'queued'])
                ])
                if pending_put_patch:
                    pending_put_patch.unlink()

        dedupe_key = vals.get('th_dedupe_key')
        if dedupe_key:
            existing = self.search([('th_dedupe_key', '=', dedupe_key)], limit=1)
            if existing:
                existing.write({
                    'th_operation': vals.get('th_operation', existing.th_operation),
                    'th_endpoint': vals.get('th_endpoint', existing.th_endpoint),
                    'th_url': vals.get('th_url', existing.th_url),
                    'api_type': vals.get('api_type', existing.api_type),
                    'payload_json': vals.get('payload_json', existing.payload_json),
                    'priority': vals.get('priority', existing.priority),
                    'th_source': vals.get('th_source', existing.th_source),
                    'th_state': vals.get('th_state', 'pending'),
                    'th_retry_count': vals.get('th_retry_count', 0),
                    'th_next_retry_at': vals.get('th_next_retry_at', False),
                    'th_last_error': vals.get('th_last_error', False),
                    'th_max_retries': vals.get('th_max_retries', existing.th_max_retries),
                })
                return existing

        vals.setdefault('th_state', 'pending')
        vals.setdefault('th_retry_count', 0)
        vals.setdefault('th_next_retry_at', False)
        vals.setdefault('th_last_error', False)
        return self.create(vals)

    @api.model
    def th_enqueue_for_retry(self, records, error_message, method, url, payload=None, api_type=None):
        """Entry point duy nhất: đẩy records thất bại vào outbox để cron retry.

        Được gọi bởi:
        - th.b2b.sync.mixin._th_auto_enqueue_outbox() khi _th_call_api() thất bại
        - th.b2b.cron.sync.mixin.th_job_sync_b2b_batch() khi batch fail

        Args:
            records: recordset bản ghi nguồn cần retry
            error_message (str): Thông báo lỗi
            method (str): HTTP method đã dùng (POST/PUT/DELETE)
            url (str): URL đầy đủ đã gọi
            payload: Dữ liệu payload (dict hoặc list)
            api_type (str): Loại API (bpm, samp, ...)
        """
        if records is not None and hasattr(records, 'exists'):
            records = records.exists()
        else:
            records = self.browse()

        is_empty = (len(records) == 0)
        if is_empty and method != 'DELETE':
            return

        operation = self._th_get_outbox_operation(method)
        endpoint = self._th_extract_endpoint_from_url(url)
        effective_api_type = api_type or getattr(records, '_TH_SYNC_API_TYPE', None) or 'bpm'

        if is_empty and method == 'DELETE':
            record_payload = payload if isinstance(payload, dict) else {}
            uuid_from_url = self._th_extract_uuid_from_delete_url(url)
            if uuid_from_url and not record_payload.get('th_uuid'):
                record_payload['th_uuid'] = uuid_from_url
            
            model_name = getattr(records, '_name', False)
            if not model_name or model_name == 'th.b2b.sync.outbox':
                return

            dedupe_key = f"{model_name}:0:{operation}:{url or ''}"
            self.th_upsert_event({
                'th_source': 'realtime',
                'th_state': 'pending',
                'th_operation': operation,
                'model_name': model_name,
                'res_id': 0,
                'th_uuid': record_payload.get('th_uuid') or False,
                'th_endpoint': endpoint,
                'th_url': url or '',
                'api_type': effective_api_type,
                'payload_json': json.dumps(record_payload, ensure_ascii=False, default=str),
                'th_dedupe_key': dedupe_key,
                'th_last_error': error_message,
            })
            return

        for rec in records:
            record_payload = self._th_extract_record_payload(rec, payload, method, url)

            dedupe_key = f"{rec._name}:{rec.id}:{operation}:{url or ''}"
            self.th_upsert_event({
                'th_source': 'legacy' if self.env.context.get('th_legacy_sync') else 'realtime',
                'th_state': 'pending',
                'th_operation': operation,
                'model_name': rec._name,
                'res_id': rec.id,
                'th_uuid': rec.th_uuid if 'th_uuid' in rec._fields else record_payload.get('th_uuid') or False,
                'th_endpoint': endpoint,
                'th_url': url or '',
                'api_type': effective_api_type,
                'payload_json': json.dumps(record_payload, ensure_ascii=False, default=str),
                'th_dedupe_key': dedupe_key,
                'th_last_error': error_message,
            })

            # Phản ánh trạng thái retry về bản ghi nguồn nếu có field sync state
        if records and 'th_b2b_sync_state' in records._fields:
            records.with_context(th_sync=True).write({'th_b2b_sync_state': 'retry'})

    def _th_extract_record_payload(self, rec, payload, method, url):
        """Trích xuất payload riêng cho từng bản ghi trong batch.

        - Nếu payload là list 1 ptử: lấy luôn tự động.
        - Nếu payload là list n ptử: gán theo th_uuid (dùng string compare).
        - Nếu payload là dict: dùng trực tiếp.
        - Nếu DELETE thiếu: tách uuid từ URL.
        """
        record_payload = {}

        if isinstance(payload, list):
            if len(payload) == 1:
                item = payload[0]
                if isinstance(item, dict):
                    record_payload = dict(item)
            else:
                # Xử lý Batch Sync: móc data từng dict theo record uuid tương ứng
                for item in payload:
                    if isinstance(item, dict) and item.get('th_uuid') and 'th_uuid' in rec._fields:
                        if str(item.get('th_uuid')).strip().lower() == str(rec.th_uuid).strip().lower():
                            record_payload = dict(item)
                            break
        elif isinstance(payload, dict):
            record_payload = dict(payload)

        if not isinstance(record_payload, dict):
            record_payload = {}

        # Với DELETE: bổ sung th_uuid từ URL nếu chưa có trong payload
        if method == 'DELETE' and not record_payload.get('th_uuid'):
            uuid_from_url = self._th_extract_uuid_from_delete_url(url)
            if uuid_from_url:
                record_payload['th_uuid'] = uuid_from_url

        # Đảm bảo th_uuid của bản ghi luôn có trong payload để retry chính xác
        if 'th_uuid' in rec._fields and rec.th_uuid and not record_payload.get('th_uuid'):
            record_payload['th_uuid'] = rec.th_uuid

        return record_payload


    def _th_process_one_event(self):
        """Xử lý một event outbox: gọi lại API theo method và payload đã lưu."""
        self.ensure_one()

        model = self.env[self.model_name]
        method = (self.th_operation or '').upper()
        payload = self._th_parse_payload()
        # Khi retry dữ liệu cũ phải gửi dữ liệu mới nhất, tránh dùng payload lỗi cũ
        # ghi đè lên dữ liệu mới hơn ở B2B.
        source = model.browse(self.res_id).exists() if self.res_id else model.browse()
        source._th_lock_sync_records()
        if (self.th_source == 'legacy' and method == 'POST') or (
                self.model_name == 'crm.lead' and method in ('POST', 'PUT')):
            if not source:
                self.write({'th_state': 'canceled'})
                return
            builder = model._th_get_cron_sync_builder()
            payload = builder(source) if builder else payload
            if not payload:
                raise ValidationError('Không thể tạo payload mới nhất để retry dữ liệu cũ.')
        th_api, headers = model._th_get_api_config(th_type=self.api_type)

        # Replay đúng URL + method đã lưu, dùng th_skip_outbox_enqueue để tránh vòng lặp
        response = model.with_context(
            th_outbox_replay=True,
            th_skip_outbox_enqueue=True,
        )._th_call_api(
            method,
            self.th_url,
            payload,
            f"outbox_{self.model_name.replace('.', '_')}_{self.th_operation}",
            headers,
            timeout=300,
        )

        payloads = payload if isinstance(payload, list) else [payload]
        errors = classify_response(payloads, response, require_uuid=self.model_name == 'crm.lead')
        failures = [error for error in errors if error is not None]
        if failures:
            raise ValidationError('; '.join(dict.fromkeys(failures)))

        self.write({
            'th_state': 'done',
            'th_last_error': False,
            'th_next_retry_at': False,
        })
        self._th_write_back_record_state('done')

    def _th_mark_event_retry_or_manual(self, error_message):
        """Đánh dấu event cần retry hoặc can thiệp thủ công dựa trên số lần retry.
        Dùng constants nội bộ _TH_OUTBOX_RETRY_BASE_DELAY, không phụ thuộc vào model nguồn.
        """
        self.ensure_one()

        retry_count = (self.th_retry_count or 0) + 1
        values = {
            'th_retry_count': retry_count,
            'th_last_error': error_message,
        }

        max_retries = self.th_max_retries or 5
        if retry_count >= max_retries:
            values.update({'th_state': 'manual', 'th_next_retry_at': False})
            self.write(values)
            self._th_write_back_record_state('manual')
            return

        delay_seconds = self._th_compute_retry_delay(retry_count)
        values.update({
            'th_state': 'retry',
            'th_next_retry_at': fields.Datetime.now() + timedelta(seconds=delay_seconds),
        })
        self.write(values)
        self._th_write_back_record_state('retry')

    @api.model
    def th_job_process_outbox_batch(self, event_ids):
        """Queue job: xử lý một lô sự kiện outbox."""
        events = self.browse(event_ids).exists()
        if len(events) > 1:
            self._th_enqueue_event_jobs(events)
            return True
        if not events:
            return True

        for event in events:
            if event.th_state not in ('processing', 'pending', 'retry', 'queued'):
                continue

            try:
                with self.env.cr.savepoint():
                    event._th_process_one_event()
            except (psycopg2.Error, RetryableJobError):
                raise
            except Exception as error:
                event._th_mark_event_retry_or_manual(str(error))

        return True

    def _th_enqueue_event_jobs(self, events):
        for event in events:
            self.with_delay(
                channel=self._TH_OUTBOX_JOB_CHANNEL,
                priority=self._TH_OUTBOX_JOB_PRIORITY,
                max_retries=self._TH_OUTBOX_JOB_MAX_RETRIES,
                identity_key='b2b-outbox:%s' % event.id,
                description='B2B outbox event %s' % event.id,
            ).th_job_process_outbox_batch([event.id])

    def _th_claim_events(self, events, allow_manual=False):
        """Chỉ nhận sự kiện chưa bị khóa trước khi worker thực hiện gọi HTTP."""
        if not events:
            return events
        states = ['pending', 'retry', 'queued']
        if allow_manual:
            states.append('manual')
        self.env.cr.execute(
            "SELECT id FROM th_b2b_sync_outbox WHERE id = ANY(%s) "
            "AND th_state = ANY(%s) "
            "ORDER BY id FOR UPDATE SKIP LOCKED",
            [events.ids, states],
        )
        claimed = self.browse([row[0] for row in self.env.cr.fetchall()])
        claimed.write({'th_state': 'processing'})
        return claimed

    def th_action_run_now(self):
        events = self._th_claim_events(self.exists(), allow_manual=True)
        self._th_enqueue_event_jobs(events)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'B2B Sync Outbox',
                'message': 'Đã đưa %s sự kiện vào hàng đợi xử lý nền.' % len(events),
                'type': 'info',
                'sticky': False,
            },
        }

    @api.model
    def th_cron_process_outbox(self, max_records=1000, max_batches=10, batch_size=100):
        """Cron: enqueue outbox events ra queue job để xử lý bất đồng bộ."""
        if not hasattr(self, 'with_delay'):
            raise ValidationError('Module queue_job chưa được cài đặt.')

        now = fields.Datetime.now()
        total_enqueued = 0
        total_batches = 0

        while total_enqueued < max_records and total_batches < max_batches:
            remaining_records = max_records - total_enqueued
            current_limit = min(batch_size, remaining_records)
            events = self.search(
                [
                    ('th_state', 'in', ('pending', 'retry')),
                    '|',
                    ('th_next_retry_at', '=', False),
                    ('th_next_retry_at', '<=', now),
                ],
                order='priority desc, id asc',
                limit=current_limit,
            )
            if not events:
                break

            # Đánh dấu processing để tránh bị enqueue trùng ở lần cron kế tiếp
            events = self._th_claim_events(events)
            if not events:
                break
            self._th_enqueue_event_jobs(events)

            total_enqueued += len(events)
            total_batches += 1

        _logger.info(
            '[Outbox] Đã enqueue xử lý: %s events, %s batches',
            total_enqueued, total_batches,
        )
        return True

    @api.model
    def th_cron_process_queued_outbox(self, module=None, max_records=1000, max_batches=10, batch_size=100):
        """Cron: xử lý outbox events có state 'queued' (từ create/write/unlink).

        Logic tương tự th_cron_process_outbox() nhưng chỉ xử lý events queued.
        """
        if not hasattr(self, 'with_delay'):
            raise ValidationError('Module queue_job chưa được cài đặt.')

        total_enqueued = 0
        total_batches = 0

        while total_enqueued < max_records and total_batches < max_batches:
            remaining_records = max_records - total_enqueued
            current_limit = min(batch_size, remaining_records)
            domain = [('th_state', '=', 'queued')]
            if module:
                domain.append(('th_module', '=', module))

            events = self.search(
                domain,
                order='create_date asc, id asc',
                limit=current_limit,
            )
            if not events:
                break

            # Đánh dấu processing để tránh bị enqueue trùng ở lần cron kế tiếp
            events = self._th_claim_events(events)
            if not events:
                break
            self._th_enqueue_event_jobs(events)

            total_enqueued += len(events)
            total_batches += 1

        _logger.info(
            '[Outbox Queued] Đã enqueue xử lý: %s events, %s batches',
            total_enqueued, total_batches,
        )
        return True

    @api.model
    def th_cron_cleanup_done_events(self, days_to_keep=7):
        """Cron: Xóa các event outbox đã hoàn thành (done) hoặc hủy (canceled) lưu giữ quá lâu."""
        cutoff_date = fields.Datetime.now() - timedelta(days=days_to_keep)
        old_events = self.search([
            ('th_state', 'in', ('done', 'canceled')),
            ('write_date', '<=', cutoff_date)
        ])
        if old_events:
            count = len(old_events)
            try:
                old_events.unlink()
                _logger.info('[Outbox %s] Đã dọn dẹp %s events hoàn tất/hủy cũ hơn %s ngày.', self._name, count, days_to_keep)
            except Exception as e:
                _logger.error('[Outbox %s] Lỗi dọn dẹp events: %s', self._name, str(e))
        return True
