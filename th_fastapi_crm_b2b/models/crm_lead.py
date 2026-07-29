from odoo import fields, models, api
from odoo.exceptions import UserError
import logging
from odoo.addons.queue_job.delay import chain

_logger = logging.getLogger(__name__)


class CrmLeadSync(models.Model):
    _name = "crm.lead"
    _inherit = ['crm.lead', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/bcm_leads'
    _TH_CRON_BUILDER = '_th_build_crm_payload'
    _TH_SYNC_API_TYPE = 'bcm'

    # Danh sách trường theo dõi thay đổi để đồng bộ khi write
    _TH_SYNC_FIELDS = [
        'name', 'th_customer_code', 'partner_id', 'th_partner_reference_id',
        'th_origin_id', 'user_id', 'th_ownership_id', 'stage_id', 'th_result',
        'th_status_category_id', 'th_status_detail_id', 'th_processing_status_id',
        'th_campaign_id', 'th_source_group_id', 'th_channel_id', 'th_admissions_region_id',
        'th_source_name', 'th_description', 'th_reason', 'th_admissions_station_id',
        'th_last_check', 'th_utm_source', 'th_utm_medium', 'th_utm_campaign',
        'th_utm_term', 'th_utm_content', 'function', 'state',
        'th_storage', 'th_proposal_reuse', 'th_proposal_state', 'th_is_close_lead',
    ]

    # trường cần đồng bộ tức thì
    _TH_SYNC_REALTIME_FIELDS = [
        'name',
        'partner_id',
        'th_partner_reference_id',
        'th_origin_id',
        'stage_id',
        'th_is_close_lead',
    ]

    def _th_get_cron_sync_domain(self):
        """Loại trừ cơ hội AUM khi sync sang B2B."""
        domain = super()._th_get_cron_sync_domain()
        domain.append(('th_ownership_id.th_type', '!=', 'aum'))
        return domain

    def _th_filter_syncable_domain(self):
        """Loại trừ cơ hội AUM khi sync sang B2B."""
        return self.filtered_domain([('th_ownership_id.th_type', '!=', 'aum')])

    def _th_build_crm_payload(self, rec):
        """Xây dựng payload cơ hội CRM để đồng bộ sang BCM"""
        try:
            return {'th_uuid': getattr(rec, 'th_uuid', None),
                    'name': getattr(rec, 'name', None),
                    'email_from': getattr(rec, 'email_from', None),
                    'phone': getattr(rec, 'phone', None),

                    'partner_id': getattr(rec.partner_id, 'th_uuid', None) if getattr(rec, 'partner_id',
                                                                                      None) else None,
                    'partner_name': getattr(rec.partner_id, 'name', None) if getattr(rec, 'partner_id', None) else None,
                    'stage_id': getattr(rec.stage_id, 'th_uuid', None) if getattr(rec, 'stage_id', None) else None,
                    'function': getattr(rec, 'function', None),
                    'user_id': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,

                    'th_description': getattr(rec, 'th_description', None),
                    'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_last_check',
                                                                                                None) else None,
                    'th_customer_code': getattr(rec, 'th_customer_code', None),
                    'th_gender': getattr(rec, 'th_gender', None),
                    'th_birthday': rec.th_birthday.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_birthday',
                                                                                            None) else None,
                    'th_phone2': getattr(rec, 'th_phone2', None),
                    'th_channel_id': getattr(rec.th_channel_id, 'th_uuid', None) if getattr(rec, 'th_channel_id',
                                                                                            None) else None,
                    'th_source_name': getattr(rec, 'th_source_name', None),
                    'th_source_group_id': getattr(rec.th_source_group_id, 'th_uuid', None) if getattr(rec,
                                                                                                      'th_source_group_id',
                                                                                                      None) else None,
                    'th_admissions_station_id': getattr(rec.th_admissions_station_id, 'th_uuid', None) if getattr(rec,
                                                                                                                  'th_admissions_station_id',
                                                                                                                  None) else None,
                    'th_admissions_region_id': getattr(rec.th_admissions_region_id, 'th_uuid', None) if getattr(rec,
                                                                                                                'th_admissions_region_id',
                                                                                                                None) else None,
                    'th_registration_date': rec.th_registration_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                              'th_registration_date',
                                                                                                              None) else None,
                    'th_level_up_date': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                      'th_level_up_date',
                                                                                                      None) else None,
                    'th_level_up_date_getfly': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                      'th_level_up_date',
                                                                                                      None) else None,
                    'th_l5b_aof_date_getfly': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                      'th_level_up_date',
                                                                                                      None) else None,
                    'th_status_group_id': getattr(rec.th_status_group_id, 'th_uuid', None) if getattr(rec,
                                                                                                      'th_status_group_id',
                                                                                                      None) else None,
                    'th_status_detail_id': getattr(rec.th_status_detail_id, 'th_uuid', None) if getattr(rec,
                                                                                                        'th_status_detail_id',
                                                                                                        None) else None,
                    'th_major_id': getattr(rec.th_major_id, 'th_uuid', None) if getattr(rec, 'th_major_id',
                                                                                        None) else None,
                    'th_graduation_system_id': getattr(rec.th_graduation_system_id, 'th_uuid', None) if getattr(rec,
                                                                                                                'th_graduation_system_id',
                                                                                                                None) else None,
                    'th_partner_referred_id': getattr(rec.th_partner_referred_id, 'th_uuid', None) if getattr(rec,
                                                                                                              'th_partner_referred_id',
                                                                                                              None) else None,
                    'th_connector_referred_id': getattr(rec.th_connector_referred_id, 'th_uuid', None) if getattr(rec,
                                                                                                                  'th_connector_referred_id',
                                                                                                                  None) else None,
                    'th_affiliate_code': getattr(rec, 'th_affiliate_code', None),
                    'th_ownership_id': getattr(rec.th_ownership_id, 'th_uuid', None) if getattr(rec, 'th_ownership_id',
                                                                                                None) else None,
                    'th_origin_id': getattr(rec.th_origin_id, 'th_uuid', None) if getattr(rec, 'th_origin_id',
                                                                                          None) else None,
                    'th_tuition_handed': getattr(rec, 'th_tuition_handed', None),
                    'th_fees': getattr(rec, 'th_fees', None),
                    'th_result': getattr(rec, 'th_result', None),
                    'th_is_a_duplicate_opportunity': getattr(rec, 'th_is_a_duplicate_opportunity', None),
                    'th_check_admission': getattr(rec, 'th_check_admission', None),
                    'th_check_partner_referred': getattr(rec, 'th_check_partner_referred', None),
                    'th_crm_job': getattr(rec, 'th_crm_job', None),
                    'th_is_refunded_tuition': getattr(rec, 'th_is_refunded_tuition', None),
                    'th_duplicate_description': getattr(rec, 'th_duplicate_description', None),
                    'th_check_crm_phone': getattr(rec, 'th_check_crm_phone', None),
                    'th_check_crm_email': getattr(rec, 'th_check_crm_email', None),
                    'state': getattr(rec, 'state', None),
                    'th_is_close_lead': getattr(rec, 'th_is_close_lead', None),
                    'th_utm_source': getattr(rec, 'th_utm_source', None),
                    'th_utm_medium': getattr(rec, 'th_utm_medium', None),
                    'th_utm_campaign': getattr(rec, 'th_utm_campaign', None),
                    'th_utm_term': getattr(rec, 'th_utm_term', None),
                    'th_utm_content': getattr(rec, 'th_utm_content', None),
                    'th_uuid_form': getattr(rec, 'th_uuid_form', None),
                    'th_form_name': getattr(rec, 'th_form_name', None),
                    'th_self_lead': getattr(rec, 'th_self_lead', None),
                    'th_dup_need_admin': getattr(rec, 'th_dup_need_admin', None),
                    'th_date_lead_again': rec.th_date_lead_again.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                          'th_date_lead_again',
                                                                                                          None) else None,
                    'th_confirm_self_lead': getattr(rec, 'th_confirm_self_lead', None),
                    'th_storage': getattr(rec, 'th_storage', None) if getattr(rec, 'th_storage',
                                                                              None) is not None else None,
                    'th_proposal_reuse': getattr(rec, 'th_proposal_reuse', None) if getattr(rec, 'th_proposal_reuse',
                                                                                            None) is not None else None,
                    'th_proposal_state': getattr(rec, 'th_proposal_state', None),
                    'team_id': getattr(rec.team_id, 'th_uuid', None) if getattr(rec, 'team_id', None) else None,
                    }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload crm.lead: {str(e)}", {}, '_th_build_crm_payload')
            raise

    def _th_build_crm_payload_check_duplicate(self, rec):
        """Xây dựng payload chứa thông tin required và check trùng của crm.lead."""
        try:
            return {
                'th_uuid': getattr(rec, 'th_uuid', None),
                'name': getattr(rec, 'name', None),
                'email_from': getattr(rec, 'email_from', None),
                'phone': getattr(rec, 'phone', None),
                'partner_id': getattr(rec.partner_id, 'th_uuid', None) if getattr(rec, 'partner_id', None) else None,
                'partner_name': getattr(rec.partner_id, 'name', None) if getattr(rec, 'partner_id', None) else None,
                'th_customer_code': getattr(rec, 'th_customer_code', None),
                'th_ownership_id': getattr(rec.th_ownership_id, 'th_uuid', None) if getattr(rec, 'th_ownership_id', None) else None,
                'th_origin_id': getattr(rec.th_origin_id, 'th_uuid', None) if getattr(rec, 'th_origin_id', None) else None,
                'th_check_crm_phone': getattr(rec, 'th_check_crm_phone', None),
                'th_check_crm_email': getattr(rec, 'th_check_crm_email', None),
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload check trùng crm.lead: {str(e)}", {}, '_th_build_crm_payload_check_duplicate')
            raise

    def _th_build_crm_payload_check_duplicate_list(self, recs):
        """Xây dựng danh sách payload check trùng (cho API POST)."""
        payload_list = []
        for rec in recs:
            payload_list.append(self._th_build_crm_payload_check_duplicate(rec))
        return payload_list

    def _th_build_crm_payload_remaining(self, rec):
        """Xây dựng payload chứa các thông tin còn lại của crm.lead."""
        try:
            return {
                'stage_id': getattr(rec.stage_id, 'th_uuid', None) if getattr(rec, 'stage_id', None) else None,
                'function': getattr(rec, 'function', None),
                'user_id': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,
                'th_description': getattr(rec, 'th_description', None),
                'th_last_check': rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_last_check', None) else None,
                'th_gender': getattr(rec, 'th_gender', None),
                'th_birthday': rec.th_birthday.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_birthday', None) else None,
                'th_phone2': getattr(rec, 'th_phone2', None),
                'th_channel_id': getattr(rec.th_channel_id, 'th_uuid', None) if getattr(rec, 'th_channel_id', None) else None,
                'th_source_name': getattr(rec, 'th_source_name', None),
                'th_source_group_id': getattr(rec.th_source_group_id, 'th_uuid', None) if getattr(rec, 'th_source_group_id', None) else None,
                'th_admissions_station_id': getattr(rec.th_admissions_station_id, 'th_uuid', None) if getattr(rec, 'th_admissions_station_id', None) else None,
                'th_admissions_region_id': getattr(rec.th_admissions_region_id, 'th_uuid', None) if getattr(rec, 'th_admissions_region_id', None) else None,
                'th_registration_date': rec.th_registration_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_registration_date', None) else None,
                'th_level_up_date': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_level_up_date', None) else None,
                'th_level_up_date_getfly': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_level_up_date', None) else None,
                'th_l5b_aof_date_getfly': rec.th_level_up_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_level_up_date', None) else None,
                'th_status_group_id': getattr(rec.th_status_group_id, 'th_uuid', None) if getattr(rec, 'th_status_group_id', None) else None,
                'th_status_detail_id': getattr(rec.th_status_detail_id, 'th_uuid', None) if getattr(rec, 'th_status_detail_id', None) else None,
                'th_major_id': getattr(rec.th_major_id, 'th_uuid', None) if getattr(rec, 'th_major_id', None) else None,
                'th_graduation_system_id': getattr(rec.th_graduation_system_id, 'th_uuid', None) if getattr(rec, 'th_graduation_system_id', None) else None,
                'th_partner_referred_id': getattr(rec.th_partner_referred_id, 'th_uuid', None) if getattr(rec, 'th_partner_referred_id', None) else None,
                'th_connector_referred_id': getattr(rec.th_connector_referred_id, 'th_uuid', None) if getattr(rec, 'th_connector_referred_id', None) else None,
                'th_affiliate_code': getattr(rec, 'th_affiliate_code', None),
                'th_tuition_handed': getattr(rec, 'th_tuition_handed', None),
                'th_fees': getattr(rec, 'th_fees', None),
                'th_result': getattr(rec, 'th_result', None),
                'th_is_a_duplicate_opportunity': getattr(rec, 'th_is_a_duplicate_opportunity', None),
                'th_check_admission': getattr(rec, 'th_check_admission', None),
                'th_check_partner_referred': getattr(rec, 'th_check_partner_referred', None),
                'th_crm_job': getattr(rec, 'th_crm_job', None),
                'th_is_refunded_tuition': getattr(rec, 'th_is_refunded_tuition', None),
                'th_duplicate_description': getattr(rec, 'th_duplicate_description', None),
                'state': getattr(rec, 'state', None),
                'th_is_close_lead': getattr(rec, 'th_is_close_lead', None),
                'th_utm_source': getattr(rec, 'th_utm_source', None),
                'th_utm_medium': getattr(rec, 'th_utm_medium', None),
                'th_utm_campaign': getattr(rec, 'th_utm_campaign', None),
                'th_utm_term': getattr(rec, 'th_utm_term', None),
                'th_utm_content': getattr(rec, 'th_utm_content', None),
                'th_uuid_form': getattr(rec, 'th_uuid_form', None),
                'th_form_name': getattr(rec, 'th_form_name', None),
                'th_self_lead': getattr(rec, 'th_self_lead', None),
                'th_dup_need_admin': getattr(rec, 'th_dup_need_admin', None),
                'th_date_lead_again': rec.th_date_lead_again.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_date_lead_again', None) else None,
                'th_confirm_self_lead': getattr(rec, 'th_confirm_self_lead', None),
                'th_storage': getattr(rec, 'th_storage', None) if getattr(rec, 'th_storage', None) is not None else None,
                'th_proposal_reuse': getattr(rec, 'th_proposal_reuse', None) if getattr(rec, 'th_proposal_reuse', None) is not None else None,
                'th_proposal_state': getattr(rec, 'th_proposal_state', None),
                'team_id': getattr(rec.team_id, 'th_uuid', None) if getattr(rec, 'team_id', None) else None,
            }
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload remaining crm.lead: {str(e)}", {}, '_th_build_crm_payload_remaining')
            raise

    @api.model_create_multi
    def create(self, vals_list):
        """Đồng bộ cơ hội CRM mới tạo sang hệ thống B2b BCM thông qua 2 job chain."""
        records = super(CrmLeadSync, self.with_context(create_record=True)).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                sync_records = records._th_filter_syncable_domain()
                if sync_records:
                    th_api, headers = self._th_get_api_config(th_type="bcm")
                    
                    # Lọc các bản ghi hợp lệ có th_uuid
                    valid_records = sync_records.filtered(lambda r: r.th_uuid)
                    if not valid_records:
                        return records

                    for record in sync_records - valid_records:
                        _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ", record.name)

                    if valid_records:
                        url_post = f"{th_api.th_url_api}{th_api.th_api_root}/api/bcm_leads"
                        
                        # Chạy chain job cho từng record
                        for record in valid_records:
                            url_put = f"{th_api.th_url_api}{th_api.th_api_root}/api/bcm_leads/{record.th_uuid}"
                            
                            key1 = f"create_bcm_leads_dup:{record._name}:{record.id}"
                            key2 = f"create_bcm_leads_rem:{record._name}:{record.id}"
                            
                            job1 = record.delayable(
                                eta=10,
                                identity_key=key1,
                                channel='root.sync'
                            )._th_queue_job_call_api(
                                'POST',
                                url_post,
                                None,
                                'create_bcm_leads_check_dup',
                                headers,
                                success_msg=f"Đã đồng bộ check trùng cơ hội '{record.name}' lên BCM.",
                                payload_builder='_th_build_crm_payload_check_duplicate_list'
                            )
                            
                            job2 = record.delayable(
                                eta=10,
                                identity_key=key2,
                                channel='root.sync'
                            )._th_queue_job_call_api(
                                'PUT',
                                url_put,
                                None,
                                'create_bcm_leads_remaining',
                                headers,
                                success_msg=f"Đã đồng bộ thông tin còn lại của cơ hội '{record.name}' lên BCM.",
                                payload_builder='_th_build_crm_payload_remaining'
                            )
                            
                            chain(job1, job2).delay()
            except Exception as e:
                _logger.error("Lỗi đồng bộ crm.lead (create chain): %s", str(e))

        return records

    def write(self, vals):
        """
                Đồng bộ cơ hội CRM đã cập nhật sang hệ thống B2B BCM.

        - Field realtime: gọi API trực tiếp qua queue job.
        - Field thường: đẩy outbox.
        """
        result = super().write(vals)

        # Chỉ đồng bộ nếu có thay đổi ở các trường liên quan
        if self.env.context.get('th_sync') or self.env.context.get('create_record') or not self._th_is_realtime_mode():
            return result
        changed_fields = set(vals.keys())
        realtime_fields = set(self._TH_SYNC_REALTIME_FIELDS)
        sync_fields = set(self._TH_SYNC_FIELDS)
        has_realtime = bool(changed_fields & realtime_fields)
        has_normal_sync = bool(changed_fields & sync_fields)

        if not has_realtime and not has_normal_sync:
            return result

        try:
            sync_records = self.sudo()._th_filter_syncable_domain()
            if sync_records:
                th_api, headers = self._th_get_api_config(th_type="bcm")
                for record in sync_records:
                    if not record.th_uuid:
                        _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ", record.name)
                        continue

                    if has_realtime:
                        url = f"{th_api.th_url_api}{th_api.th_api_root}/api/bcm_leads/{record.th_uuid}"
                        identity_key = f"realtime_update_bcm_lead:{record._name}:{record.id}"
                        record.with_delay(
                            eta=10,
                            identity_key=identity_key,
                            channel='root.sync'
                        )._th_sync_realtime_bcm_lead('PUT', url, headers)
                    else:
                        data = self._th_build_crm_payload(record)
                        record._th_push_to_outbox(
                            'PUT',
                            '/api/bcm_leads',
                            data,
                            th_module='crm'
                        )
        except UserError:
            raise
        except Exception as e:
            _logger.error("Lỗi đồng bộ crm.lead (write): %s", str(e))
            raise UserError("Có lỗi khi đồng bộ cơ hội CRM sang BCM.")

        return result

    def unlink(self):
        """
        Đồng bộ việc xóa cơ hội CRM sang hệ thống B2B BCM
        """
        if self.env.context.get('th_sync'):
            return super().unlink()

        crm_data = [(rec.th_uuid, rec.name) for rec in self.sudo()._th_filter_syncable_domain() if rec.th_uuid]
        result = super().unlink()

        if not crm_data:
            return result

        if self._th_is_realtime_mode():
            try:
                th_api, headers = self._th_get_api_config(th_type="bcm")

                for th_uuid, name in crm_data:
                    try:
                        self._th_call_api(
                            'DELETE',
                            f"{th_api.th_url_api}{th_api.th_api_root}/api/bcm_leads/{th_uuid}",
                            {},
                            'delete_bcm_lead',
                            headers,
                        )
                    except UserError as e:
                        if str(e):
                            _logger.warning("Không thể xóa cơ hội %s trên BCM: %s", name, str(e))

            except UserError as e:
                if str(e):
                    _logger.warning("Không thể xóa cơ hội trên BCM: %s", str(e))
            except Exception as e:
                _logger.error("Lỗi đồng bộ xóa crm.lead: %s", str(e))

        return result

    def _th_sync_realtime_bcm_lead(self, method, url, headers):
        """Đồng bộ realtime crm.lead sang BCM thông qua queue job."""
        self.ensure_one()
        if not self.th_uuid:
            _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ realtime", self.name)
            return

        data = self._th_build_crm_payload(self)

        self._th_call_api(
            method,
            url,
            data,
            'realtime_update_bcm_lead',
            headers,
            success_msg=f"Cơ hội '{self.name}' đã đồng bộ realtime sang BCM."
        )

    def th_sync_put_bcm_lead(self, merge_note=None):
        """
        PUT thủ công crm.lead sang BCM.
        Context th_sync=True dùng để tránh trigger đồng bộ tự động nếu có write/message_post liên quan.
        """
        for record in self.sudo().with_context(th_sync=True).exists():
            if not record.th_uuid:
                _logger.warning(
                    "Cơ hội %s không có th_uuid, bỏ qua PUT BCM",
                    record.name,
                )
                continue
            if self._th_is_realtime_mode():
                try:
                    th_api, headers = record._th_get_api_config(th_type="bcm")
                    url = f"{th_api.th_url_api}{th_api.th_api_root}/api/bcm_leads_merge_note/{record.th_uuid}"

                    data = record._th_build_crm_payload(record)

                    if merge_note:
                        data['merge_note'] = merge_note

                    record._th_call_api(
                        'PUT',
                        url,
                        data,
                        'manual_merge_update_bcm_lead',
                        headers,
                    )

                except Exception as e:
                    _logger.exception(
                        "Lỗi PUT thủ công BCM cho crm.lead ID=%s, UUID=%s: %s",
                        record.id,
                        record.th_uuid,
                        str(e),
                    )

        return True
