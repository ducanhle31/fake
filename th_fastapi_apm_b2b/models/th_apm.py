import logging
from odoo import api, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ThApmB2BSync(models.Model):
    _name = 'th.apm'
    _inherit = ['th.apm', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/bpm_leads'
    _TH_CRON_BUILDER = '_th_build_apm_payload'
    _TH_SYNC_API_TYPE = 'bpm'

    _TH_SYNC_FIELDS = [
        'name', 'th_customer_code', 'th_partner_id', 'th_partner_reference_id',
        'th_origin_id', 'th_user_id', 'th_ownership_unit_id', 'th_stage_id',
        'th_status_category_id', 'th_status_detail_id', 'th_processing_status_id',
        'th_campaign_id', 'th_source_group_id', 'th_channel_id', 'th_apm_dividing_ring_id',
        'th_product_ids', 'th_product_category_ids', 'th_source_name', 'th_description',
        'th_reason', 'th_last_check', 'th_utm_source', 'th_utm_medium', 'th_utm_campaign',
        'th_utm_term', 'th_utm_content',
        # Các cờ check trùng
        'th_is_a_duplicate_opportunity', 'th_duplicate_processed_lead',
        'th_duplicate_description', 'th_duplicate_date', 'th_duplicate_type',
        'th_dup_state', 'th_selection_dup_result', 'th_dup_need_admin',
        'th_is_under_complaint', 'th_is_close_lead', 'th_lead_apm_source_id',
        'th_estimated_level_up_date',
    ]

    def _th_filter_syncable_domain(self):
        """Chỉ đồng bộ cơ hội có đơn vị sở hữu khác AUM."""
        return self.sudo().filtered_domain([
            ('th_ownership_unit_id', '!=', False),
            ('th_ownership_unit_id.th_type', '!=', 'aum'),
        ])

    def _th_apply_complaint_logic_from_b2b(self, vals):
        """Áp dụng logic khiếu nại theo lịch sử trùng tại SAMP khi nhận update từ B2B."""
        if not self._th_is_submit_complaint_payload(vals):
            return set()

        sync_back_ids = set()
        duplicate_leads = self.filtered('th_is_a_duplicate_opportunity')
        if not duplicate_leads:
            return sync_back_ids

        history_model = self.env['th.apm.duplicate.check.history'].sudo()
        histories = history_model.search(
            [('th_lead_apm_id_old', 'in', duplicate_leads.ids)],
            order='th_lead_apm_id_old, id desc',
        )

        # Map: old_lead_id -> history mới nhất
        history_map = {}
        for history in histories:
            old_lead_id = history.th_lead_apm_id_old.id
            if old_lead_id not in history_map:
                history_map[old_lead_id] = history

        ctx = {
            'th_sync': True,
            'apm_create': True,
            'th_skip_apply_complaint_logic': True,
        }

        for lead in duplicate_leads:
            history = history_map.get(lead.id)
            if not history or not history.th_lead_apm_id_new:
                _logger.warning(
                    "Không tìm thấy lịch sử trùng để xác định cơ hội thắng cho cơ hội %s (%s)",
                    lead.name,
                    lead.id,
                )
                continue

            winner_lead = history.th_lead_apm_id_new.sudo()
            if winner_lead.th_is_a_duplicate_opportunity:
                _logger.warning(
                    "Cơ hội thắng %s (%s) đang là cơ hội trùng, bỏ qua đánh dấu khiếu nại",
                    winner_lead.name,
                    winner_lead.id,
                )
                continue

            winner_lead.with_context(**ctx).write({
                'th_dup_need_admin': True,
                'th_is_under_complaint': True,
                'th_duplicate_type': 'need_handle',
            })

            lead.sudo().with_context(**ctx).write({
                'th_lead_apm_source_id': winner_lead.id,
            })

            history_vals = {'th_duplicate_type': 'need_handle'}
            if lead.th_duplicate_description:
                history_vals['th_description'] = lead.th_duplicate_description
            history.sudo().write(history_vals)

            sync_back_ids.update({lead.id, winner_lead.id})

        return sync_back_ids

    def _th_is_submit_complaint_payload(self, vals):
        """Nhận diện payload khiếu nại được gửi từ B2B sang SAMP."""
        return (
            vals.get('th_is_under_complaint') is True
            and vals.get('th_dup_need_admin') is True
            and vals.get('th_duplicate_type') == 'need_handle'
        )

    def _th_get_duplicate_log_note(self):
        """Lấy nội dung thông điệp log note kiểm tra trùng để đồng bộ sang BPM."""
        self.ensure_one()

        if self.th_is_a_duplicate_opportunity:
            if self.th_duplicate_description:
                return self.th_duplicate_description
            winner = self.th_lead_apm_source_id
            if winner:
                return f"Cơ hội {self.name} đã được đánh dấu là trùng với cơ hội {winner.name}. Cơ hội {winner.name} được giữ lại."
            history = self.env['th.apm.duplicate.check.history'].sudo().search([
                ('th_lead_apm_id_old', '=', self.id)
            ], order='id desc', limit=1)
            if history and history.th_lead_apm_id_new:
                if history.th_duplicate_type == 'no_results':
                    return f"Cơ hội {self.name} đã được đánh dấu là trùng với cơ hội {history.th_lead_apm_id_new.name}, nhưng không có điều kiện xử lý phù hợp."
                return f"Cơ hội {self.name} đã được đánh dấu là trùng với cơ hội {history.th_lead_apm_id_new.name}. Cơ hội {history.th_lead_apm_id_new.name} được giữ lại."
            return f"Cơ hội {self.name} đã được đánh dấu là cơ hội trùng."

        history = self.env['th.apm.duplicate.check.history'].sudo().search([
            ('th_lead_apm_id_new', '=', self.id)
        ], order='id desc', limit=1)
        if history:
            loser_name = history.th_name_lead_lose or (history.th_lead_apm_id_old.name if history.th_lead_apm_id_old else False)
            if loser_name:
                if history.th_duplicate_type == 'no_results':
                    return f"Cơ hội {loser_name} đã được đánh dấu là trùng với cơ hội {self.name}, nhưng không có điều kiện xử lý phù hợp."
                return f"Cơ hội {loser_name} đã được đánh dấu là trùng với cơ hội {self.name}. Cơ hội {self.name} được giữ lại."

        if self.th_selection_dup_result == 'keep':
            return f"Cơ hội {self.name} được giữ lại sau khi kiểm tra trùng."

        return ''

    def _th_build_apm_payload(self, rec):
        """Xây dựng payload cơ hội APM để đồng bộ sang BPM"""
        try:
            product_uuids = [u for u in rec.th_product_ids.mapped('th_uuid') if u]
            category_uuids = [u for u in rec.th_product_category_ids.mapped('th_uuid') if u]

            return {
                # Thông tin chính của cơ hội
                'th_uuid': rec.th_uuid or None,
                'name': rec.name or None,
                'th_customer_code': rec.th_customer_code or None,
                'th_partner_id': rec.th_partner_id.th_uuid or None if rec.th_partner_id else None,
                'th_partner_name': rec.th_partner_id.name or None if rec.th_partner_id else None,
                'th_partner_reference_id': rec.th_partner_reference_id.th_uuid or None if rec.th_partner_reference_id else None,
                'th_origin_id': rec.th_origin_id.th_uuid or None if rec.th_origin_id else None,
                'th_user_id': rec.th_user_id.th_uuid or None if rec.th_user_id else None,
                'th_ownership_unit_id': rec.th_ownership_unit_id.th_uuid or None if rec.th_ownership_unit_id else None,
                'th_stage_id': rec.th_stage_id.th_uuid or None if rec.th_stage_id else None,
                'th_status_category_id': rec.th_status_category_id.th_uuid or None if rec.th_status_category_id else None,
                'th_status_detail_id': rec.th_status_detail_id.th_uuid or None if rec.th_status_detail_id else None,
                'th_campaign_id': rec.th_campaign_id.th_uuid or None if rec.th_campaign_id else None,
                'th_source_group_id': rec.th_source_group_id.th_uuid or None if rec.th_source_group_id else None,
                'th_channel_id': rec.th_channel_id.th_uuid or None if rec.th_channel_id else None,
                'th_bpm_dividing_ring_id': rec.th_apm_dividing_ring_id.th_uuid or None if rec.th_apm_dividing_ring_id else None,
                'th_product_ids': product_uuids or None,
                'th_product_category_ids': category_uuids or None,
                'th_partner_phone': rec.th_partner_phone or None,
                'th_partner_email': rec.th_partner_email or None,
                'th_source_name': rec.th_source_name or None,
                'th_description': rec.th_description or None,
                'th_reason': rec.th_reason or None,
                'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if rec.th_last_check else None,
                'th_utm_source': rec.th_utm_source or None,
                'th_utm_medium': rec.th_utm_medium or None,
                'th_utm_campaign': rec.th_utm_campaign or None,
                'th_utm_term': rec.th_utm_term or None,
                'th_utm_content': rec.th_utm_content or None,
                # Các cờ check trùng
                'th_is_a_duplicate_opportunity': rec.th_is_a_duplicate_opportunity,
                'th_duplicate_processed_lead': rec.th_duplicate_processed_lead,
                'th_duplicate_description': rec.th_duplicate_description or None,
                'th_duplicate_date': rec.th_duplicate_date.strftime('%Y-%m-%d') if rec.th_duplicate_date else None,
                'th_duplicate_type': rec.th_duplicate_type or None,
                'th_dup_state': rec.th_dup_state or None,
                'th_selection_dup_result': rec.th_selection_dup_result or None,
                'th_dup_need_admin': rec.th_dup_need_admin,
                'th_is_under_complaint': rec.th_is_under_complaint,
                'th_is_close_lead': rec.th_is_close_lead,
                'th_lead_bpm_source_id': rec.th_lead_apm_source_id.th_uuid or None if rec.th_lead_apm_source_id else None,
                'th_duplicate_log_note': rec._th_get_duplicate_log_note() or None,
                'th_estimated_level_up_date': rec.th_estimated_level_up_date.strftime('%Y-%m-%d') if rec.th_estimated_level_up_date else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload th.apm: {str(e)}", {}, '_th_build_apm_payload')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        """Đồng bộ cơ hội APM mới tạo sang hệ thống B2b BPM."""
        records = super(ThApmB2BSync, self.with_context(create_record=True)).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                sync_records = records._th_filter_syncable_domain()
                if sync_records:
                    th_api, headers = self._th_get_api_config(th_type=self._TH_SYNC_API_TYPE)
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/bpm_leads"

                    # Kiểm tra th_uuid trước khi enqueue
                    valid_records = sync_records.filtered(lambda r: r.th_uuid)
                    if not valid_records:
                        return records

                    for record in sync_records - valid_records:
                        _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ", record.name)

                    if valid_records:
                        identity_key = f"create_bpm_leads:{valid_records._name}:{','.join(map(str, valid_records.ids))[:100]}"
                        valid_records.with_delay(
                            eta=10,
                            identity_key=identity_key,
                            channel='root.sync'
                        )._th_queue_job_call_api(
                            'POST',
                            url,
                            None,
                            'create_bpm_leads',
                            headers,
                            success_msg=f"Đã đồng bộ {len(valid_records)} cơ hội lên BPM.",
                            payload_builder='_th_build_apm_payload'
                        )
            except Exception as e:
                _logger.error("Lỗi đồng bộ th.apm (create): %s", str(e))

        return records

    def write(self, vals):
        """Đồng bộ cơ hội APM đã cập nhật sang hệ thống B2b BPM."""
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals, self._TH_SYNC_FIELDS)

        # Payload khiếu nại từ B2B có thể chứa đầy đủ field,
        # nếu gọi write thường sẽ kích hoạt lại check trùng của module th_apm và sinh thêm lịch sử.
        is_b2b_submit_complaint = self.env.context.get('th_sync') and self._th_is_submit_complaint_payload(vals)
        if is_b2b_submit_complaint:
            result = super(ThApmB2BSync, self.with_context(apm_create=True)).write(vals)
        else:
            result = super().write(vals)

        # Khi update từ B2B liên quan tới khiếu nại, SAMP phải tự chạy logic tìm cơ hội thắng
        # theo lịch sử trùng để dữ liệu view khiếu nại chính xác.
        # Sau khi write thành công, đẩy job đồng bộ ngược lại các cơ hội liên quan lên BPM.
        if self.env.context.get('th_sync') and not self.env.context.get('th_skip_apply_complaint_logic'):
            sync_back_ids = self._th_apply_complaint_logic_from_b2b(vals)
            if sync_back_ids:
                self._th_enqueue_sync_for_ids(list(sync_back_ids))

        if not self.env.context.get('th_sync') and not self.env.context.get('create_record') and self._th_is_realtime_mode():
            if any(field in vals for field in self._TH_SYNC_FIELDS):
                sync_records = self._th_filter_syncable_domain()
                if sync_records:
                    try:
                        th_api, headers = self._th_get_api_config(th_type=self._TH_SYNC_API_TYPE)
                        for record in sync_records:
                            if not record.th_uuid:
                                _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ", record.name)
                                continue

                            # Đảm bảo partner đã được đồng bộ trước khi đồng bộ cơ hội
                            if record.th_partner_id and record.th_partner_id.th_uuid:
                                try:
                                    partner_sync_model = self.env['res.partner'].sudo()
                                    if hasattr(partner_sync_model, '_th_sync_partner_to_b2b'):
                                        partner_sync_model._th_sync_partner_to_b2b(record.th_partner_id)
                                except Exception as e:
                                    _logger.warning("Không thể đồng bộ partner %s trước khi đồng bộ cơ hội: %s",
                                                    record.th_partner_id.name, str(e))

                            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/bpm_leads/{record.th_uuid}"
                            identity_key = f"update_bpm_lead:{record._name}:{record.id}"
                            record.with_delay(
                                eta=10,
                                identity_key=identity_key,
                                channel='root.sync'
                            )._th_queue_job_call_api(
                                'PUT',
                                url,
                                None,
                                'update_bpm_lead',
                                headers,
                                success_msg=f"Cơ hội '{record.name}' đã cập nhật trên BPM.",
                                payload_builder='_th_build_apm_payload'
                            )
                    except Exception as e:
                        _logger.error("Lỗi đồng bộ th.apm (write): %s", str(e))

        return result

    def _th_enqueue_sync_for_ids(self, record_ids):
        """Đẩy job đồng bộ PUT lên BPM cho danh sách ID được chỉ định.
        Dùng khi cần kích hoạt đồng bộ cho các bản ghi liên quan (ví dụ: sau xử lý khiếu nại).
        """
        if not record_ids or not self._th_is_realtime_mode():
            return
        try:
            records = self.sudo().browse(record_ids).exists()
            records = records._th_filter_syncable_domain()
            if not records:
                return
            th_api, headers = self._th_get_api_config(th_type=self._TH_SYNC_API_TYPE)
            for record in records:
                if not record.th_uuid:
                    _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ", record.name)
                    continue
                url = f"{th_api.th_url_api}{th_api.th_api_root}/api/bpm_leads/{record.th_uuid}"
                identity_key = f"update_bpm_lead:{record._name}:{record.id}"
                record.with_delay(
                    eta=10,
                    identity_key=identity_key,
                    channel='root.sync'
                )._th_queue_job_call_api(
                    'PUT',
                    url,
                    None,
                    'update_bpm_lead',
                    headers,
                    success_msg=f"Cơ hội '{record.name}' đã đồng bộ lên BPM.",
                    payload_builder='_th_build_apm_payload'
                )
        except Exception as e:
            _logger.error("Lỗi đồng bộ th.apm (enqueue_sync_for_ids): %s", str(e))

    def _th_get_cron_sync_domain(self):
        """Loại trừ cơ hội AUM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain.append(('th_ownership_unit_id.th_type', '!=', 'aum'))
        return domain

    def _th_get_cron_sync_order(self):
        """Ưu tiên cơ hội sửa gần nhất để tránh chạy lặp nhiều vòng cron."""
        return 'write_date desc, create_date asc, id asc'

    def unlink(self):
        """Đồng bộ việc xóa cơ hội APM sang hệ thống B2b BPM."""
        if self.env.context.get('th_sync') or not self._th_is_realtime_mode():
            return super().unlink()

        apm_data = [(rec.th_uuid, rec.name) for rec in self._th_filter_syncable_domain() if rec.th_uuid]
        result = super().unlink()

        try:
            th_api, headers = self._th_get_api_config(th_type=self._TH_SYNC_API_TYPE)
            for th_uuid, name in apm_data:
                try:
                    self._th_call_api(
                        'DELETE',
                        f"{th_api.th_url_api}{th_api.th_api_root}/api/bpm_leads/{th_uuid}",
                        {},
                        'delete_bpm_lead',
                        headers,
                    )
                except UserError as e:
                    _logger.warning("Không thể xóa cơ hội %s trên BPM: %s", name, str(e))
                    self._th_log_api('warning', f"Không thể xóa cơ hội {name} trên BPM: {str(e)}", {}, 'delete_bpm_lead', status_code=400)
        except Exception as e:
            _logger.error("Lỗi đồng bộ xóa th.apm: %s", str(e))
            self._th_log_api('error', f"Lỗi đồng bộ xóa th.apm: {str(e)}", {}, 'delete_bpm_lead', status_code=500)

        return result
