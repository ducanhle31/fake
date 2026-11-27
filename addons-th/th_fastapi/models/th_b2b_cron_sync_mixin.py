import json
import logging
import psycopg2
from ..sync_response import classify_response
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThB2BCronSyncMixin(models.AbstractModel):
    _name = 'th.b2b.cron.sync.mixin'
    _inherit = 'th.b2b.sync.mixin'
    _description = 'Mixin cron đồng bộ dữ liệu cũ sang hệ thống B2B'

    th_b2b_sync_state = fields.Selection(
        [
            ('queued', 'Đang chờ cron đồng bộ dữ liệu cũ'),
            ('retry', 'Chờ retry'),
            ('done', 'Đã đồng bộ'),
            ('error', 'Lỗi vĩnh viễn'),
            ('manual', 'Cần xử lý thủ công'),
        ],
        string='Trạng thái đồng bộ sang B2B',
        default=False,
        copy=False,
        index=True,
    )
    th_b2b_sync_retry_count = fields.Integer(
        string='Số lần retry B2B', default=0, copy=False,
    )
    th_b2b_sync_next_retry_at = fields.Datetime(
        string='Retry B2B tiếp theo', copy=False, index=True,
    )

    _TH_SYNC_MAX_RETRIES = 5
    _TH_SYNC_RETRY_BASE_DELAY = 86400     # 1 ngày
    _TH_SYNC_RETRY_MAX_DELAY = 432000     # 5 ngày

    _TH_CRON_ENDPOINT = None       # VD: '/api/bpm_leads'
    _TH_CRON_BUILDER = None        # VD: '_th_build_apm_payload'
    _TH_CRON_BATCH_SIZE = 100
    _TH_CRON_JOB_CHANNEL = 'root.default'
    _TH_CRON_JOB_PRIORITY = 30
    _TH_CRON_MAX_RETRIES = 3
    _TH_CRON_ORDER_DEFAULT = 'create_date asc, id asc'

    _TH_LEGACY_SYNC_SEQUENCE = []

    @api.model
    def th_cron_reset_all_sync_state(self, model_names=None, reset_all=True):
        """Đặt lại trạng thái đồng bộ B2B.

        Cách 1: truyền model_names để đặt lại theo danh sách model cụ thể.
        Cách 2: truyền reset_all=True để đặt lại tất cả model có trường đồng bộ B2B.
        """
        total_updated = 0
        registry_models = self.env.registry.models

        # Cho phép truyền chuỗi dạng "model.a,model.b" để tiện cấu hình trong mã cron.
        if isinstance(model_names, str):
            model_names = [name.strip() for name in model_names.split(',') if name.strip()]

        if model_names and not isinstance(model_names, (list, tuple, set)):
            raise UserError('model_names phải là list/tuple/set hoặc chuỗi cách nhau bởi dấu phẩy.')

        if model_names:
            target_model_names = []
            for model_name in model_names:
                model = registry_models.get(model_name)
                if not model:
                    _logger.warning("Bỏ qua model %s vì không tồn tại trong registry", model_name)
                    continue
                if not getattr(model, '_auto', False):
                    _logger.warning("Bỏ qua model %s vì không phải model có table", model_name)
                    continue
                if 'th_b2b_sync_state' not in model._fields:
                    _logger.warning("Bỏ qua model %s vì không có trường th_b2b_sync_state", model_name)
                    continue
                target_model_names.append(model_name)
        elif reset_all:
            target_model_names = [
                model_name
                for model_name, model in registry_models.items()
                if getattr(model, '_auto', False) and 'th_b2b_sync_state' in model._fields
            ]
        else:
            _logger.info(
                "Không thực hiện reset: chưa truyền model_names và reset_all=False"
            )
            return True

        for model_name in target_model_names:
            model = registry_models[model_name]
            table_name = model._table
            try:
                # Dùng điểm lưu để nếu một model lỗi thì chỉ hoàn tác phần xử lý model đó,
                # không làm ảnh hưởng các model đã xử lý thành công trước đó.
                with self.env.cr.savepoint():
                    self.env.cr.execute(f"""
                        UPDATE "{table_name}"
                        SET th_b2b_sync_state = NULL,
                            th_b2b_sync_retry_count = 0,
                            th_b2b_sync_next_retry_at = NULL
                        WHERE th_b2b_sync_state IS NOT NULL OR th_b2b_sync_retry_count > 0;
                    """)
                    count = self.env.cr.rowcount
                    total_updated += count
                    if count > 0:
                        _logger.info("Đã reset trạng thái B2B %s bản ghi cho bảng: %s", count, table_name)
            except Exception:
                _logger.exception("Lỗi khi reset sync state model %s", model_name)

        _logger.info(
            "Hoàn tất quy trình reset B2B sync state! Tổng cộng đã reset %s bản ghi.",
            total_updated,
        )
        return True


    def _th_prepare_vals_mark_pending_cron_sync(self, vals, tracked_fields=None):
        """Đánh dấu bản ghi cần đồng bộ lại khi người dùng sửa dữ liệu nghiệp vụ."""
        if self.env.context.get('th_sync') or self.env.context.get('th_skip_b2b_mark_pending') or self.env.context.get('create_record'):
            return vals

        field_names = set(vals.keys())
        if not field_names:
            return vals

        # Không đánh dấu lại khi chỉ sửa các trường nội bộ phục vụ đồng bộ.
        sync_internal_fields = {
            'th_b2b_sync_state',
            'th_b2b_sync_retry_count',
            'th_b2b_sync_next_retry_at',
        }
        if field_names.issubset(sync_internal_fields):
            return vals

        if tracked_fields and not (field_names & set(tracked_fields)):
            return vals

        new_vals = dict(vals)
        new_vals.update({
            'th_b2b_sync_state': False,
            'th_b2b_sync_retry_count': 0,
            'th_b2b_sync_next_retry_at': False,
        })
        return new_vals


    def _th_get_cron_sync_domain(self):
        """Điều kiện tìm bản ghi đang chờ (chưa từng đồng bộ) cho cron dữ liệu cũ.
        Không bao gồm bản ghi chờ thử lại vì chúng do cron outbox dùng chung xử lý.
        """
        return [('th_b2b_sync_state', '=', False)]

    def _th_get_cron_sync_order(self):
        """Trả về thứ tự ưu tiên khi lấy danh sách đồng bộ."""
        return self._TH_CRON_ORDER_DEFAULT

    def _th_get_cron_sync_endpoint(self):
        """Lấy đường dẫn API từ thuộc tính lớp của model hiện tại."""
        return self._TH_CRON_ENDPOINT

    def _th_get_cron_sync_builder(self):
        """Lấy hàm tạo dữ liệu gửi đi từ thuộc tính lớp của model hiện tại."""
        builder_name = self._TH_CRON_BUILDER
        if not builder_name:
            return None
        return getattr(self, builder_name, None)

    def _th_get_sync_api_type(self):
        """Lấy loại API đồng bộ; model con bắt buộc tự khai báo _TH_SYNC_API_TYPE."""
        api_type = getattr(self, '_TH_SYNC_API_TYPE', None)
        if not api_type:
            raise UserError(
                f"Model {self._name} chưa khai báo _TH_SYNC_API_TYPE."
            )
        return api_type

    @api.model
    def _th_build_dependency_done_domain(self, child_model, parent_model_name):
        """Tạo điều kiện phụ thuộc: bản ghi cha phải có trạng thái ``done``.
        """
        parent_model = self.env[parent_model_name]
        parent_aliases = {parent_model_name}

        parent_aliases.update(getattr(parent_model, '_inherits', {}).keys())

        inherits_model = getattr(parent_model, '_inherit', None)
        if isinstance(inherits_model, str):
            parent_aliases.add(inherits_model)
        elif isinstance(inherits_model, (list, tuple)):
            parent_aliases.update(inherits_model)

        candidate_fields = []
        for field_name, field in child_model._fields.items():
            if field.type != 'many2one':
                continue
            if field.comodel_name not in parent_aliases:
                continue

            comodel = self.env[field.comodel_name]
            if 'th_b2b_sync_state' not in comodel._fields:
                continue
            candidate_fields.append(field_name)

        if not candidate_fields:
            _logger.warning(
                "Không tìm thấy many2one từ %s sang %s để áp dụng dependency done",
                child_model._name, parent_model_name,
            )
            return None

        if len(candidate_fields) > 1:
            _logger.warning(
                "Model %s có nhiều many2one tới %s (%s), dùng trường đầu tiên: %s",
                child_model._name,
                parent_model_name,
                ', '.join(candidate_fields),
                candidate_fields[0],
            )

        relation_field = candidate_fields[0]
        return [(f'{relation_field}.th_b2b_sync_state', '=', 'done')]

    def _th_mark_sync_done(self, records):
        """Đánh dấu bản ghi đã đồng bộ lên B2B thành công."""
        if not records:
            return
        records.with_context(th_sync=True).write({'th_b2b_sync_state': 'done'})

    @api.model
    def _th_get_pending_records_for_cron(self, extra_domain=None, limit=None):
        """Lấy các bản ghi đang chờ đồng bộ dữ liệu cũ."""
        domain = list(self._th_get_cron_sync_domain())
        if extra_domain:
            domain.extend(extra_domain)
        return self.search(domain, order=self._th_get_cron_sync_order(), limit=limit)

    @api.model
    def _th_split_batches(self, record_ids, batch_size=None):
        """Chia danh sách ID thành nhiều lô nhỏ để đưa vào hàng đợi tác vụ."""
        batch_size = batch_size or self._TH_CRON_BATCH_SIZE
        if not record_ids:
            return []
        return [record_ids[i:i + batch_size] for i in range(0, len(record_ids), batch_size)]

    @api.model
    def _th_enqueue_cron_sync_jobs(self, records=None, extra_domain=None, eta_seconds=0, limit=None):
        """Đưa các lô bản ghi cần đồng bộ dữ liệu cũ vào hàng đợi tác vụ."""
        endpoint = self._th_get_cron_sync_endpoint()
        builder = self._th_get_cron_sync_builder()
        if not endpoint or not builder:
            return 0

        if records is None:
            records = self._th_get_pending_records_for_cron(
                extra_domain=extra_domain, limit=limit
            )

        record_ids = records.ids if records else []
        if not record_ids:
            return 0

        if not hasattr(self, 'with_delay'):
            raise UserError('Module queue_job chưa được cài đặt.')

        queued = 0
        for batch_ids in self._th_split_batches(record_ids):
            batch_records = self.browse(batch_ids).exists()
            if not batch_records:
                continue

            # Đánh dấu đã đưa vào hàng đợi để tách biệt với luồng tự động thử lại.
            batch_records.with_context(th_sync=True).write({
                'th_b2b_sync_state': 'queued',
            })

            description = f"Cron sync {self._name} ({len(batch_ids)} records)"
            self.with_delay(
                channel=self._TH_CRON_JOB_CHANNEL,
                priority=self._TH_CRON_JOB_PRIORITY,
                max_retries=self._TH_CRON_MAX_RETRIES,
                eta=eta_seconds,
                description=description,
            ).th_job_sync_b2b_batch(batch_ids)
            queued += 1

        return queued

    @api.model
    def th_job_sync_b2b_batch(self, record_ids):
        """Thực thi đồng bộ một lô bản ghi lên hệ thống B2B."""
        endpoint = self._th_get_cron_sync_endpoint()
        builder = self._th_get_cron_sync_builder()
        if not endpoint or not builder:
            _logger.info('Bỏ qua cron sync model %s do chưa cấu hình endpoint/builder', self._name)
            return True

        records = self.browse(record_ids).exists()
        if not records:
            return True

        # Chỉ xử lý bản ghi đang chờ hoặc đã vào hàng đợi của luồng đồng bộ dữ liệu cũ.
        records = records.filtered(lambda r: r.th_b2b_sync_state in (False, 'queued'))
        if not records:
            return True

        records._th_lock_sync_records()
        th_api, headers = self._th_get_api_config(th_type=self._th_get_sync_api_type())
        url = f"{th_api.th_url_api}{th_api.th_api_root}{endpoint}"

        payload_list = []
        payload_records = self.browse()
        skipped_records = self.browse()

        for rec in records:
            if not rec.th_uuid:
                skipped_records |= rec
                continue

            payload = builder(rec)
            if not payload:
                skipped_records |= rec
                continue

            payload_list.append(payload)
            payload_records |= rec

        if not payload_list:
            if skipped_records:
                skipped_records.with_context(th_sync=True).write({'th_b2b_sync_state': 'error'})
            return True

        function_name = f"cron_sync_{self._name.replace('.', '_')}"
        success_msg = f"Cron đồng bộ thành công {len(payload_list)} bản ghi của {self._name}"

        try:
            # Luồng này tự chịu trách nhiệm lên lịch thử lại, nên không để hàm gọi HTTP
            # đưa thêm tác vụ vào hàng đợi nhằm tránh tạo hai yêu cầu cho cùng bản ghi.
            response = self.with_context(th_skip_outbox_enqueue=True)._th_call_api(
                'POST', url, payload_list, function_name, headers,
                timeout=300, success_msg=success_msg,
            )
            errors = classify_response(payload_list, response, require_uuid=self._name == 'crm.lead')
        except psycopg2.Error:
            # Để queue_job hoàn tác và thử lại lỗi cạnh tranh dữ liệu trong một
            # giao dịch mới.
            raise
        except Exception as error:
            errors = [str(error)] * len(payload_list)

        successful_ids = []
        failures = {}
        for record, payload, error in zip(payload_records, payload_list, errors):
            if error is None:
                successful_ids.append(record.id)
            else:
                bucket = failures.setdefault(error, {'ids': [], 'payload': []})
                bucket['ids'].append(record.id)
                bucket['payload'].append(payload)
        # Chỉ cập nhật trạng thái sau khi HTTP trả kết quả để không giữ khóa bản ghi
        # trong thời gian chờ thao tác vào/ra mạng.
        if skipped_records:
            skipped_records.with_context(th_sync=True).write({'th_b2b_sync_state': 'error'})
        self._th_mark_sync_done(self.browse(successful_ids))
        for error, failure in failures.items():
            payload_records = self.browse(failure['ids'])
            payload_list = failure['payload']
            self.env['th.b2b.sync.outbox'].with_context(th_legacy_sync=True).th_enqueue_for_retry(
                payload_records,
                str(error),
                method='POST',
                url=url,
                payload=payload_list,
                api_type=self._th_get_sync_api_type(),
            )
            _logger.warning(
                'Cron đồng bộ %s thất bại, đã đánh dấu retry cho %s bản ghi: %s',
                self._name, len(payload_records), str(error),
            )
        return True


    @api.model
    def th_cron_orchestrate_legacy_sync(self, limit=5000, sequence_list=None):
        """Hàm điều phối dùng chung: đẩy dữ liệu cũ theo thứ tự phụ thuộc.

        Đọc sequence_list được truyền vào từ biến code trong cron, nếu không 
        truyền sẽ đọc _TH_LEGACY_SYNC_SEQUENCE để biết thứ tự mặc định. 
        Mỗi bước có thể định nghĩa dependency (VD: sale.order phụ thuộc th.apm).

        Cấu trúc của sequence_list:
        [
            {'model': 'th.apm.campaign'},
            {'model': 'th.apm'},
            {
                'model': 'sale.order',
                'depends_on': 'th.apm',
                'eta_seconds': 60,
            },
        ]
        """
        sequence = sequence_list if sequence_list is not None else self._TH_LEGACY_SYNC_SEQUENCE
        if not sequence:
            _logger.info("Model %s chưa cấu hình _TH_LEGACY_SYNC_SEQUENCE hoặc sequence_list", self._name)
            return True

        remaining = limit
        total_jobs = 0
        total_records = 0

        for step in sequence:
            if remaining <= 0:
                break

            model_name = step['model']
            th_sync_api_type = step.get('th_sync_api_type')
            if th_sync_api_type:
                model = self.env[model_name].with_context(th_sync_api_type=th_sync_api_type)
            else:
                model = self.env[model_name]
            extra_domain = []

            # Chỉ đồng bộ bản ghi con khi bản ghi cha đã có trạng thái ``done``.
            depends_on = step.get('depends_on')
            if depends_on:
                dependency_domain = self._th_build_dependency_done_domain(model, depends_on)
                if dependency_domain is None:
                    continue
                extra_domain.extend(dependency_domain)

            records = model._th_get_pending_records_for_cron(
                extra_domain=extra_domain, limit=remaining
            )
            if not records:
                continue

            eta = step.get('eta_seconds', 0)
            jobs = model._th_enqueue_cron_sync_jobs(records=records, eta_seconds=eta)
            total_jobs += jobs
            count = len(records)
            total_records += count
            remaining -= count

        _logger.info(
            "Legacy sync [%s]: %s jobs, %s/%s records đã enqueue",
            self._name, total_jobs, total_records, limit
        )
        return True
