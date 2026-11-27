from odoo import fields, models, api
from odoo.exceptions import UserError
from odoo.addons.th_fastapi.sync_response import classify_response
import logging
from odoo.addons.queue_job.delay import chain

_logger = logging.getLogger(__name__)


def _th_prepare_sync_payload(value):
    """Giữ giá trị False trong payload để hệ thống đích có thể xóa dữ liệu cũ."""
    if isinstance(value, dict):
        return {key: _th_prepare_sync_payload(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_th_prepare_sync_payload(item) for item in value]
    return False if value is None else value


class CrmLeadSync(models.Model):
    _name = "crm.lead"
    _inherit = ['crm.lead', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/bcm_leads'
    _TH_CRON_BUILDER = '_th_build_crm_payload'
    _TH_SYNC_API_TYPE = 'bcm'

    # Chỉ theo dõi trường nguồn được ghi trực tiếp; không dùng trường compute/related chỉ đọc.
    # Các trường compute có lưu và cho phép ghi trực tiếp như name, stage_id, team_id vẫn cần theo dõi.
    _TH_SYNC_FIELDS = [
        'name', 'partner_id', 'user_id', 'stage_id',
        'th_origin_id', 'th_ownership_id', 'th_result',
        'th_status_detail_id', 'th_status_group_id', 'th_source_group_id', 'th_channel_id',
        'th_admissions_region_id', 'th_admissions_station_id', 'th_major_id',
        'th_graduation_system_id', 'th_partner_referred_id', 'th_connector_referred_id',
        'th_source_name', 'th_description', 'th_last_check',
        'th_registration_date', 'th_level_up_date', 'th_level_up_date_getfly',
        'th_l5b_aof_date_getfly', 'th_tuition_handed',
        'th_fees', 'th_is_a_duplicate_opportunity', 'th_check_admission',
        'th_check_partner_referred', 'th_crm_job', 'th_is_refunded_tuition',
        'th_duplicate_description', 'th_check_crm_phone', 'th_check_crm_email',
        'th_utm_source', 'th_utm_medium', 'th_utm_campaign', 'th_utm_term',
        'th_utm_content', 'th_uuid_form', 'th_form_name', 'th_self_lead',
        'th_dup_need_admin', 'th_date_lead_again', 'th_confirm_self_lead',
        'th_storage', 'th_proposal_reuse', 'th_proposal_state', 'th_is_close_lead',
        'th_developer_source', 'th_c0_date', 'team_id', 'state',
    ]

    # trường cần đồng bộ tức thì
    _TH_SYNC_REALTIME_FIELDS = [
        'name',
        'partner_id',
        'th_origin_id',
        'stage_id',
        'th_is_close_lead',
        'th_is_a_duplicate_opportunity',
        'th_storage',
        'th_status_detail_id',
        'th_status_group_id',
        'th_last_check',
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
            return _th_prepare_sync_payload({'th_uuid': getattr(rec, 'th_uuid', None),
                    'name': getattr(rec, 'name', None),
                    'email_from': getattr(rec, 'email_from', None),
                    'phone': getattr(rec, 'phone', None),

                    'partner_id': getattr(rec.partner_id, 'th_uuid', None) if getattr(rec, 'partner_id',
                                                                                      None) else None,
                    'partner_name': getattr(rec.partner_id, 'name', None) if getattr(rec, 'partner_id', None) else None,
                    'stage_id': getattr(rec.stage_id, 'th_uuid', None) if getattr(rec, 'stage_id', None) else None,
                    'function': getattr(rec, 'function', None),
                    'user_id': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,
                    'user_uuid': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,
                    'user_login_email': getattr(rec.user_id, 'login', None) if getattr(rec, 'user_id', None) else None,
                    'user_name': getattr(rec.user_id, 'name', None) if getattr(rec, 'user_id', None) else None,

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
                    'th_level_up_date_getfly': rec.th_level_up_date_getfly.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                      'th_level_up_date_getfly',
                                                                                                      None) else None,
                    'th_l5b_aof_date_getfly': rec.th_l5b_aof_date_getfly.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec,
                                                                                                      'th_l5b_aof_date_getfly',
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
                    'th_partner_referred_uuid': getattr(rec.th_partner_referred_id, 'th_uuid', None) if getattr(rec,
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
                    'th_developer_source': getattr(rec, 'th_developer_source', None),
                    'th_c0_date': rec.th_c0_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_c0_date', None) else None,
                    'team_id': getattr(rec.team_id, 'th_uuid', None) if getattr(rec, 'team_id', None) else None,
                    'partner_info': self._th_build_partner_info(rec.partner_id.sudo()) if getattr(rec, 'partner_id', None) else None,
                    })
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload crm.lead: {str(e)}", {}, '_th_build_crm_payload')
            raise

    def _th_build_crm_payload_check_duplicate(self, rec):
        """Xây dựng payload chứa thông tin required và check trùng của crm.lead."""
        try:
            return _th_prepare_sync_payload({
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
            })
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload check trùng crm.lead: {str(e)}", {}, '_th_build_crm_payload_check_duplicate')
            raise

    def _th_build_partner_info(self, partner):
        """Xây dựng partner_info chứa th_customer_code và thông tin khác của partner."""
        if not partner:
            return None
        try:
            return _th_prepare_sync_payload({
                'th_customer_code': getattr(partner, 'th_customer_code', None),
                'name': getattr(partner, 'name', None),
                'phone': getattr(partner, 'phone', None),
                'th_phone2': getattr(partner, 'th_phone2', None),
                'email': getattr(partner, 'email', None),
                'th_gender': getattr(partner, 'th_gender', None),
                'th_birthday': partner.th_birthday.strftime('%Y-%m-%d') if getattr(partner, 'th_birthday', None) else None,
                'function': getattr(partner, 'function', None),
                'th_citizen_identification': getattr(partner, 'th_citizen_identification', None),
                'th_date_identification': partner.th_date_identification.strftime('%Y-%m-%d') if getattr(partner, 'th_date_identification', None) else None,
                'th_place_identification': getattr(partner, 'th_place_identification', None),
                'vat': getattr(partner, 'vat', None),
                'lang': getattr(partner, 'lang', None),
                'street': getattr(partner, 'street', None),
                'th_ward_id': getattr(partner.th_ward_id, 'th_uuid', None) if getattr(partner, 'th_ward_id', None) else None,
                'th_district_id': getattr(partner.th_district_id, 'th_uuid', None) if getattr(partner, 'th_district_id', None) else None,
                'th_street': getattr(partner, 'th_street', None),
                'th_ward_permanent_id': getattr(partner.th_ward_permanent_id, 'th_uuid', None) if getattr(partner, 'th_ward_permanent_id', None) else None,
                'th_district_permanent_id': getattr(partner.th_district_permanent_id, 'th_uuid', None) if getattr(partner, 'th_district_permanent_id', None) else None,
                'th_ethnicity_id': getattr(partner.th_ethnicity_id, 'th_uuid', None) if getattr(partner, 'th_ethnicity_id', None) else None,
                'th_religion_id': getattr(partner.th_religion_id, 'th_uuid', None) if getattr(partner, 'th_religion_id', None) else None,
            })
        except Exception:
            return None

    def _th_build_crm_payload_check_duplicate_list(self, recs):
        """Xây dựng danh sách payload check trùng (cho API POST)."""
        payload_list = []
        for rec in recs:
            payload_list.append(self._th_build_crm_payload_check_duplicate(rec))
        return payload_list

    def _th_build_crm_payload_remaining(self, rec):
        """Xây dựng payload chứa các thông tin còn lại của crm.lead."""
        try:
            return _th_prepare_sync_payload({
                'stage_id': getattr(rec.stage_id, 'th_uuid', None) if getattr(rec, 'stage_id', None) else None,
                'function': getattr(rec, 'function', None),
                'user_id': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,
                'user_uuid': getattr(rec.user_id, 'th_uuid', None) if getattr(rec, 'user_id', None) else None,
                'user_login_email': getattr(rec.user_id, 'login', None) if getattr(rec, 'user_id', None) else None,
                'user_name': getattr(rec.user_id, 'name', None) if getattr(rec, 'user_id', None) else None,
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
                'th_level_up_date_getfly': rec.th_level_up_date_getfly.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_level_up_date_getfly', None) else None,
                'th_l5b_aof_date_getfly': rec.th_l5b_aof_date_getfly.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_l5b_aof_date_getfly', None) else None,
                'th_status_group_id': getattr(rec.th_status_group_id, 'th_uuid', None) if getattr(rec, 'th_status_group_id', None) else None,
                'th_status_detail_id': getattr(rec.th_status_detail_id, 'th_uuid', None) if getattr(rec, 'th_status_detail_id', None) else None,
                'th_major_id': getattr(rec.th_major_id, 'th_uuid', None) if getattr(rec, 'th_major_id', None) else None,
                'th_graduation_system_id': getattr(rec.th_graduation_system_id, 'th_uuid', None) if getattr(rec, 'th_graduation_system_id', None) else None,
                'th_partner_referred_id': getattr(rec.th_partner_referred_id, 'th_uuid', None) if getattr(rec, 'th_partner_referred_id', None) else None,
                'th_partner_referred_uuid': getattr(rec.th_partner_referred_id, 'th_uuid', None) if getattr(rec, 'th_partner_referred_id', None) else None,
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
                'th_developer_source': getattr(rec, 'th_developer_source', None),
                'th_c0_date': rec.th_c0_date.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, 'th_c0_date', None) else None,
                'team_id': getattr(rec.team_id, 'th_uuid', None) if getattr(rec, 'team_id', None) else None,
                'partner_info': self._th_build_partner_info(rec.partner_id.sudo()) if getattr(rec, 'partner_id', None) else None,
            })
        except Exception as e:
            self._th_log_api('error', f"Lỗi xây dựng payload remaining crm.lead: {str(e)}", {}, '_th_build_crm_payload_remaining')
            raise

    def th_check_condition_lead(self, old_lead, new_lead):
        # create_record chỉ chặn đồng bộ các write khởi tạo của cơ hội mới.
        # Cơ hội cũ vẫn cần đánh dấu pending và đồng bộ khi bị xử thua.
        return super().th_check_condition_lead(
            old_lead.with_context(create_record=False), new_lead,
        )

    @api.model_create_multi
    def create(self, vals_list):
        """Đồng bộ cơ hội CRM mới tạo sang hệ thống B2b BCM thông qua 2 job chain."""
        records = super(CrmLeadSync, self.with_context(create_record=True)).create(vals_list)

        if not self.env.context.get('th_sync') and self._th_is_realtime_mode():
            try:
                # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa tạo bản ghi
                sync_records = records.sudo()._th_filter_syncable_domain()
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
        vals = self._th_prepare_vals_mark_pending_cron_sync(vals, self._TH_SYNC_FIELDS)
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
        self._th_lock_sync_records()
        if not self.th_uuid:
            _logger.warning("Cơ hội %s không có th_uuid, bỏ qua đồng bộ realtime", self.name)
            return

        data = self._th_build_crm_payload(self)

        response = self.with_context(th_skip_outbox_enqueue=True)._th_call_api(
            method,
            url,
            data,
            'realtime_update_bcm_lead',
            headers,
            success_msg=f"Cơ hội '{self.name}' đã đồng bộ realtime sang BCM."
        )

        errors = classify_response([data], response, require_uuid=True)
        if errors[0] is None:
            # Lệnh ghi này đồng thời phát hiện dữ liệu nguồn bị sửa song song;
            # queue job sẽ chạy lại toàn bộ tác vụ trong một giao dịch mới.
            self._th_mark_sync_done(self)
        else:
            self.env['th.b2b.sync.outbox'].th_enqueue_for_retry(
                self, errors[0], method=method, url=url, payload=data, api_type='bcm',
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

    @api.model
    def _th_parse_crm_lead_sync_ids(self, record_ids):
        if not record_ids:
            return []
        if isinstance(record_ids, int):
            return [record_ids]
        if isinstance(record_ids, str):
            parsed_ids = []
            for part in record_ids.split(','):
                part = part.strip()
                if not part:
                    continue
                if not part.isdigit():
                    raise UserError("Danh sách ID không hợp lệ. Chỉ chấp nhận số nguyên, ngăn cách bởi dấu phẩy.")
                parsed_ids.append(int(part))
            return parsed_ids
        if isinstance(record_ids, (list, tuple, set)):
            parsed_ids = []
            for item in record_ids:
                if isinstance(item, int):
                    parsed_ids.append(item)
                    continue
                if isinstance(item, str) and item.strip().isdigit():
                    parsed_ids.append(int(item.strip()))
                    continue
                raise UserError("Danh sách ID không hợp lệ. Chỉ chấp nhận số nguyên hoặc chuỗi số.")
            return parsed_ids
        raise UserError("record_ids phải là số nguyên, chuỗi ID hoặc list/tuple/set.")

    # def _th_check_admin_sync_permission(self):
    #     if not self.env.user.has_group('base.group_system'):
    #         raise UserError("Chỉ quản trị viên mới được sử dụng chức năng đồng bộ thủ công.")

    @api.model
    def th_cron_sync_bcm_by_ids(self, record_ids=None, reset_sync_state=True, eta_seconds=0):
        """Cron/manual: enqueue đồng bộ crm.lead theo danh sách ID truyền vào."""
        # self._th_check_admin_sync_permission()
        ids_to_sync = self._th_parse_crm_lead_sync_ids(record_ids)
        if not ids_to_sync:
            return 0

        records = self.sudo().browse(ids_to_sync).exists()
        if not records:
            return 0

        syncable_records = records._th_filter_syncable_domain()
        if not syncable_records:
            return 0

        if reset_sync_state:
            syncable_records.with_context(th_sync=True).write({
                'th_b2b_sync_state': False,
                'th_b2b_sync_retry_count': 0,
                'th_b2b_sync_next_retry_at': False,
            })

        return self._th_enqueue_cron_sync_jobs(records=syncable_records, eta_seconds=eta_seconds)

    @api.model
    def action_server_sync_selected_bcm_leads(self):
        """Action server: đồng bộ các cơ hội CRM được chọn."""
        # self._th_check_admin_sync_permission()
        active_ids = self.env.context.get('active_ids') or []
        if not active_ids:
            raise UserError("Vui lòng chọn ít nhất 1 cơ hội để đồng bộ.")

        queued_jobs = self.th_cron_sync_bcm_by_ids(record_ids=active_ids, reset_sync_state=True, eta_seconds=0)
        if not queued_jobs:
            raise UserError("Không có cơ hội hợp lệ để đồng bộ.")

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Đồng bộ CRM B2B',
                'message': f'Đã tạo {queued_jobs} job đồng bộ cho các cơ hội đã chọn.',
                'type': 'success',
                'sticky': False,
            }
        }
