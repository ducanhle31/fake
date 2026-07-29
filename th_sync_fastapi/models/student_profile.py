import logging
from odoo import api, fields
from odoo.models import BaseModel
from odoo.exceptions import UserError
from ..sync_helper_one_way import THSyncHelper

_logger = logging.getLogger(__name__)


class StudentProfile(BaseModel):
    _name = "th.student.profile"
    _inherit = ["th.student.profile", "th.intermediate.table"]
    def get_data_sync(self, rec, is_mapping=True):
        data = {
            'th_lead_id': rec.th_lead_id.id if rec.th_lead_id else False,
            'th_date_of_delivery': rec.th_date_of_delivery.isoformat() if rec.th_date_of_delivery else False,
            'th_handover_status': rec.th_handover_status if rec.th_handover_status else False,
            'th_date_of_receipt': rec.th_date_of_receipt.isoformat() if rec.th_date_of_receipt else False,
            'th_profile_status': rec.th_profile_status if rec.th_profile_status else False,
            'th_calling_status_id': rec.th_calling_status_id.id if rec.th_calling_status_id else False,
            'th_reason': rec.th_reason if rec.th_reason else False,
            'th_cover_profile': rec.th_cover_profile if rec.th_cover_profile else False,
            'th_profile_image': rec.th_profile_image if rec.th_profile_image else False,
            'th_profile_degree': rec.th_profile_degree if rec.th_profile_degree else False,
            'th_profile_graduate': rec.th_profile_graduate if rec.th_profile_graduate else False,
            'th_profile_transcript': rec.th_profile_transcript if rec.th_profile_transcript else False,
            'th_school_profile': rec.th_school_profile if rec.th_school_profile else False,
            'th_pdk': rec.th_pdk if rec.th_pdk else False,
            'th_citizen_identification': rec.th_citizen_identification if rec.th_citizen_identification else False,
            'th_score_transfer': rec.th_score_transfer if rec.th_score_transfer else False,
            'th_other': rec.th_other if rec.th_other else False,
            'th_job': rec.th_job if rec.th_job else False,
            'th_unit_for_work': rec.th_unit_for_work if rec.th_unit_for_work else False,
            'th_awarding_diplomas': rec.th_awarding_diplomas if rec.th_awarding_diplomas else False,
            'th_high_school': rec.th_high_school if rec.th_high_school else False,
            'th_major_studied': rec.th_major_studied if rec.th_major_studied else False,
            'th_graduation_rank': rec.th_graduation_rank if rec.th_graduation_rank else False,
            'th_graduation_year': rec.th_graduation_year if rec.th_graduation_year else False,
            'th_form_of_train': rec.th_form_of_train if rec.th_form_of_train else False,
            'th_certificate_number': rec.th_certificate_number if rec.th_certificate_number else False,
            'th_reference_number': rec.th_reference_number if rec.th_reference_number else False,
            'th_subject_score_1': rec.th_subject_score_1 if rec.th_subject_score_1 else False,
            'th_subject_score_2': rec.th_subject_score_2 if rec.th_subject_score_2 else False,
            'th_subject_score_3': rec.th_subject_score_3 if rec.th_subject_score_3 else False,
            'th_medium_score_in4': rec.th_medium_score_in4 if rec.th_medium_score_in4 else False,
            'th_medium_score_in10': rec.th_medium_score_in10 if rec.th_medium_score_in10 else False,
            'th_12_performance': rec.th_12_performance if rec.th_12_performance else False,
            'th_12_conduct': rec.th_12_conduct if rec.th_12_conduct else False,
            'th_subject_score_11_1': rec.th_subject_score_11_1 if rec.th_subject_score_11_1 else False,
            'th_subject_score_11_2': rec.th_subject_score_11_2 if rec.th_subject_score_11_2 else False,
            'th_subject_score_11_3': rec.th_subject_score_11_3 if rec.th_subject_score_11_3 else False,
            'th_11_performance': rec.th_11_performance if rec.th_11_performance else False,
            'th_11_conduct': rec.th_11_conduct if rec.th_11_conduct else False,
            'th_subject_score_10_1': rec.th_subject_score_10_1 if rec.th_subject_score_10_1 else False,
            'th_subject_score_10_2': rec.th_subject_score_10_2 if rec.th_subject_score_10_2 else False,
            'th_subject_score_10_3': rec.th_subject_score_10_3 if rec.th_subject_score_10_3 else False,
            'th_10_performance': rec.th_10_performance if rec.th_10_performance else False,
            'th_10_conduct': rec.th_10_conduct if rec.th_10_conduct else False,
            'th_father_name': rec.th_father_name if rec.th_father_name else False,
            'th_father_job': rec.th_father_job if rec.th_father_job else False,
            'th_father_birther': rec.th_father_birther if rec.th_father_birther else False,
            'th_mother_name': rec.th_mother_name if rec.th_mother_name else False,
            'th_mother_job': rec.th_mother_job if rec.th_mother_job else False,
            'th_mother_birther': rec.th_mother_birther if rec.th_mother_birther else False,
            'th_relative_name': rec.th_relative_name if rec.th_relative_name else False,
            'th_relative_job': rec.th_relative_job if rec.th_relative_job else False,
            'th_relative_birther': rec.th_relative_birther if rec.th_relative_birther else False,
        }
        data_send = {
            'th_lead_id': self.sudo()._find_external_id(th_internal_id=rec.th_lead_id.id, th_model_name='crm.lead')  if rec.th_lead_id else False,
            'th_date_of_delivery': rec.th_date_of_delivery.isoformat() if rec.th_date_of_delivery else False,
            'th_handover_status': rec.th_handover_status if rec.th_handover_status else False,
            'th_date_of_receipt': rec.th_date_of_receipt.isoformat() if rec.th_date_of_receipt else False,
            'th_profile_status': rec.th_profile_status if rec.th_profile_status else False,
            'th_calling_status_id': rec.th_calling_status_id.id if rec.th_calling_status_id else False,
            'th_reason': rec.th_reason if rec.th_reason else False,
            'th_cover_profile': rec.th_cover_profile if rec.th_cover_profile else False,
            'th_profile_image': rec.th_profile_image if rec.th_profile_image else False,
            'th_profile_degree': rec.th_profile_degree if rec.th_profile_degree else False,
            'th_profile_graduate': rec.th_profile_graduate if rec.th_profile_graduate else False,
            'th_profile_transcript': rec.th_profile_transcript if rec.th_profile_transcript else False,
            'th_school_profile': rec.th_school_profile if rec.th_school_profile else False,
            'th_pdk': rec.th_pdk if rec.th_pdk else False,
            'th_citizen_identification': rec.th_citizen_identification if rec.th_citizen_identification else False,
            'th_score_transfer': rec.th_score_transfer if rec.th_score_transfer else False,
            'th_other': rec.th_other if rec.th_other else False,
            'th_job': rec.th_job if rec.th_job else False,
            'th_unit_for_work': rec.th_unit_for_work if rec.th_unit_for_work else False,
            'th_awarding_diplomas': rec.th_awarding_diplomas if rec.th_awarding_diplomas else False,
            'th_high_school': rec.th_high_school if rec.th_high_school else False,
            'th_major_studied': rec.th_major_studied if rec.th_major_studied else False,
            'th_graduation_rank': rec.th_graduation_rank if rec.th_graduation_rank else False,
            'th_graduation_year': rec.th_graduation_year if rec.th_graduation_year else False,
            'th_form_of_train': rec.th_form_of_train if rec.th_form_of_train else False,
            'th_certificate_number': rec.th_certificate_number if rec.th_certificate_number else False,
            'th_reference_number': rec.th_reference_number if rec.th_reference_number else False,
            'th_subject_score_1': rec.th_subject_score_1 if rec.th_subject_score_1 else False,
            'th_subject_score_2': rec.th_subject_score_2 if rec.th_subject_score_2 else False,
            'th_subject_score_3': rec.th_subject_score_3 if rec.th_subject_score_3 else False,
            'th_medium_score_in4': rec.th_medium_score_in4 if rec.th_medium_score_in4 else False,
            'th_medium_score_in10': rec.th_medium_score_in10 if rec.th_medium_score_in10 else False,
            'th_12_performance': rec.th_12_performance if rec.th_12_performance else False,
            'th_12_conduct': rec.th_12_conduct if rec.th_12_conduct else False,
            'th_subject_score_11_1': rec.th_subject_score_11_1 if rec.th_subject_score_11_1 else False,
            'th_subject_score_11_2': rec.th_subject_score_11_2 if rec.th_subject_score_11_2 else False,
            'th_subject_score_11_3': rec.th_subject_score_11_3 if rec.th_subject_score_11_3 else False,
            'th_11_performance': rec.th_11_performance if rec.th_11_performance else False,
            'th_11_conduct': rec.th_11_conduct if rec.th_11_conduct else False,
            'th_subject_score_10_1': rec.th_subject_score_10_1 if rec.th_subject_score_10_1 else False,
            'th_subject_score_10_2': rec.th_subject_score_10_2 if rec.th_subject_score_10_2 else False,
            'th_subject_score_10_3': rec.th_subject_score_10_3 if rec.th_subject_score_10_3 else False,
            'th_10_performance': rec.th_10_performance if rec.th_10_performance else False,
            'th_10_conduct': rec.th_10_conduct if rec.th_10_conduct else False,
            'th_father_name': rec.th_father_name if rec.th_father_name else False,
            'th_father_job': rec.th_father_job if rec.th_father_job else False,
            'th_father_birther': rec.th_father_birther if rec.th_father_birther else False,
            'th_mother_name': rec.th_mother_name if rec.th_mother_name else False,
            'th_mother_job': rec.th_mother_job if rec.th_mother_job else False,
            'th_mother_birther': rec.th_mother_birther if rec.th_mother_birther else False,
            'th_relative_name': rec.th_relative_name if rec.th_relative_name else False,
            'th_relative_job': rec.th_relative_job if rec.th_relative_job else False,
            'th_relative_birther': rec.th_relative_birther if rec.th_relative_birther else False,
        } if is_mapping else None
        return data, data_send

    @api.model
    def th_trigger_student_profile(self, records, action):
        for rec in records:
            th_data, th_data_send = self.get_data_sync(rec)
            val = {
                'name': rec.name,
                'th_type_sync': 'ontime',
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_system': 'b2b',
            }
            if action == 'create_or_update':
                val['th_data_send'] = th_data_send
                self.sudo().th_func_create_or_update(val)
            elif action == 'delete':
                self.sudo().th_func_delete(val)

