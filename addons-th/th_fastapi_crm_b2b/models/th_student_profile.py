# -*- coding: utf-8 -*-
import logging
from odoo import api, models
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class ThStudentProfile(models.Model):
    _name = 'th.student.profile'
    _inherit = ['th.student.profile', 'th.b2b.cron.sync.mixin']

    _TH_CRON_ENDPOINT = '/api/student_profiles'
    _TH_CRON_BUILDER = '_th_build_payload'
    _TH_SYNC_API_TYPE = 'bcm'

    def _th_build_payload(self, rec):
        """
        Xây dựng payload hồ sơ gửi sang BCM.
        """
        try:
            return {
                "name": getattr(rec, "name", None),
                "th_uuid": getattr(rec, "th_uuid", None),
                "th_customer_code": getattr(rec, "th_customer_code", None),

                "th_lead_id": getattr(rec.th_lead_id, "th_uuid", None) if getattr(rec, "th_lead_id", None) else None,
                "th_last_check": rec.th_last_check.strftime('%Y-%m-%d %H:%M:%S') if getattr(rec, "th_last_check",
                                                                                            None) else None,
                "stage": getattr(rec.stage_id, "name", None) if getattr(rec, "stage_id", None) else None,
                "th_status_group": getattr(rec.th_status_group_id, "name", None) if getattr(rec, "th_status_group_id",
                                                                                            None) else None,
                "th_name": getattr(rec.th_lead_id, "name", None) if getattr(rec, "th_lead_id", None) else None,

                "th_admissions_region": getattr(rec.th_admissions_region_id, "name", None) if getattr(rec,
                                                                                                      "th_admissions_region_id",
                                                                                                      None) else None,
                "th_admissions_station": getattr(rec.th_admissions_station_id, "name", None) if getattr(rec,
                                                                                                        "th_admissions_station_id",
                                                                                                        None) else None,
                "th_major": getattr(rec.th_major_id, "name", None) if getattr(rec, "th_major_id", None) else None,
                "user_name": getattr(rec.user_id, "name", None) if getattr(rec, "user_id", None) else None,
                "th_graduation_system": getattr(rec.th_graduation_system_id, "name", None) if getattr(rec,
                                                                                                      "th_graduation_system_id",
                                                                                                      None) else None,
                "th_training_system": getattr(rec.th_training_system_id, "name", None) if getattr(rec,
                                                                                                  "th_training_system_id",
                                                                                                  None) else None,
                "th_status_group_lead": getattr(rec.th_status_group_lead_id, "name", None) if getattr(rec,
                                                                                                      "th_status_group_lead_id",
                                                                                                      None) else None,
                "th_status_detail_lead": getattr(rec.th_status_detail_lead_id, "name", None) if getattr(rec,
                                                                                                        "th_status_detail_lead_id",
                                                                                                        None) else None,

                "th_settlement_date": rec.th_settlement_date.isoformat() if getattr(rec, "th_settlement_date",
                                                                                    None) else None,
                "th_level_up_date_getfly": rec.th_level_up_date_getfly.isoformat() if getattr(rec,
                                                                                              "th_level_up_date_getfly",
                                                                                              None) else None,
                "th_l8_aof_date": rec.th_l8_aof_date.isoformat() if getattr(rec, "th_l8_aof_date", None) else None,
                "th_customer_code_aum": getattr(rec, "th_customer_code_aum", None),

                "th_check_exist": bool(getattr(rec, "th_check_exist", False)),
                "th_first_and_last_name": getattr(rec, "th_partner_name", None),
                "th_partner_name": getattr(rec, "th_partner_name", None),
                "th_partner_phone": getattr(rec, "th_partner_phone", None),
                "th_partner_phone2": getattr(rec, "th_partner_phone2", None),
                "th_partner_email": getattr(rec, "th_partner_email", None),

                "th_date_of_delivery": rec.th_date_of_delivery.isoformat() if getattr(rec, "th_date_of_delivery",
                                                                                      None) else None,
                "th_date_of_receipt": rec.th_date_of_receipt.isoformat() if getattr(rec, "th_date_of_receipt",
                                                                                    None) else None,
                "th_handover_session": getattr(rec.th_handover_list_id, "name", None) if getattr(rec,
                                                                                                 "th_handover_list_id",
                                                                                                 None) else None,
                "th_reason": getattr(rec, "th_reason", None),

                "th_handover_status": getattr(rec, "th_handover_status", None),
                "th_profile_status": getattr(rec, "th_profile_status", None),

                "th_cover_profile": getattr(rec, "th_cover_profile", None),
                "th_profile_image": getattr(rec, "th_profile_image", None),
                "th_profile_degree": getattr(rec, "th_profile_degree", None),
                "th_profile_graduate": getattr(rec, "th_profile_graduate", None),
                "th_profile_transcript": getattr(rec, "th_profile_transcript", None),
                "th_school_profile": getattr(rec, "th_school_profile", None),
                "th_pdk": getattr(rec, "th_pdk", None),
                "th_citizen_identification": getattr(rec, "th_citizen_identification", None),
                "th_curriculum_vitae": getattr(rec, "th_curriculum_vitae", None),
                "th_score_transfer": getattr(rec, "th_score_transfer", None),
                "th_other": getattr(rec, "th_other", None),

                "th_subject_score_1": float(getattr(rec, "th_subject_score_1", 0.0) or 0.0),
                "th_subject_score_2": float(getattr(rec, "th_subject_score_2", 0.0) or 0.0),
                "th_subject_score_3": float(getattr(rec, "th_subject_score_3", 0.0) or 0.0),
                "th_12_performance": getattr(rec, "th_12_performance", None),
                "th_12_conduct": getattr(rec, "th_12_conduct", None),

                "th_subject_score_11_1": float(getattr(rec, "th_subject_score_11_1", 0.0) or 0.0),
                "th_subject_score_11_2": float(getattr(rec, "th_subject_score_11_2", 0.0) or 0.0),
                "th_subject_score_11_3": float(getattr(rec, "th_subject_score_11_3", 0.0) or 0.0),
                "th_11_performance": getattr(rec, "th_11_performance", None),
                "th_11_conduct": getattr(rec, "th_11_conduct", None),

                "th_subject_score_10_1": float(getattr(rec, "th_subject_score_10_1", 0.0) or 0.0),
                "th_subject_score_10_2": float(getattr(rec, "th_subject_score_10_2", 0.0) or 0.0),
                "th_subject_score_10_3": float(getattr(rec, "th_subject_score_10_3", 0.0) or 0.0),
                "th_10_performance": getattr(rec, "th_10_performance", None),
                "th_10_conduct": getattr(rec, "th_10_conduct", None),
                "th_medium_score_in4": float(getattr(rec, "th_medium_score_in4", 0.0) or 0.0),
                "th_medium_score_in10": float(getattr(rec, "th_medium_score_in10", 0.0) or 0.0),

                "th_graduation_rank": getattr(rec, "th_graduation_rank", None),
                "th_unit_for_work": getattr(rec, "th_unit_for_work", None),
                "th_awarding_diplomas": getattr(rec, "th_awarding_diplomas", None),
                "th_major_studied": getattr(rec, "th_major_studied", None),
                "th_high_school": getattr(rec, "th_high_school", None),
                "th_graduation_year": getattr(rec, "th_graduation_year", None),
                "th_form_of_train": getattr(rec, "th_form_of_train", None),
                "th_certificate_number": getattr(rec, "th_certificate_number", None),
                "th_reference_number": getattr(rec, "th_reference_number", None),
                "th_job": getattr(rec, "th_job", None),
                "th_reusable_source_name": getattr(rec, "th_reusable_source_name", None),
                "th_date_iden": rec.th_date_iden.isoformat() if getattr(rec, "th_date_iden", None) else None,

                "th_street": getattr(rec, "th_street", None),
                "th_ward": getattr(rec.th_ward_id, "name", None) if getattr(rec, "th_ward_id", None) else None,
                "th_district": getattr(rec.th_district_id, "name", None) if getattr(rec, "th_district_id",
                                                                                    None) else None,
                "th_state": getattr(rec.th_state_id, "name", None) if getattr(rec, "th_state_id", None) else None,
                "th_country": getattr(rec.th_country_id, "name", None) if getattr(rec, "th_country_id", None) else None,

                "th_street_permanent": getattr(rec, "th_street_permanent", None),
                "th_ward_permanent": getattr(rec.th_ward_permanent_id, "name", None) if getattr(rec,
                                                                                                "th_ward_permanent_id",
                                                                                                None) else None,
                "th_district_permanent": getattr(rec.th_district_permanent_id, "name", None) if getattr(rec,
                                                                                                        "th_district_permanent_id",
                                                                                                        None) else None,
                "th_state_permanent": getattr(rec.th_state_permanent_id, "name", None) if getattr(rec,
                                                                                                  "th_state_permanent_id",
                                                                                                  None) else None,
                "th_country_permanent": getattr(rec.th_country_permanent_id, "name", None) if getattr(rec,
                                                                                                      "th_country_permanent_id",
                                                                                                      None) else None,

                "th_ethnicity": getattr(rec.th_ethnicity_id, "name", None) if getattr(rec, "th_ethnicity_id",
                                                                                      None) else None,
                "th_religion": getattr(rec.th_religion_id, "name", None) if getattr(rec, "th_religion_id",
                                                                                    None) else None,
                "th_gender": getattr(rec, "th_gender", None),
                "th_birthday": rec.th_birthday.isoformat() if getattr(rec, "th_birthday", None) else None,
                "th_place_of_birth": getattr(rec.th_place_of_birth_id, "name", None) if getattr(rec,
                                                                                                "th_place_of_birth_id",
                                                                                                None) else None,

                "th_father_name": getattr(rec, "th_father_name", None),
                "th_father_job": getattr(rec, "th_father_job", None),
                "th_father_birther": getattr(rec, "th_father_birther", None),

                "th_mother_name": getattr(rec, "th_mother_name", None),
                "th_mother_job": getattr(rec, "th_mother_job", None),
                "th_mother_birther": getattr(rec, "th_mother_birther", None),

                "th_relative_name": getattr(rec, "th_relative_name", None),
                "th_relative_job": getattr(rec, "th_relative_job", None),
                "th_relative_birther": getattr(rec, "th_relative_birther", None),

                "th_origin_id": getattr(rec.th_origin_id, "th_uuid", None) if getattr(rec, "th_origin_id",
                                                                                      None) else None,
                "th_decision_name": getattr(rec, "th_decision_name", None),
                "th_decision_date": rec.th_decision_date.isoformat() if getattr(rec, "th_decision_date",
                                                                                None) else None,
                "th_student_code": getattr(rec, "th_student_code", None),
            }
        except Exception as e:
            self._th_log_api(
                'error',
                f"Lỗi xây dựng payload hồ sơ CRM: {str(e)}",
                {},
                '_th_build_payload'
            )
            raise

    @api.model_create_multi
    def create(self, vals_list):
        res = super(ThStudentProfile, self).create(vals_list)
        if not self.env.context.get('th_sync'):
            for record in res:
                if not record.th_uuid:
                    _logger.warning("Hồ sơ %s không có th_uuid, bỏ qua đồng bộ", record.name)
                    continue
                # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa tạo bản ghi
                data = self._th_build_payload(record.sudo())
                record._th_push_to_outbox(
                    'POST',
                    '/api/student_profiles',
                    [data],
                    th_module='crm',
                )
        return res

    def write(self, vals):
        """Đẩy sự kiện cập nhật hồ sơ vào outbox; cron CRM xử lý 1 ngày/lần."""
        result = super().write(vals)

        archive_action = self.env.context.get('archive_action', False)
        if archive_action or self.env.context.get('th_sync'):
            return result

        for record in self:
            if not record.th_uuid:
                _logger.warning("Hồ sơ %s không có th_uuid, bỏ qua đồng bộ", record.name)
                continue
            # sudo() để đảm bảo build payload không phụ thuộc quyền của user vừa cập nhật bản ghi
            data = self._th_build_payload(record.sudo())
            record._th_push_to_outbox(
                'PUT',
                '/api/student_profiles',
                data,
                th_module='crm',
            )

        return result

    def unlink(self):
        if not self.env.context.get('th_sync'):
            for rec in self:
                if not rec.th_uuid:
                    continue
                rec._th_push_to_outbox(
                    'DELETE',
                    '/api/student_profiles',
                    {},
                    th_module='crm',
                )

        return super(ThStudentProfile, self).unlink()
