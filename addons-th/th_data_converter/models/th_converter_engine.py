# -*- coding: utf-8 -*-
import json
import logging
from datetime import datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)


class ConverterEngine(models.AbstractModel):
    _name = 'th.converter.engine'
    _description = 'Data Converter Engine (Abstract)'

    def th_fetch_source_records(self, mapping, offset=0, limit=100, sync_only_new=False):
        """
        Truy vấn dữ liệu từ model nguồn theo batch.

        :param mapping: Bản ghi th.converter.mapping
        :param offset: Vị trí bắt đầu
        :param limit: Số bản ghi tối đa
        :param sync_only_new: Nếu True, loại trừ các ID nguồn đã đồng bộ thành công trước đó
        :return: List các dict chứa dữ liệu bản ghi nguồn
        """
        source_model = mapping.th_source_model_id.model
        source_obj = self.env[source_model].sudo()

        domain = []
        if mapping.th_domain_filter:
            try:
                domain = safe_eval(mapping.th_domain_filter)
            except Exception as e:
                _logger.error(
                    '[ConverterEngine] Domain filter không hợp lệ ở mapping "%s": %s',
                    mapping.name, str(e)
                )
                raise ValidationError(_(
                    'Domain filter không hợp lệ: %s'
                ) % str(e))

        if sync_only_new:
            synced_source_ids = self.env['th.converter.relation'].sudo().search([
                ('mapping_id', '=', mapping.id)
            ]).mapped('th_source_id')
            if synced_source_ids:
                domain.append(('id', 'not in', synced_source_ids))

        source_fields = [
            fm.th_source_field_id.name
            for fm in mapping.th_field_map_ids
            if fm.th_source_field_id
        ]
        if 'id' not in source_fields:
            source_fields = ['id'] + source_fields

        for fm in mapping.th_field_map_ids:
            if (fm.th_target_field_id and fm.th_target_field_id.ttype == 'one2many'
                    and fm.th_source_field_id
                    and fm.th_source_field_id.name not in source_fields):
                source_fields.append(fm.th_source_field_id.name)

        # Tự động thêm các trường log access nếu có trong model nguồn
        for f in ['create_uid', 'create_date', 'write_uid', 'write_date']:
            if f in source_obj._fields and f not in source_fields:
                source_fields.append(f)

        records = source_obj.search_read(
            domain=domain,
            fields=source_fields,
            offset=offset,
            limit=limit,
            order='id asc',
        )
        return records

    def th_count_source_records(self, mapping):
        """
        Đếm tổng số bản ghi nguồn (để tính số batch cần chạy).

        :param mapping: Bản ghi th.converter.mapping
        :return: Số nguyên
        """
        source_model = mapping.th_source_model_id.model
        domain = []
        if mapping.th_domain_filter:
            try:
                domain = safe_eval(mapping.th_domain_filter)
            except Exception:
                domain = []
        return self.env[source_model].search_count(domain)

    def _th_handle_many2one(self, field_map, raw_value):
        """
        Xử lý trường Many2one: tìm bản ghi đích dựa trên trường định danh.

        :param field_map: Bản ghi th.converter.field_map
        :param raw_value: Giá trị từ source (có thể là ID hoặc tuple [id, display_name])
        :return: ID bản ghi ở model đích, hoặc False nếu không tìm thấy
        """
        if not raw_value:
            return False

        target_field = field_map.th_target_field_id
        comodel_name = target_field.relation
        if not comodel_name:
            return False

        # Tự động tìm kiếm ID đích đã được đồng bộ từ trước dựa trên bảng quan hệ th.converter.relation
        source_id_val = raw_value[0] if isinstance(raw_value, (list, tuple)) else raw_value
        if isinstance(source_id_val, int):
            source_comodel = field_map.th_source_field_id.relation if field_map.th_source_field_id else False
            if source_comodel and comodel_name:
                mappings = self.env['th.converter.mapping'].sudo().search([
                    ('th_source_model_id.model', '=', source_comodel),
                    ('th_target_model_id.model', '=', comodel_name),
                ])
                if mappings:
                    relation = self.env['th.converter.relation'].sudo().search([
                        ('th_source_id', '=', source_id_val),
                        ('mapping_id', 'in', mappings.ids),
                    ], limit=1)
                    if relation:
                        if self.env[comodel_name].sudo().browse(relation.th_target_id).exists():
                            return relation.th_target_id

        match_field = field_map.th_m2o_match_field
        if match_field:
            search_value = raw_value[1] if isinstance(raw_value, (list, tuple)) else raw_value
            found = self.env[comodel_name].search([
                (match_field, '=', search_value)
            ], limit=1)
            if found:
                return found.id
            _logger.warning(
                '[ConverterEngine] Không tìm thấy %s với %s="%s"',
                comodel_name, match_field, search_value
            )
            return False

        if isinstance(raw_value, (list, tuple)):
            return raw_value[0] 
        if isinstance(raw_value, int):
            return raw_value
        return False

    def _th_handle_many2many(self, field_map, raw_value):
        """
        Xử lý trường Many2many theo chế độ đã cấu hình:
        - direct: Dùng IDs nguồn trực tiếp (hành vi cũ)
        - relation: Tra bảng th.converter.relation để tìm ID đích
        - match_field: Tìm theo trường khớp trong comodel đích

        :param field_map: Bản ghi th.converter.field_map
        :param raw_value: Giá trị từ source (list IDs hoặc list tuples)
        :return: List lệnh Many2many
        """
        if not raw_value:
            return [(5, 0, 0)]  # Lệnh xóa tất cả

        # Trích xuất source IDs từ raw_value
        source_ids = []
        for item in raw_value:
            if isinstance(item, int):
                source_ids.append(item)
            elif isinstance(item, (list, tuple)) and len(item) >= 1:
                source_ids.append(item[0])

        if not source_ids:
            return [(5, 0, 0)]

        m2m_mode = field_map.th_m2m_mode or 'direct'

        if m2m_mode == 'direct':
            # Dùng IDs nguồn trực tiếp (hành vi cũ, phù hợp khi cùng DB)
            return [(6, 0, source_ids)]

        elif m2m_mode == 'relation':
            # Tra bảng th.converter.relation để tìm ID đích tương ứng
            target_ids = []
            source_comodel = field_map.th_source_field_id.relation if field_map.th_source_field_id else False
            target_comodel = field_map.th_target_field_id.relation if field_map.th_target_field_id else False

            if source_comodel and target_comodel:
                # Tìm mapping tương ứng cho cặp comodel
                mappings = self.env['th.converter.mapping'].sudo().search([
                    ('th_source_model_id.model', '=', source_comodel),
                    ('th_target_model_id.model', '=', target_comodel),
                ])
                if mappings:
                    relations = self.env['th.converter.relation'].sudo().search([
                        ('mapping_id', 'in', mappings.ids),
                        ('th_source_id', 'in', source_ids),
                    ])
                    relation_map = {r.th_source_id: r.th_target_id for r in relations}
                    for sid in source_ids:
                        tid = relation_map.get(sid)
                        if tid:
                            # Kiểm tra bản ghi đích còn tồn tại
                            if self.env[target_comodel].sudo().browse(tid).exists():
                                target_ids.append(tid)
                            else:
                                _logger.warning(
                                    '[ConverterEngine] M2M relation: bản ghi đích ID %s ở model %s không tồn tại. Bỏ qua.',
                                    tid, target_comodel
                                )
                        else:
                            _logger.warning(
                                '[ConverterEngine] M2M relation: không tìm thấy relation cho source ID %s '
                                '(model %s -> %s). Bỏ qua.',
                                sid, source_comodel, target_comodel
                            )
                else:
                    _logger.warning(
                        '[ConverterEngine] M2M relation: không tìm thấy mapping cho %s -> %s. '
                        'Dùng IDs nguồn trực tiếp.',
                        source_comodel, target_comodel
                    )
                    target_ids = source_ids
            else:
                target_ids = source_ids

            if target_ids:
                return [(6, 0, target_ids)]
            return [(5, 0, 0)]

        elif m2m_mode == 'match_field':
            # Tìm bản ghi đích theo trường khớp
            match_field = field_map.th_m2o_match_field
            target_comodel = field_map.th_target_field_id.relation
            source_comodel = field_map.th_source_field_id.relation if field_map.th_source_field_id else False

            if not match_field or not target_comodel or not source_comodel:
                _logger.warning(
                    '[ConverterEngine] M2M match_field: thiếu cấu hình match_field hoặc comodel. '
                    'Dùng IDs nguồn trực tiếp.'
                )
                return [(6, 0, source_ids)]

            target_ids = []
            # Đọc giá trị match_field từ bản ghi nguồn
            source_records = self.env[source_comodel].sudo().search_read(
                [('id', 'in', source_ids)],
                [match_field]
            )
            for src_rec in source_records:
                search_val = src_rec.get(match_field)
                if search_val:
                    # Nếu giá trị là tuple/list (M2O), lấy display_name
                    if isinstance(search_val, (list, tuple)):
                        search_val = search_val[1] if len(search_val) >= 2 else search_val[0]
                    found = self.env[target_comodel].search([
                        (match_field, '=', search_val)
                    ], limit=1)
                    if found:
                        target_ids.append(found.id)
                    else:
                        _logger.warning(
                            '[ConverterEngine] M2M match_field: không tìm thấy %s với %s="%s". Bỏ qua.',
                            target_comodel, match_field, search_val
                        )

            if target_ids:
                return [(6, 0, target_ids)]
            return [(5, 0, 0)]

        # Fallback: dùng IDs trực tiếp
        return [(6, 0, source_ids)]

    def _th_handle_one2many(self, field_map, raw_value):
        return None

    def th_transform_value(self, field_map, raw_value):
        """
        Biến đổi một giá trị thông qua:
        1. Xử lý theo kiểu dữ liệu của trường (M2O, M2M, Selection, ...)
        2. Áp dụng rule biến đổi nếu có
        3. Dùng default_value nếu kết quả rỗng

        :param field_map: Bản ghi th.converter.field_map
        :param raw_value: Giá trị thô từ search_read
        :return: Giá trị đã xử lý sẵn để đưa vào .create()/.write()
        """
        target_field = field_map.th_target_field_id
        field_type = target_field.ttype  # Kiểu dữ liệu: char, many2one, ...

        processed_value = raw_value

        # Nếu raw_value là list/tuple (dạng [id, display_name] từ search_read của Many2one)
        # nhưng kiểu trường đích không phải many2one hay many2many, ta tự động lấy phần tên hiển thị
        if isinstance(raw_value, (list, tuple)) and field_type not in ('many2one', 'many2many'):
            if len(raw_value) >= 2:
                processed_value = raw_value[1]
            elif len(raw_value) == 1:
                processed_value = raw_value[0]
            else:
                processed_value = False

        if field_type == 'many2one':
            processed_value = self._th_handle_many2one(field_map, raw_value)

        elif field_type == 'many2many':
            processed_value = self._th_handle_many2many(field_map, raw_value)
            return processed_value

        elif field_type == 'one2many':
            return self._th_handle_one2many(field_map, raw_value)

        elif field_type in ('date', 'datetime'):
            processed_value = raw_value

        if (processed_value is None or processed_value is False or processed_value == '') \
                and field_map.th_default_value:
            processed_value = field_map.th_default_value

        if field_type in ('char', 'text', 'html') and (processed_value is False or processed_value is None):
            processed_value = ''

        if field_map.th_is_required and (
            processed_value is None or processed_value is False or processed_value == ''
        ):
            raise ValidationError(_(
                'Trường "%s" ở model đích là bắt buộc nhưng không có giá trị '
                '(source field: "%s").'
            ) % (target_field.field_description, field_map.th_source_field_id.name or 'N/A'))

        return processed_value

    def th_build_target_values(self, mapping, source_record, skip_fields=None):
        """
        Duyệt qua tất cả field map và tổng hợp dict values để .create()/.write().

        :param mapping: Bản ghi th.converter.mapping
        :param source_record: Dict từ search_read của model nguồn
        :param skip_fields: List tên trường đích cần bỏ qua (ví dụ: trường M2O ngược về cha khi xử lý con)
        :return: (dict values, list lỗi nếu có, list one2many tasks nếu có)
        """
        target_values = {}
        errors = []
        one2many_tasks = []
        skip_fields = skip_fields or []

        sorted_field_maps = mapping.th_field_map_ids.sorted('sequence')

        for field_map in sorted_field_maps:
            if not field_map.th_target_field_id:
                continue

            target_field_name = field_map.th_target_field_id.name

            if target_field_name in skip_fields:
                continue
            if target_field_name in (
                'id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update',
                'message_follower_ids', 'message_ids', 'message_partner_ids', 'message_main_attachment_id',
                'message_has_error', 'message_has_error_counter', 'message_needaction', 'message_needaction_counter',
                'message_unread', 'message_unread_counter', 'message_attachment_count',
                'activity_ids', 'activity_state', 'activity_user_id', 'activity_type_id', 'activity_type_icon',
                'activity_summary', 'activity_date_deadline', 'activity_exception_decoration', 'activity_exception_icon',
                'website_message_ids'
            ):
                continue
            source_field_name = field_map.th_source_field_id.name if field_map.th_source_field_id else None

            raw_value = source_record.get(source_field_name) if source_field_name else None

            if field_map.th_target_field_id.ttype == 'one2many':
                # Tạo cha trước → tạo con riêng với M2O trỏ về cha
                if not field_map.th_source_field_id:
                    _logger.warning(
                        '[ConverterEngine] Trường One2many đích "%s" chưa được gán trường nguồn. '
                        'Bỏ qua việc đồng bộ con. Vui lòng cấu hình th_source_field_id.',
                        field_map.th_target_field_id.name
                    )
                    continue

                source_child_model = field_map.th_source_field_id.relation
                target_child_model = field_map.th_target_field_id.relation
                relation_field = field_map.th_target_field_id.relation_field

                if not source_child_model or not target_child_model:
                    _logger.warning(
                        '[ConverterEngine] Trường One2many "%s" không có comodel hợp lệ. Bỏ qua.',
                        field_map.th_target_field_id.name
                    )
                    continue

                if not relation_field or not isinstance(relation_field, str):
                    _logger.warning(
                        '[ConverterEngine] Trường One2many đích "%s" không có relation_field. '
                        'Không thể xác định trường Many2one ngược trên model con "%s".',
                        field_map.th_target_field_id.name, target_child_model
                    )
                    continue

                if raw_value and isinstance(raw_value, (list, tuple)):
                    source_child_ids = []
                    for item in raw_value:
                        if isinstance(item, int):
                            source_child_ids.append(item)
                        elif isinstance(item, (list, tuple)) and len(item) >= 1:
                            source_child_ids.append(item[0])

                    if source_child_ids:
                        task_data = {
                            'source_child_model': source_child_model,
                            'target_child_model': target_child_model,
                            'relation_field': relation_field,
                            'source_child_ids': source_child_ids,
                            'field_map_id': field_map.id,
                            # Đưa inline child field maps nếu có — engine sẽ ưu tiên dùng thay vì tìm mapping riêng
                            'child_field_maps': field_map.th_child_field_map_ids if field_map.th_child_field_map_ids else False,
                            # Cấu hình xóa bản ghi con dư thừa
                            'delete_orphans': field_map.th_o2m_delete_orphans,
                        }
                        one2many_tasks.append(task_data)
                continue

            try:
                transformed = self.th_transform_value(field_map, raw_value)
                if transformed is not None:
                    target_values[target_field_name] = transformed
            except ValidationError as ve:
                errors.append(str(ve))
            except Exception as e:
                errors.append(_(
                    'Lỗi không xác định khi xử lý trường "%s": %s'
                ) % (target_field_name, str(e)))

        return target_values, errors, one2many_tasks

    def th_commit_record(self, target_obj, values, target_id=False, dry_run=False):
        """
        Ghi một bản ghi vào model đích (Tạo mới hoặc Cập nhật), hoặc mô phỏng nếu dry_run=True.

        :param target_obj: Model instance của model đích
        :param values: Dict giá trị để .create() hoặc .write()
        :param target_id: ID của bản ghi đích cũ (nếu có để cập nhật)
        :param dry_run: Nếu True, không ghi thật vào DB
        :return: (success: bool, target_id: int or False, error_msg: str)
        """
        if dry_run:
            _logger.debug('[ConverterEngine][DRY-RUN] Giá trị dự kiến: %s', values)
            return True, target_id or False, ''

        try:
            with self.env.cr.savepoint():
                if target_id:
                    existing_record = target_obj.browse(target_id).with_context(
                        tracking_disable=True,
                        mail_notrack=True
                    )
                    if existing_record.exists():
                        existing_record.write(values)
                        return True, target_id, ''

                new_record = target_obj.with_context(
                    tracking_disable=True,
                    mail_create_nolog=True,
                    mail_notrack=True
                ).create(values)
                return True, new_record.id, ''
        except Exception as e:
            error_msg = str(e)
            _logger.error('[ConverterEngine] Lỗi ghi bản ghi (create/write): %s', error_msg)
            return False, False, error_msg

    def th_write_log(self, mapping, status, source_id, target_id=False,
                     error_msg='', dry_run=False, values_preview=None, start_date=None, relation_id=False):
        """
        Ghi nhận kết quả chuyển đổi một bản ghi vào th.converter.log.

        :param mapping: Bản ghi th.converter.mapping
        :param status: 'success', 'fail', hoặc 'skipped'
        :param source_id: ID bản ghi nguồn
        :param target_id: ID bản ghi đích (nếu thành công)
        :param error_msg: Thông báo lỗi (nếu thất bại)
        :param dry_run: Có phải lần dry-run không
        :param values_preview: Dict values dự kiến (chỉ dùng cho dry-run)
        :param start_date: Thời điểm bắt đầu xử lý bản ghi này
        :param relation_id: ID bản ghi th.converter.relation tương ứng
        """
        source_model = mapping.th_source_model_id.model
        target_model = mapping.th_target_model_id.model

        source_name = ''
        if source_id:
            try:
                source_rec = self.env[source_model].sudo().browse(source_id)
                if source_rec.exists():
                    source_name = source_rec.display_name or ''
            except Exception:
                source_name = ''

        target_name = ''
        if target_id:
            try:
                target_rec = self.env[target_model].sudo().browse(target_id)
                if target_rec.exists():
                    target_name = target_rec.display_name or ''
            except Exception:
                target_name = ''

        log_vals = {
            'mapping_id': mapping.id,
            'th_status': status,
            'th_is_dry_run': dry_run,
            'th_source_id': source_id,
            'th_source_model': source_model,
            'th_source_name': source_name,
            'th_target_id': target_id or False,
            'th_target_model': target_model,
            'th_target_name': target_name,
            'th_error_msg': error_msg or '',
            'th_start_date': start_date or fields.Datetime.now(),
            'th_end_date': fields.Datetime.now(),
            'th_values_preview': json.dumps(values_preview or {}, ensure_ascii=False, default=str, indent=4),
            'relation_id': relation_id or False,
        }
        self.env['th.converter.log'].sudo().create(log_vals)

    def th_sync_log_access_fields(self, target_model, target_id, source_record):
        """
        Đồng bộ thông tin người tạo/ngày tạo từ bản ghi nguồn sang bản ghi đích bằng câu lệnh SQL trực tiếp.
        Không sử dụng ORM để tránh bị ghi đè thông tin bởi Odoo khi lưu bản ghi.
        """
        if not target_id:
            return
            
        target_obj = self.env[target_model]
        target_table = target_obj._table
        
        create_uid = source_record.get('create_uid')
        create_date = source_record.get('create_date')
        write_uid = source_record.get('write_uid')
        write_date = source_record.get('write_date')
        
        c_uid = create_uid[0] if isinstance(create_uid, (list, tuple)) else create_uid
        w_uid = write_uid[0] if isinstance(write_uid, (list, tuple)) else write_uid
        
        updates = []
        params = []
        
        # Chỉ cập nhật các trường tồn tại trong model đích
        if c_uid and 'create_uid' in target_obj._fields:
            updates.append("create_uid = %s")
            params.append(c_uid)
        if create_date and 'create_date' in target_obj._fields:
            updates.append("create_date = %s")
            params.append(create_date)
        if w_uid and 'write_uid' in target_obj._fields:
            updates.append("write_uid = %s")
            params.append(w_uid)
        if write_date and 'write_date' in target_obj._fields:
            updates.append("write_date = %s")
            params.append(write_date)
            
        if updates:
            query = f"UPDATE {target_table} SET {', '.join(updates)} WHERE id = %s"
            params.append(target_id)
            # Chạy trực tiếp qua cursor để cập nhật dữ liệu gốc nhanh chóng
            self.env.cr.execute(query, params)

    def th_cleanup_generated_messages(self, target_model, target_id, start_date):
        """
        Xóa các tin nhắn tự động sinh ra (tracking/notification) trên bản ghi đích trong quá trình chuyển đổi.
        """
        if not target_id or not start_date:
            return
        # Tìm và xóa các bản ghi tin nhắn hệ thống tạo tự động mà không bị chặn phân quyền
        generated_messages = self.env['mail.message'].sudo().search([
            ('model', '=', target_model),
            ('res_id', '=', target_id),
            ('create_date', '>=', start_date)
        ])
        if generated_messages:
            generated_messages.unlink()

    def th_sync_attachments_and_chatter(self, source_model, target_model, source_id, target_id, field_maps=None, mapping=None):
        """
        Chuyển giao hoặc sao chép tin nhắn chatter và file đính kèm từ nguồn sang đích,
        đồng thời cập nhật thông tin trong các bản ghi mail.tracking.value cho khớp với model đích.

        :param source_model: Tên model nguồn (str)
        :param target_model: Tên model đích (str)
        :param source_id: ID bản ghi nguồn (int)
        :param target_id: ID bản ghi đích (int)
        :param field_maps: Danh sách th.converter.field_map hoặc th.converter.child_field_map để ánh xạ tracking
        :param mapping: Bản ghi cấu hình mapping th.converter.mapping (nếu có)
        """
        # Xác định cấu hình cho phép tạo mới hay di chuyển chatter.
        th_create_chatter = True
        if mapping and 'th_create_chatter_on_sync' in mapping._fields:
            th_create_chatter = mapping.th_create_chatter_on_sync

        # Cho phép tạo mới
        if th_create_chatter:
            attachment_map = {}
            attachments = self.env['ir.attachment'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            for att in attachments:
                att_copy = att.copy({
                    'res_model': target_model,
                    'res_id': target_id
                })
                attachment_map[att.id] = att_copy.id

            # Sắp xếp tăng dần theo ID để xử lý tin nhắn cha trước, tin nhắn con sau
            messages = self.env['mail.message'].sudo().search([
                ('model', '=', source_model),
                ('res_id', '=', source_id)
            ], order='id asc')

            if messages:
                message_map = {} # Ánh xạ ID tin nhắn cũ sang ID tin nhắn mới để giữ cấu trúc cha - con

                # Xác định subtype tương ứng trên model đích
                th_mt_note = self.env.ref('mail.mt_note', raise_if_not_found=False)
                th_mt_comment = self.env.ref('mail.mt_comment', raise_if_not_found=False)
                th_default_fallback_subtype = th_mt_note or th_mt_comment

                th_subtype_ids = messages.mapped('subtype_id')
                subtype_mapping = {}
                for th_subtype in th_subtype_ids:
                    if th_subtype.res_model and th_subtype.res_model != target_model:
                        th_target_subtype = self.env['mail.message.subtype'].sudo().search([
                            ('res_model', '=', target_model),
                            ('name', '=', th_subtype.name)
                        ], limit=1)
                        if not th_target_subtype:
                            th_target_subtype = self.env['mail.message.subtype'].sudo().create({
                                'name': th_subtype.name,
                                'res_model': target_model,
                                'default': th_subtype.default,
                                'sequence': th_subtype.sequence,
                                'hidden': th_subtype.hidden,
                                'description': th_subtype.description,
                                'internal': th_subtype.internal,
                            })
                        subtype_mapping[th_subtype.id] = th_target_subtype.id
                    else:
                        subtype_mapping[th_subtype.id] = th_subtype.id

                for msg in messages:
                    parent_id_new = message_map.get(msg.parent_id.id, False) if msg.parent_id else False
                    new_subtype_id = subtype_mapping.get(msg.subtype_id.id) if msg.subtype_id else False

                    msg_vals = {
                        'subject': msg.subject,
                        'body': msg.body,
                        'date': msg.date,
                        'email_from': msg.email_from,
                        'reply_to': msg.reply_to,
                        'author_id': msg.author_id.id,
                        'model': target_model,
                        'res_id': target_id,
                        'subtype_id': new_subtype_id,
                        'message_type': msg.message_type,
                        'parent_id': parent_id_new,
                    }

                    # Xử lý các file đính kèm của tin nhắn chatter này
                    new_attachment_ids = []
                    for att in msg.attachment_ids:
                        if att.res_model == 'mail.message' and att.res_id == msg.id:
                            # Sao chép file đính kèm liên quan riêng tới tin nhắn này
                            att_copy = att.copy({
                                'res_model': 'mail.message',
                                'res_id': 0 
                            })
                            new_attachment_ids.append((4, att_copy.id))
                        elif att.res_model == source_model and att.res_id == source_id:
                            # Sử dụng file đính kèm đã sao chép của bản ghi
                            new_att_id = attachment_map.get(att.id)
                            if new_att_id:
                                new_attachment_ids.append((4, new_att_id))
                            else:
                                att_copy = att.copy({
                                    'res_model': target_model,
                                    'res_id': target_id
                                })
                                attachment_map[att.id] = att_copy.id
                                new_attachment_ids.append((4, att_copy.id))
                        else:
                            new_attachment_ids.append((4, att.id))

                    if new_attachment_ids:
                        msg_vals['attachment_ids'] = new_attachment_ids

                    new_msg = self.env['mail.message'].sudo().create(msg_vals)
                    message_map[msg.id] = new_msg.id

                    # Cập nhật lại res_id cho các file đính kèm của tin nhắn mới
                    for att_conn in new_msg.attachment_ids:
                        if att_conn.res_model == 'mail.message' and att_conn.res_id == 0:
                            att_conn.write({'res_id': new_msg.id})

                    # Sao chép các thông tin tracking value liên quan tới tin nhắn này
                    if field_maps:
                        tracking_values = self.env['mail.tracking.value'].sudo().search([
                            ('mail_message_id', '=', msg.id)
                        ])
                        for track in tracking_values:
                            if not track.field:
                                continue
                            field_map = field_maps.filtered(
                                lambda fm: fm.th_source_field_id and fm.th_source_field_id.name == track.field.name
                            )
                            if not field_map:
                                continue

                            target_field = field_map.th_target_field_id
                            track_vals = {
                                'mail_message_id': new_msg.id,
                                'field': target_field.id,
                                'field_desc': target_field.field_description or track.field_desc,
                                'old_value_char': track.old_value_char,
                                'new_value_char': track.new_value_char,
                                'old_value_integer': track.old_value_integer,
                                'new_value_integer': track.new_value_integer,
                                'old_value_float': track.old_value_float,
                                'new_value_float': track.new_value_float,
                                'old_value_monetary': track.old_value_monetary,
                                'new_value_monetary': track.new_value_monetary,
                                'old_value_datetime': track.old_value_datetime,
                                'new_value_datetime': track.new_value_datetime,
                                'old_value_text': track.old_value_text,
                                'new_value_text': track.new_value_text,
                            }

                            # Nếu là Many2one, ánh xạ ID nguồn sang ID đích
                            if target_field.ttype == 'many2one' and target_field.relation:
                                source_comodel = field_map.th_source_field_id.relation if field_map.th_source_field_id else False
                                target_comodel = target_field.relation

                                if source_comodel and target_comodel:
                                    comodel_mappings = self.env['th.converter.mapping'].sudo().search([
                                        ('th_source_model_id.model', '=', source_comodel),
                                        ('th_target_model_id.model', '=', target_comodel),
                                    ])

                                    if track.old_value_integer:
                                        rel_old = self.env['th.converter.relation'].sudo().search([
                                            ('th_source_id', '=', track.old_value_integer),
                                            ('mapping_id', 'in', comodel_mappings.ids)
                                        ], limit=1)
                                        if rel_old:
                                            track_vals['old_value_integer'] = rel_old.th_target_id
                                            dest_rec = self.env[target_comodel].sudo().browse(rel_old.th_target_id)
                                            if dest_rec.exists():
                                                track_vals['old_value_char'] = dest_rec.display_name

                                    if track.new_value_integer:
                                        rel_new = self.env['th.converter.relation'].sudo().search([
                                            ('th_source_id', '=', track.new_value_integer),
                                            ('mapping_id', 'in', comodel_mappings.ids)
                                        ], limit=1)
                                        if rel_new:
                                            track_vals['new_value_integer'] = rel_new.th_target_id
                                            dest_rec = self.env[target_comodel].sudo().browse(rel_new.th_target_id)
                                            if dest_rec.exists():
                                                track_vals['new_value_char'] = dest_rec.display_name

                            self.env['mail.tracking.value'].sudo().create(track_vals)

            # Sao chép các hoạt động (mail.activity)
            activities = self.env['mail.activity'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if activities:
                target_model_rec = self.env['ir.model'].sudo().search([('model', '=', target_model)], limit=1)
                if target_model_rec:
                    for act in activities:
                        act.copy({
                            'res_model_id': target_model_rec.id,
                            'res_id': target_id
                        })

            # Sao chép người theo dõi (mail.followers)
            followers = self.env['mail.followers'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if followers:
                existing_followers = self.env['mail.followers'].sudo().search([
                    ('res_model', '=', target_model),
                    ('res_id', '=', target_id)
                ])
                existing_partner_ids = existing_followers.mapped('partner_id.id')
                for follower in followers:
                    if follower.partner_id.id not in existing_partner_ids:
                        follower.copy({
                            'res_model': target_model,
                            'res_id': target_id
                        })

            # Sao chép thư mail.mail
            mails = self.env['mail.mail'].sudo().search([
                ('model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            for mail in mails:
                mail.copy({
                    'model': target_model,
                    'res_id': target_id
                })

            # Sao chép đánh giá rating.rating
            if 'rating.rating' in self.env:
                ratings = self.env['rating.rating'].sudo().search([
                    ('res_model', '=', source_model),
                    ('res_id', '=', source_id)
                ])
                if ratings:
                    target_model_rec = self.env['ir.model'].sudo().search([('model', '=', target_model)], limit=1)
                    if target_model_rec:
                        for rating in ratings:
                            rating.copy({
                                'res_model_id': target_model_rec.id,
                                'res_id': target_id
                            })

        else:
            # chuyển đổi không sao chép chatter và các thư liên quan
            # Tìm kiếm và chuyển đổi model/res_id của các tin nhắn chatter cũ
            messages = self.env['mail.message'].sudo().search([
                ('model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if messages:
                messages.write({
                    'model': target_model,
                    'res_id': target_id
                })

                # Đồng bộ subtype của tin nhắn chatter từ model nguồn sang model đích
                th_mt_note = self.env.ref('mail.mt_note', raise_if_not_found=False)
                th_mt_comment = self.env.ref('mail.mt_comment', raise_if_not_found=False)
                th_default_fallback_subtype = th_mt_note or th_mt_comment

                th_subtype_ids = messages.mapped('subtype_id')
                for th_subtype in th_subtype_ids:
                    if th_subtype.res_model and th_subtype.res_model != target_model:
                        # Tìm subtype tương ứng trên model đích có cùng tên
                        th_target_subtype = self.env['mail.message.subtype'].sudo().search([
                            ('res_model', '=', target_model),
                            ('name', '=', th_subtype.name)
                        ], limit=1)
                        if not th_target_subtype:
                            # Nếu không có tạo mới bản ghi subtype sang model đích
                            th_target_subtype = self.env['mail.message.subtype'].sudo().create({
                                'name': th_subtype.name,
                                'res_model': target_model,
                                'default': th_subtype.default,
                                'sequence': th_subtype.sequence,
                                'hidden': th_subtype.hidden,
                                'description': th_subtype.description,
                                'internal': th_subtype.internal,
                            })

                        if th_target_subtype:
                            # Cập nhật hàng loạt tin nhắn có subtype cũ sang subtype mới
                            th_messages_to_update = messages.filtered(lambda m: m.subtype_id == th_subtype)
                            if th_messages_to_update:
                                th_messages_to_update.write({'subtype_id': th_target_subtype.id})

                # Cập nhật thông tin tracking values liên quan đến các tin nhắn đã chuyển đổi
                if field_maps:
                    tracking_values = self.env['mail.tracking.value'].sudo().search([
                        ('mail_message_id', 'in', messages.ids)
                    ])
                    for track in tracking_values:
                        if not track.field:
                            continue
                        field_map = field_maps.filtered(
                            lambda fm: fm.th_source_field_id and fm.th_source_field_id.name == track.field.name
                        )
                        if not field_map:
                            continue

                        target_field = field_map.th_target_field_id
                        vals = {
                            'field': target_field.id,
                            'field_desc': target_field.field_description or track.field_desc,
                        }

                        # Nếu là Many2one, ánh xạ ID nguồn sang ID đích
                        if target_field.ttype == 'many2one' and target_field.relation:
                            source_comodel = field_map.th_source_field_id.relation if field_map.th_source_field_id else False
                            target_comodel = target_field.relation

                            if source_comodel and target_comodel:
                                # Tìm mapping cho cặp comodel này để tra cứu relation
                                comodel_mappings = self.env['th.converter.mapping'].sudo().search([
                                    ('th_source_model_id.model', '=', source_comodel),
                                    ('th_target_model_id.model', '=', target_comodel),
                                ])

                                # Ánh xạ old_value_integer
                                if track.old_value_integer:
                                    # Cần sudo() để tra cứu bảng quan hệ hệ thống
                                    rel_old = self.env['th.converter.relation'].sudo().search([
                                        ('th_source_id', '=', track.old_value_integer),
                                        ('mapping_id', 'in', comodel_mappings.ids)
                                    ], limit=1)
                                    if rel_old:
                                        vals['old_value_integer'] = rel_old.th_target_id
                                        # Cập nhật tên hiển thị của bản ghi đích
                                        dest_rec = self.env[target_comodel].sudo().browse(rel_old.th_target_id)
                                        if dest_rec.exists():
                                            vals['old_value_char'] = dest_rec.display_name

                                # Ánh xạ new_value_integer
                                if track.new_value_integer:
                                    # Cần sudo() để tra cứu bảng quan hệ hệ thống
                                    rel_new = self.env['th.converter.relation'].sudo().search([
                                        ('th_source_id', '=', track.new_value_integer),
                                        ('mapping_id', 'in', comodel_mappings.ids)
                                    ], limit=1)
                                    if rel_new:
                                        vals['new_value_integer'] = rel_new.th_target_id
                                        # Cập nhật tên hiển thị của bản ghi đích
                                        dest_rec = self.env[target_comodel].sudo().browse(rel_new.th_target_id)
                                        if dest_rec.exists():
                                            vals['new_value_char'] = dest_rec.display_name

                        track.write(vals)

            # Di chuyển các file đính kèm của bản ghi nguồn sang bản ghi đích
            attachments = self.env['ir.attachment'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if attachments:
                attachments.write({
                    'res_model': target_model,
                    'res_id': target_id
                })

            # Chuyển giao các hoạt động (mail.activity) từ bản ghi nguồn sang bản ghi đích
            activities = self.env['mail.activity'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if activities:
                target_model_rec = self.env['ir.model'].sudo().search([('model', '=', target_model)], limit=1)
                if target_model_rec:
                    activities.write({
                        'res_model_id': target_model_rec.id,
                        'res_id': target_id
                    })

            # Chuyển giao người theo dõi (mail.followers) từ bản ghi nguồn sang bản ghi đích
            followers = self.env['mail.followers'].sudo().search([
                ('res_model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if followers:
                existing_followers = self.env['mail.followers'].sudo().search([
                    ('res_model', '=', target_model),
                    ('res_id', '=', target_id)
                ])
                existing_partner_ids = existing_followers.mapped('partner_id.id')
                for follower in followers:
                    if follower.partner_id.id in existing_partner_ids:
                        follower.unlink()
                    else:
                        follower.write({
                            'res_model': target_model,
                            'res_id': target_id
                        })

            # Chuyển đổi thư mail.mail
            mails = self.env['mail.mail'].sudo().search([
                ('model', '=', source_model),
                ('res_id', '=', source_id)
            ])
            if mails:
                mails.write({
                    'model': target_model,
                    'res_id': target_id
                })

            # Chuyển đổi đánh giá rating.rating
            if 'rating.rating' in self.env:
                ratings = self.env['rating.rating'].sudo().search([
                    ('res_model', '=', source_model),
                    ('res_id', '=', source_id)
                ])
                if ratings:
                    target_model_rec = self.env['ir.model'].sudo().search([('model', '=', target_model)], limit=1)
                    if target_model_rec:
                        ratings.write({
                            'res_model_id': target_model_rec.id,
                            'res_id': target_id
                        })

    def _th_build_child_values(self, child_field_maps, source_record, skip_fields=None):
        """
        Xây dựng dict values cho bản ghi con từ inline child field maps.
        Tương tự th_build_target_values nhưng dùng th.converter.child_field_map thay vì mapping riêng.

        :param child_field_maps: Recordset th.converter.child_field_map
        :param source_record: Dict từ search_read của model con nguồn
        :param skip_fields: List tên trường đích cần bỏ qua
        :return: (dict values, list lỗi)
        """
        target_values = {}
        errors = []
        skip_fields = skip_fields or []

        sorted_maps = child_field_maps.sorted('sequence')

        for cfm in sorted_maps:
            if not cfm.th_target_field_id:
                continue

            target_field_name = cfm.th_target_field_id.name

            if target_field_name in skip_fields:
                continue
            # Bỏ qua các trường hệ thống
            if target_field_name in (
                'id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update',
                'message_follower_ids', 'message_ids', 'message_partner_ids', 'message_main_attachment_id',
                'message_has_error', 'message_has_error_counter', 'message_needaction', 'message_needaction_counter',
                'message_unread', 'message_unread_counter', 'message_attachment_count',
                'activity_ids', 'activity_state', 'activity_user_id', 'activity_type_id', 'activity_type_icon',
                'activity_summary', 'activity_date_deadline', 'activity_exception_decoration', 'activity_exception_icon',
                'website_message_ids'
            ):
                continue

            source_field_name = cfm.th_source_field_id.name if cfm.th_source_field_id else None
            raw_value = source_record.get(source_field_name) if source_field_name else None

            # Bỏ qua trường one2many/many2many con (không hỗ trợ lồng sâu hơn 1 cấp)
            target_ttype = cfm.th_target_field_id.ttype
            if target_ttype in ('one2many',):
                continue

            try:
                # Tái sử dụng th_transform_value bằng cách tạo đối tượng giả field_map
                # vì child_field_map có cùng cấu trúc cần thiết
                transformed = self.th_transform_value(cfm, raw_value)
                if transformed is not None:
                    target_values[target_field_name] = transformed
            except ValidationError as ve:
                errors.append(str(ve))
            except Exception as e:
                errors.append(_(
                    'Lỗi xử lý trường con "%s": %s'
                ) % (target_field_name, str(e)))

        return target_values, errors

    def _th_sync_one2many_records(self, mapping, parent_source_id, parent_target_id, task, dry_run=False):
        """
        Đồng bộ bản ghi con One2Many.
        Ưu tiên dùng inline child field maps (nếu có) → fallback sang tìm mapping riêng.

        :param mapping: Bản ghi th.converter.mapping (mapping cha)
        :param parent_source_id: ID bản ghi cha nguồn
        :param parent_target_id: ID bản ghi cha đích
        :param task: Dict chứa: source_child_model, target_child_model, relation_field,
                     source_child_ids, child_field_maps, delete_orphans
        :param dry_run: Chế độ mô phỏng không ghi thật DB
        :return: List các chuỗi lỗi/cảnh báo
        """
        errors_to_return = []

        child_field_maps = task.get('child_field_maps')
        use_inline = bool(child_field_maps)
        delete_orphans = task.get('delete_orphans', True)

        # Nếu không có inline config → fallback tìm mapping riêng (backward compatible)
        child_mapping = False
        if not use_inline:
            child_mapping = self.env['th.converter.mapping'].sudo().search([
                ('th_source_model_id.model', '=', task['source_child_model']),
                ('th_target_model_id.model', '=', task['target_child_model']),
                ('th_state', 'in', ('active', 'draft')),
            ], limit=1)

            if not child_mapping:
                warn_msg = (
                    f'[Cảnh báo One2many] Không tìm thấy cấu hình Mapping '
                    f'cho model con: "{task["source_child_model"]}" -> "{task["target_child_model"]}". '
                    f'Vui lòng cấu hình trường con inline hoặc tạo mapping riêng.'
                )
                _logger.warning('[ConverterEngine] %s', warn_msg)
                errors_to_return.append(warn_msg)
                return errors_to_return

        relation_field = task['relation_field']

        # Xác định mapping_id cho việc tạo/tra cứu relation
        # Khi dùng inline: dùng mapping cha để lưu relation con (với prefix source_child_model)
        if use_inline:
            # Tìm hoặc tạo mapping "ảo" cho cặp model con để lưu relation
            relation_mapping = self.env['th.converter.mapping'].sudo().search([
                ('th_source_model_id.model', '=', task['source_child_model']),
                ('th_target_model_id.model', '=', task['target_child_model']),
            ], limit=1)
            if not relation_mapping:
                # Tạo mapping ảo (trạng thái archived) chỉ để lưu relation, không chạy riêng
                source_model_rec = self.env['ir.model'].sudo().search([
                    ('model', '=', task['source_child_model'])
                ], limit=1)
                target_model_rec = self.env['ir.model'].sudo().search([
                    ('model', '=', task['target_child_model'])
                ], limit=1)
                if source_model_rec and target_model_rec:
                    relation_mapping = self.env['th.converter.mapping'].sudo().create({
                        'name': f'[Auto] {task["source_child_model"]} -> {task["target_child_model"]}',
                        'th_source_model_id': source_model_rec.id,
                        'th_target_model_id': target_model_rec.id,
                        'th_state': 'archived',
                        'th_description': 'Mapping tự động tạo để lưu quan hệ ID cho bản ghi con (inline child field map).',
                    })
                else:
                    _logger.error(
                        '[ConverterEngine] Không tìm thấy ir.model cho %s hoặc %s',
                        task['source_child_model'], task['target_child_model']
                    )
                    errors_to_return.append(
                        f'Không tìm thấy model: {task["source_child_model"]} hoặc {task["target_child_model"]}'
                    )
                    return errors_to_return
        else:
            relation_mapping = child_mapping

        # Lấy danh sách trường nguồn cần đọc cho bản ghi con
        if use_inline:
            child_source_fields = [
                cfm.th_source_field_id.name
                for cfm in child_field_maps
                if cfm.th_source_field_id
            ]
        else:
            child_source_fields = [
                fm.th_source_field_id.name
                for fm in child_mapping.th_field_map_ids
                if fm.th_source_field_id
            ]
        if 'id' not in child_source_fields:
            child_source_fields = ['id'] + child_source_fields

        # Tự động thêm các trường log access của bản ghi con nguồn nếu có
        child_source_obj = self.env[task['source_child_model']].sudo()
        for f in ['create_uid', 'create_date', 'write_uid', 'write_date']:
            if f in child_source_obj._fields and f not in child_source_fields:
                child_source_fields.append(f)

        # Đọc tất cả bản ghi con nguồn theo IDs
        child_records = self.env[task['source_child_model']].sudo().search_read(
            [('id', 'in', task['source_child_ids'])],
            child_source_fields
        )

        # Tìm và xóa bản ghi con đích dư thừa (nếu cấu hình cho phép)
        if delete_orphans:
            existing_child_dest = self.env[task['target_child_model']].sudo().search([
                (relation_field, '=', parent_target_id)
            ])
            active_relations = self.env['th.converter.relation'].sudo().search([
                ('mapping_id', '=', relation_mapping.id),
                ('th_source_id', 'in', task['source_child_ids']),
                ('th_target_id', 'in', existing_child_dest.ids)
            ])
            keep_target_ids = active_relations.mapped('th_target_id')
            dest_to_remove = existing_child_dest.filtered(lambda r: r.id not in keep_target_ids)
            if dest_to_remove:
                if dry_run:
                    _logger.info(
                        '[ConverterEngine][DRY-RUN] Sẽ xóa %s bản ghi con dư thừa của model %s liên kết với cha ID %s',
                        len(dest_to_remove), task['target_child_model'], parent_target_id
                    )
                else:
                    _logger.info(
                        '[ConverterEngine] Xóa %s bản ghi con dư thừa của model %s liên kết với cha ID %s',
                        len(dest_to_remove), task['target_child_model'], parent_target_id
                    )
                    dest_to_remove.sudo().unlink()

        # Tìm relation hiện có
        existing_relations_map = {}
        all_relations = self.env['th.converter.relation'].sudo().search([
            ('mapping_id', '=', relation_mapping.id),
            ('th_source_id', 'in', task['source_child_ids']),
        ])
        for rel in all_relations:
            existing_relations_map[rel.th_source_id] = rel

        records_to_update = []
        records_to_create = []

        for child_record in child_records:
            child_source_id = child_record.get('id')
            child_relation = existing_relations_map.get(child_source_id)
            child_target_id = False

            if child_relation:
                if self.env[task['target_child_model']].sudo().browse(child_relation.th_target_id).exists():
                    child_target_id = child_relation.th_target_id

            if child_target_id:
                records_to_update.append((child_record, child_target_id, child_relation))
            else:
                records_to_create.append((child_record, child_relation))

        # --- Xử lý UPDATE từng bản ghi đã tồn tại ---
        for child_record, child_target_id, child_relation in records_to_update:
            child_source_id = child_record.get('id')
            start_date = fields.Datetime.now()

            try:
                if use_inline:
                    child_target_values, child_errors = self._th_build_child_values(
                        child_field_maps, child_record,
                        skip_fields=[relation_field]
                    )
                else:
                    child_target_values, child_errors, _ = self.th_build_target_values(
                        child_mapping, child_record,
                        skip_fields=[relation_field]
                    )
            except Exception as e:
                err_msg = f'[Lỗi One2many] Dòng con ID {child_source_id} thất bại khi build values (update): {str(e)}'
                errors_to_return.append(err_msg)
                self.th_write_log(
                    mapping=relation_mapping, status='fail', source_id=child_source_id,
                    error_msg=str(e), dry_run=dry_run, start_date=start_date,
                    relation_id=child_relation.id if child_relation else False
                )
                continue

            if child_errors:
                err_msg = f'[Lỗi One2many] Dòng con ID {child_source_id} có lỗi kiểm tra: {", ".join(child_errors)}'
                errors_to_return.append(err_msg)
                self.th_write_log(
                    mapping=relation_mapping, status='fail', source_id=child_source_id,
                    error_msg='\n'.join(child_errors), dry_run=dry_run, start_date=start_date,
                    relation_id=child_relation.id if child_relation else False
                )
                continue

            child_target_values[relation_field] = parent_target_id

            child_success, committed_child_target_id, child_error_msg = self.th_commit_record(
                self.env[task['target_child_model']],
                child_target_values,
                target_id=child_target_id,
                dry_run=dry_run
            )

            log_child_relation_id = child_relation.id if child_relation else False
            if child_success and not dry_run and committed_child_target_id:
                if child_relation and child_relation.th_target_id != committed_child_target_id:
                    child_relation.write({'th_target_id': committed_child_target_id})
                
                # Đồng bộ thông tin người tạo/ngày tạo từ bản ghi nguồn con
                self.th_sync_log_access_fields(task['target_child_model'], committed_child_target_id, child_record)

                # Đồng bộ chatter cũ
                if not use_inline and child_mapping:
                    self.th_sync_attachments_and_chatter(
                        source_model=task['source_child_model'],
                        target_model=task['target_child_model'],
                        source_id=child_source_id,
                        target_id=committed_child_target_id,
                        field_maps=child_mapping.th_field_map_ids,
                        mapping=child_mapping
                    )
                elif use_inline and child_field_maps:
                    self.th_sync_attachments_and_chatter(
                        source_model=task['source_child_model'],
                        target_model=task['target_child_model'],
                        source_id=child_source_id,
                        target_id=committed_child_target_id,
                        field_maps=child_field_maps,
                        mapping=mapping
                    )
                
                # Dọn dẹp tin nhắn tracking rác tự động tạo ra trong quá trình cập nhật bản ghi con
                self.th_cleanup_generated_messages(task['target_child_model'], committed_child_target_id, start_date)
            elif not child_success:
                err_msg = f'[Lỗi One2many] Dòng con ID {child_source_id} cập nhật thất bại: {child_error_msg}'
                errors_to_return.append(err_msg)

            self.th_write_log(
                mapping=relation_mapping,
                status='success' if child_success else 'fail',
                source_id=child_source_id,
                target_id=committed_child_target_id,
                error_msg=child_error_msg,
                dry_run=dry_run,
                values_preview=child_target_values,
                start_date=start_date,
                relation_id=log_child_relation_id
            )

        # --- Xử lý CREATE bản ghi mới ---
        if records_to_create:
            batch_vals_list = []
            batch_meta = []
            batch_errors_meta = []

            for child_record, child_relation in records_to_create:
                child_source_id = child_record.get('id')
                start_date = fields.Datetime.now()

                try:
                    if use_inline:
                        child_target_values, child_errors = self._th_build_child_values(
                            child_field_maps, child_record,
                            skip_fields=[relation_field]
                        )
                    else:
                        child_target_values, child_errors, _ = self.th_build_target_values(
                            child_mapping, child_record,
                            skip_fields=[relation_field]
                        )
                except Exception as e:
                    err_msg = f'[Lỗi One2many] Dòng con ID {child_source_id} thất bại khi build values (create): {str(e)}'
                    errors_to_return.append(err_msg)
                    batch_errors_meta.append((child_source_id, child_relation, str(e), start_date))
                    continue

                if child_errors:
                    err_msg = f'[Lỗi One2many] Dòng con ID {child_source_id} có lỗi kiểm tra: {", ".join(child_errors)}'
                    errors_to_return.append(err_msg)
                    batch_errors_meta.append((child_source_id, child_relation, '\n'.join(child_errors), start_date))
                    continue

                # Gán trường M2O ngược về cha đích
                child_target_values[relation_field] = parent_target_id
                batch_vals_list.append(child_target_values)
                batch_meta.append((child_source_id, child_target_values, child_relation, start_date))

            # Ghi log lỗi cho các bản ghi build thất bại
            for child_source_id, child_relation, err_msg_str, start_date in batch_errors_meta:
                self.th_write_log(
                    mapping=relation_mapping, status='fail', source_id=child_source_id,
                    error_msg=err_msg_str, dry_run=dry_run, start_date=start_date,
                    relation_id=child_relation.id if child_relation else False
                )

            if dry_run:
                for child_source_id, child_target_values, child_relation, start_date in batch_meta:
                    self.th_write_log(
                        mapping=relation_mapping, status='success', source_id=child_source_id,
                        error_msg='', dry_run=True, values_preview=child_target_values,
                        start_date=start_date,
                        relation_id=child_relation.id if child_relation else False
                    )
            elif batch_vals_list:
                try:
                    with self.env.cr.savepoint():
                        new_child_records = self.env[task['target_child_model']].with_context(
                            tracking_disable=True,
                            mail_create_nolog=True,
                            mail_notrack=True
                        ).sudo().create(batch_vals_list)

                        for i, (child_source_id, child_target_values, child_relation, start_date) in enumerate(batch_meta):
                            new_child_id = new_child_records[i].id if i < len(new_child_records) else False

                            log_child_relation_id = False
                            if new_child_id:
                                if child_relation:
                                    child_relation.sudo().write({'th_target_id': new_child_id})
                                    log_child_relation_id = child_relation.id
                                else:
                                    # Tạo quan hệ id để ánh xạ dữ liệu sau này
                                    # Cần sudo() vì thao tác này cập nhật bảng hệ thống relation của converter
                                    new_rel = self.env['th.converter.relation'].sudo().create({
                                        'mapping_id': relation_mapping.id,
                                        'th_source_id': child_source_id,
                                        'th_target_id': new_child_id,
                                    })
                                    log_child_relation_id = new_rel.id
                                
                                # Tìm child_record gốc để gán log access
                                child_rec_orig = next((item[0] for item in records_to_create if item[0].get('id') == child_source_id), {})
                                # Đồng bộ thông tin người tạo/ngày tạo từ bản ghi nguồn con
                                self.th_sync_log_access_fields(task['target_child_model'], new_child_id, child_rec_orig)

                                # Đồng bộ chatter cũ
                                if not use_inline and child_mapping:
                                    self.th_sync_attachments_and_chatter(
                                        source_model=task['source_child_model'],
                                        target_model=task['target_child_model'],
                                        source_id=child_source_id,
                                        target_id=new_child_id,
                                        field_maps=child_mapping.th_field_map_ids,
                                        mapping=child_mapping
                                    )
                                elif use_inline and child_field_maps:
                                    self.th_sync_attachments_and_chatter(
                                        source_model=task['source_child_model'],
                                        target_model=task['target_child_model'],
                                        source_id=child_source_id,
                                        target_id=new_child_id,
                                        field_maps=child_field_maps,
                                        mapping=mapping
                                    )
                                
                                # Dọn dẹp tin nhắn tracking rác tự động tạo ra trong quá trình tạo mới bản ghi con
                                self.th_cleanup_generated_messages(task['target_child_model'], new_child_id, start_date)

                            self.th_write_log(
                                mapping=relation_mapping,
                                status='success' if new_child_id else 'fail',
                                source_id=child_source_id,
                                target_id=new_child_id,
                                error_msg='' if new_child_id else 'Không lấy được ID sau khi batch create',
                                dry_run=False,
                                values_preview=child_target_values,
                                start_date=start_date,
                                relation_id=log_child_relation_id
                            )

                except Exception as e:
                    _logger.warning(
                        '[ConverterEngine] Batch create con thất bại (%s), chuyển sang tạo từng bản ghi: %s',
                        task['target_child_model'], str(e)
                    )
                    for child_source_id, child_target_values, child_relation, start_date in batch_meta:
                        child_success, committed_child_target_id, child_error_msg = self.th_commit_record(
                            self.env[task['target_child_model']],
                            child_target_values,
                            target_id=False,
                            dry_run=False
                        )
                        log_child_relation_id = False
                        if child_success and committed_child_target_id:
                            if child_relation:
                                child_relation.sudo().write({'th_target_id': committed_child_target_id})
                                log_child_relation_id = child_relation.id
                            else:
                                # Tạo quan hệ id để ánh xạ dữ liệu sau này
                                # Cần sudo() vì thao tác này cập nhật bảng hệ thống relation của converter
                                new_rel = self.env['th.converter.relation'].sudo().create({
                                    'mapping_id': relation_mapping.id,
                                    'th_source_id': child_source_id,
                                    'th_target_id': committed_child_target_id,
                                })
                                log_child_relation_id = new_rel.id
                            
                            # Đồng bộ thông tin người tạo/ngày tạo từ bản ghi nguồn con
                            child_rec_orig = next((item[0] for item in records_to_create if item[0].get('id') == child_source_id), {})
                            self.th_sync_log_access_fields(task['target_child_model'], committed_child_target_id, child_rec_orig)

                            # Đồng bộ chatter cũ
                            if not use_inline and child_mapping:
                                self.th_sync_attachments_and_chatter(
                                    source_model=task['source_child_model'],
                                    target_model=task['target_child_model'],
                                    source_id=child_source_id,
                                    target_id=committed_child_target_id,
                                    field_maps=child_mapping.th_field_map_ids,
                                    mapping=child_mapping
                                )
                            elif use_inline and child_field_maps:
                                self.th_sync_attachments_and_chatter(
                                    source_model=task['source_child_model'],
                                    target_model=task['target_child_model'],
                                    source_id=child_source_id,
                                    target_id=committed_child_target_id,
                                    field_maps=child_field_maps,
                                    mapping=mapping
                                )
                            
                            # Dọn dẹp tin nhắn tracking rác tự động tạo ra trong quá trình tạo mới bản ghi con
                            self.th_cleanup_generated_messages(task['target_child_model'], committed_child_target_id, start_date)
                        elif not child_success:
                            errors_to_return.append(
                                f'[Lỗi One2many] Dòng con ID {child_source_id} tạo mới thất bại: {child_error_msg}'
                            )

                        self.th_write_log(
                            mapping=relation_mapping,
                            status='success' if child_success else 'fail',
                            source_id=child_source_id,
                            target_id=committed_child_target_id,
                            error_msg=child_error_msg,
                            dry_run=False,
                            values_preview=child_target_values,
                            start_date=start_date,
                            relation_id=log_child_relation_id
                        )

        return errors_to_return

    def _th_trigger_next_converter_line(self, converter_run_id, dry_run=False):
        """
        Kích hoạt chạy cấu hình mapping tiếp theo trong chuỗi tuần tự của bộ chuyển đổi dữ liệu.
        """
        if not converter_run_id or dry_run:
            return
            
        converter = self.env['th.data.converter'].sudo().browse(converter_run_id)
        if converter.exists() and converter.th_state == 'running':
            current_line = converter.th_current_line_id
            if current_line:
                current_line.write({'th_state': 'done'})

            next_line = self.env['th.data.converter.line'].sudo().search([
                ('converter_id', '=', converter.id),
                ('th_state', '=', 'draft')
            ], order='sequence asc, id asc', limit=1)

            if next_line:
                converter.write({
                    'th_current_line_id': next_line.id,
                })
                next_line.write({'th_state': 'running'})
                next_mapping = next_line.mapping_id
                _logger.info(
                    '[ConverterEngine] Bộ chuyển đổi %s: Kích hoạt dòng tiếp theo: %s (mapping: %s)',
                    converter.name, next_line.id, next_mapping.name
                )
                next_mapping.with_delay(
                    description=f'Chuyển đổi dữ liệu: {next_mapping.name} (Bộ chuyển đổi: {converter.name})',
                    priority=10,
                ).th_run_batch(
                    mapping_id=next_mapping.id,
                    offset=next_mapping.th_start_offset,
                    processed_count=0,
                    dry_run=False,
                    converter_run_id=converter.id
                )
            else:
                converter.write({
                    'th_state': 'done',
                    'th_current_line_id': False,
                    'th_last_run_date': fields.Datetime.now(),
                })
                _logger.info('[ConverterEngine] Bộ chuyển đổi %s đã hoàn thành tất cả cấu hình.', converter.name)

    def th_run_batch(self, mapping_id, offset=0, processed_count=0, dry_run=False, converter_run_id=False):
        """
        Điều phối toàn bộ luồng chuyển đổi theo batch bằng cơ chế đệ quy Queue Job.
        Mỗi lần gọi chỉ xử lý duy nhất 1 batch, sau đó tự tạo job tiếp theo nếu cần.

        :param mapping_id: ID của th.converter.mapping
        :param offset: Vị trí bắt đầu quét dữ liệu nguồn
        :param processed_count: Tổng số bản ghi đã xử lý tích lũy trước đó
        :param dry_run: True = chế độ mô phỏng
        :param converter_run_id: ID của bộ chuyển đổi th.data.converter (nếu chạy theo cụm)
        """
        # Tìm lại bản ghi mapping trong transaction mới
        mapping = self.env['th.converter.mapping'].browse(mapping_id)
        if not mapping.exists():
            _logger.error('[ConverterEngine] Không tìm thấy mapping ID=%s', mapping_id)
            return

        # Kiểm tra nếu chạy qua bộ chuyển đổi và bộ chuyển đổi đã bị hủy
        if converter_run_id:
            converter = self.env['th.data.converter'].sudo().browse(converter_run_id)
            if converter.exists() and converter.th_state == 'cancel':
                _logger.info('[ConverterEngine] Bộ chuyển đổi %s đã bị hủy. Dừng chạy mapping "%s".', converter.name, mapping.name)
                return

        target_model = mapping.th_target_model_id.model
        target_obj = self.env[target_model]
        batch_size = mapping.th_batch_size or 100
        sync_only_new = mapping.th_sync_only_new
        limit_run = mapping.th_limit_run_records
        if dry_run:
            limit_run = min(limit_run, 1000) if limit_run > 0 else 1000

        # Kiểm tra xem có đạt giới hạn số lượng bản ghi mỗi lần chạy không
        if limit_run > 0 and processed_count >= limit_run:
            _logger.info(
                '[ConverterEngine] Dừng đệ quy do đạt giới hạn mỗi lần chạy (%s/%s bản ghi) ở mapping "%s"',
                processed_count, limit_run, mapping.name
            )
            mapping.write({'th_last_run_date': fields.Datetime.now()})
            self._th_trigger_next_converter_line(converter_run_id, dry_run)
            return

        # Tính toán số lượng bản ghi cần xử lý trong batch này để không vượt quá giới hạn
        current_limit = batch_size
        if limit_run > 0:
            remaining = limit_run - processed_count
            if remaining <= 0:
                mapping.write({'th_last_run_date': fields.Datetime.now()})
                self._th_trigger_next_converter_line(converter_run_id, dry_run)
                return
            current_limit = min(batch_size, remaining)

        source_records = self.th_fetch_source_records(
            mapping, offset=offset, limit=current_limit, sync_only_new=sync_only_new
        )
        if not source_records:
            _logger.info('[ConverterEngine] Hoàn tất chuyển đổi mapping "%s" (Không còn dữ liệu nguồn)', mapping.name)
            mapping.write({'th_last_run_date': fields.Datetime.now()})
            self._th_trigger_next_converter_line(converter_run_id, dry_run)
            return

        _logger.info(
            '[ConverterEngine] Xử lý batch mapping "%s": offset=%s, số bản ghi=%s, tổng đã xử lý=%s/%s',
            mapping.name, offset, len(source_records), processed_count, limit_run or 'Không giới hạn'
        )

        total_success = 0
        total_fail = 0
        failed_in_batch = 0  

        for source_record in source_records:
            source_id = source_record.get('id')
            start_date = fields.Datetime.now()

            target_id = False
            relation_obj = self.env['th.converter.relation'].sudo()
            relation = relation_obj.search([
                ('mapping_id', '=', mapping.id),
                ('th_source_id', '=', source_id)
            ], limit=1)
            if relation:
                if target_obj.browse(relation.th_target_id).exists():
                    target_id = relation.th_target_id

            # Transform giá trị
            try:
                target_values, errors, one2many_tasks = self.th_build_target_values(mapping, source_record)
            except Exception as e:
                self.th_write_log(
                    mapping=mapping,
                    status='fail',
                    source_id=source_id,
                    error_msg=str(e),
                    dry_run=dry_run,
                    start_date=start_date,
                    relation_id=relation.id if relation else False,
                )
                total_fail += 1
                failed_in_batch += 1
                continue

            if errors:
                error_msg = '\n'.join(errors)
                self.th_write_log(
                    mapping=mapping,
                    status='fail',
                    source_id=source_id,
                    error_msg=error_msg,
                    dry_run=dry_run,
                    start_date=start_date,
                    relation_id=relation.id if relation else False,
                )
                total_fail += 1
                failed_in_batch += 1
                continue

            # Commit bản ghi (hoặc mô phỏng nếu dry_run)
            success, committed_target_id, error_msg = self.th_commit_record(
                target_obj, target_values, target_id=target_id, dry_run=dry_run
            )

            # Xác định relation_id và cập nhật/tạo mới relation trước khi ghi log
            log_relation_id = False
            if success:
                total_success += 1
                if not dry_run and committed_target_id:
                    if relation:
                        if relation.th_target_id != committed_target_id:
                            relation.write({'th_target_id': committed_target_id})
                        log_relation_id = relation.id
                    else:
                        new_rel = relation_obj.create({
                            'mapping_id': mapping.id,
                            'th_source_id': source_id,
                            'th_target_id': committed_target_id,
                        })
                        log_relation_id = new_rel.id

                    # Đồng bộ thông tin người tạo/ngày tạo từ bản ghi nguồn bằng SQL
                    self.th_sync_log_access_fields(target_model, committed_target_id, source_record)

                    # Đồng bộ chatter cũ và ánh xạ các tracking values tương ứng
                    self.th_sync_attachments_and_chatter(
                        source_model=mapping.th_source_model_id.model,
                        target_model=target_model,
                        source_id=source_id,
                        target_id=committed_target_id,
                        field_maps=mapping.th_field_map_ids,
                        mapping=mapping
                    )
                    
                    # Dọn dẹp tin nhắn tracking rác tự động tạo ra trong quá trình tạo/sửa bản ghi cha
                    self.th_cleanup_generated_messages(target_model, committed_target_id, start_date)
                elif dry_run:
                    if relation:
                        log_relation_id = relation.id
            else:
                total_fail += 1
                failed_in_batch += 1
                if relation:
                    log_relation_id = relation.id

            self.th_write_log(
                mapping=mapping,
                status='success' if success else 'fail',
                source_id=source_id,
                target_id=committed_target_id,
                error_msg=error_msg,
                dry_run=dry_run,
                values_preview=target_values,
                start_date=start_date,
                relation_id=log_relation_id,
            )

            if success and one2many_tasks:
                temp_target_id = committed_target_id or (999999 if dry_run else False)
                if temp_target_id:
                    for task in one2many_tasks:
                        child_errors = self._th_sync_one2many_records(
                            mapping=mapping,
                            parent_source_id=source_id,
                            parent_target_id=temp_target_id,
                            task=task,
                            dry_run=dry_run
                        )
                        if child_errors:
                            log_parent = self.env['th.converter.log'].sudo().search([
                                ('mapping_id', '=', mapping.id),
                                ('th_source_id', '=', source_id),
                                ('th_is_dry_run', '=', dry_run)
                            ], limit=1, order='id desc')
                            if log_parent:
                                existing_msg = log_parent.th_error_msg or ''
                                new_msg = existing_msg + ('\n' if existing_msg else '') + '\n'.join(child_errors)
                                log_parent.write({'th_error_msg': new_msg})

        if not dry_run:
            self.env.cr.commit()

        new_processed_count = processed_count + len(source_records)

        if sync_only_new:
            # Nếu chỉ đồng bộ mới, offset tiếp theo chỉ tăng lên bằng số bản ghi lỗi trong batch này
            # vì các bản ghi thành công đã có trong relation và bị filter 'not in' loại trừ
            next_offset = offset + failed_in_batch
        else:
            next_offset = offset + len(source_records)

        should_continue = True

        if len(source_records) < current_limit:
            should_continue = False
            _logger.info('[ConverterEngine] Dừng đệ quy do đã quét hết dữ liệu nguồn.')

        elif limit_run > 0 and new_processed_count >= limit_run:
            should_continue = False
            _logger.info(
                '[ConverterEngine] Dừng đệ quy do đạt giới hạn tối đa mỗi lần chạy (%s/%s bản ghi).',
                new_processed_count, limit_run
            )

        if should_continue:
            if dry_run:
                self.th_run_batch(
                    mapping_id=mapping.id,
                    offset=next_offset,
                    processed_count=new_processed_count,
                    dry_run=True,
                    converter_run_id=converter_run_id
                )
            else:
                mapping.with_delay(
                    description=f'Chuyển đổi: {mapping.name} (Offset: {next_offset}, Đã xử lý: {new_processed_count})',
                    priority=10,
                ).th_run_batch(
                    mapping_id=mapping.id,
                    offset=next_offset,
                    processed_count=new_processed_count,
                    dry_run=False,
                    converter_run_id=converter_run_id
                )
        else:
            # Cập nhật thời điểm chạy cuối cùng khi kết thúc hoàn toàn
            mapping.write({'th_last_run_date': fields.Datetime.now()})
            _logger.info(
                '[ConverterEngine] Hoàn tất tiến trình chuyển đổi mapping "%s" | Đã xử lý tổng cộng: %s bản ghi.',
                mapping.name, new_processed_count
            )

            # Xử lý chạy dòng tiếp theo nếu chạy qua Bộ chuyển đổi
            self._th_trigger_next_converter_line(converter_run_id, dry_run)

