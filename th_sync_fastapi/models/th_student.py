from odoo import models, api

class ThStudent(models.Model):
    _name = "th.student"
    _inherit = ["th.student", "th.intermediate.table"]

    def get_data_sync(self, rec, action, th_type_sync):
        data = {
            'th_semester': rec.th_semester if rec.th_semester else '0',
            'name': rec.name if rec.name else False,
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_major_id': rec.th_major_id.id if rec.th_major_id else False,
            'th_class': rec.th_class if rec.th_class else False,
            'th_specialization_class': rec.th_specialization_class if rec.th_specialization_class else False,
            'th_user_sam': rec.th_user_id.name if rec.th_user_id else False,
            'th_student_code': rec.th_student_code if rec.th_student_code else False,
            'th_status': rec.th_status if rec.th_status else False,
            'th_student_status_particular': rec.th_student_status_particular.id if rec.th_student_status_particular else False,
            'th_status_category_id': rec.th_status_category_id.id if rec.th_status_category_id else False,
            'th_partner_id': rec.th_partner_id.id if rec.th_partner_id else False,
            'th_group': rec.th_group if rec.th_group else False,
            'th_fee_status': rec.th_fee_status if rec.th_fee_status else False,
            'th_fee_status_particular': rec.th_fee_status_particular.id if rec.th_fee_status_particular else False,
            'th_paid_address': rec.th_paid_address if rec.th_paid_address else False,
            'th_owner_id': rec.th_owner_id.id if rec.th_owner_id else False,
            'th_source_group_id': rec.th_source_group_id.id if rec.th_source_group_id else False,
            'th_admission_num': rec.th_admission_num if rec.th_admission_num else False,
            'th_acceptance': rec.th_acceptance if rec.th_acceptance else False,
            'th_exempted_sub': rec.th_exempted_sub if rec.th_exempted_sub else False,
            'th_exempted_sub_detail_id': rec.th_exempted_sub_detail_id.id if rec.th_exempted_sub_detail_id else False,
            'th_internship_detail_id': rec.th_internship_detail_id.id if rec.th_internship_detail_id else False,
            'th_learning_status_id': rec.th_learning_status_id.id if rec.th_learning_status_id else False,
            'th_next_check': rec.th_next_check.isoformat() if rec.th_next_check else False,
            'th_status_detail_id': rec.th_status_detail_id.id if rec.th_status_detail_id else False,
            'th_subject_registration_status': rec.th_subject_registration_status if rec.th_subject_registration_status else False,
            'th_graduation_system_id': rec.th_graduation_system_id.id if rec.th_graduation_system_id else False,

            'th_stop_learning_particular': rec.th_stop_learning_particular if rec.th_stop_learning_particular else False,
            'th_reason_stop_learning': rec.th_reason_stop_learning if rec.th_reason_stop_learning else False,
            'th_stop_learning_date': rec.th_stop_learning_date.isoformat() if rec.th_stop_learning_date else False,
            'th_description': rec.th_description if rec.th_description else False,
        }
        data_send = data.copy()
        data_send.update({
            'th_origin_id': self.sudo()._find_external_id(th_internal_id=rec.th_origin_id.id, th_model_name='th.origin') if rec.th_origin_id else False,
            'th_major_id': self.sudo()._find_external_id(th_internal_id=rec.th_major_id.id, th_model_name='th.major') if rec.th_major_id else False,
            'th_student_status_particular': self.sudo()._find_external_id(th_internal_id=rec.th_student_status_particular.id, th_model_name='th.status.student.particular') if rec.th_student_status_particular else False,
            'th_status_category_id': self.sudo()._find_external_id(th_internal_id=rec.th_status_category_id.id, th_model_name='th.status.category') if rec.th_status_category_id else False,
            'th_partner_id': self.sudo()._find_external_id(th_internal_id=rec.th_partner_id.id, th_model_name='res.partner') if rec.th_partner_id else False,
            'th_fee_status_particular': self.sudo()._find_external_id(th_internal_id=rec.th_fee_status_particular.id, th_model_name='th.fee.status.particular') if rec.th_fee_status_particular else False,
            'th_owner_id': self.sudo()._find_external_id(th_internal_id=rec.th_owner_id.id, th_model_name='th.ownership.unit') if rec.th_owner_id else False,
            'th_source_group_id': self.sudo()._find_external_id(th_internal_id=rec.th_source_group_id.id, th_model_name='th.source.group') if rec.th_source_group_id else False,
            'th_exempted_sub_detail_id': self.sudo()._find_external_id(th_internal_id=rec.th_exempted_sub_detail_id.id, th_model_name='th.exempted.subject') if rec.th_exempted_sub_detail_id else False,
            'th_internship_detail_id': self.sudo()._find_external_id(th_internal_id=rec.th_internship_detail_id.id, th_model_name='th.internship.conditions') if rec.th_internship_detail_id else False,
            'th_learning_status_id': self.sudo()._find_external_id(th_internal_id=rec.th_learning_status_id.id, th_model_name='th.student.status') if rec.th_learning_status_id else False,
            'th_status_detail_id': self.sudo()._find_external_id(th_internal_id=rec.th_status_detail_id.id, th_model_name='th.student.status.detail') if rec.th_status_detail_id else False,
            'th_subject_registration_status': self.sudo()._find_external_id(th_internal_id=rec.th_subject_registration_status.id, th_model_name='th.subject.registration.status') if rec.th_subject_registration_status else False,
            'th_graduation_system_id': self.sudo()._find_external_id(th_internal_id=rec.th_graduation_system_id.id, th_model_name='th.graduation.system') if rec.th_graduation_system_id else False,
        })
        if not data_send['th_partner_id'] and action == 'create_or_update': # partner mới
            partner = rec.th_partner_id
            data['partner_info'] = {
                'th_customer_code': partner.th_customer_code if partner.th_customer_code else False,
                'name': partner.name if partner.name else False,
                'phone': partner.phone if partner.phone else False,
                'th_phone2': partner.th_phone2 if partner.th_phone2 else False,
                'email': partner.email if partner.email else False,
                'th_gender': partner.th_gender if partner.th_gender else False,
                'title': partner.title.id if partner.title else False,
                'th_birthday': partner.th_birthday.isoformat() if partner.th_birthday else False,
                'function': partner.function if partner.function else False,
                'th_citizen_identification': partner.th_citizen_identification if partner.th_citizen_identification else False,
                'th_date_identification': partner.th_date_identification.isoformat() if partner.th_date_identification else False,
                'th_place_identification': partner.th_place_identification if partner.th_place_identification else False,
                'vat': partner.vat if partner.vat else False,
                'lang': partner.lang if partner.lang else False,
                # liên hệ
                'street': partner.street if partner.street else False,
                'th_ward_id': partner.th_ward_id.id if partner.th_ward_id else False,
                'th_district_id': partner.th_district_id.id if partner.th_district_id else False,
                'state_id': partner.state_id.id if partner.state_id else False,
                'country_id': partner.country_id.code if partner.country_id else False,
                # địa chỉ thường trú
                'th_street': partner.th_street if partner.th_street else False,
                'th_ward_permanent_id': partner.th_ward_permanent_id.id if partner.th_ward_permanent_id else False,
                'th_district_permanent_id': partner.th_district_permanent_id.id if partner.th_district_permanent_id else False,
                'th_state_id': partner.th_state_id.id if partner.th_state_id else False,
                'th_country_id': partner.th_country_id.code if partner.th_country_id else False,

                'th_place_of_birth_id': partner.th_place_of_birth_id.id if partner.th_place_of_birth_id else False,
                'th_ethnicity_id': partner.th_ethnicity_id.id if partner.th_ethnicity_id else False,
                'th_religion_id': partner.th_religion_id.id if partner.th_religion_id else False,
                'th_module_ids': partner.th_module_ids.mapped('th_module_b2b_id') if partner.th_module_ids else False,
            }
            data_send['partner_info'] = data['partner_info'].copy()
        return data, data_send

    @api.model
    def th_trigger_student(self, records, action, th_type_sync='an_hour'):
        for rec in records:
            mapping = self.env['th.mapping.id'].sudo().search(
                [('th_internal_id', '=', rec.id),('th_external_id', '!=', False),('th_model_name', '=', 'th.student')], limit=1)
            if rec.th_owner_id.th_is_sync == True or mapping:
                if mapping:
                    old_values = rec._context.get('old_values', {}).values()
                    th_data = self.optimal_data(rec, list(old_values))
                    val = {
                        'name': rec.name,
                        'th_type_sync': th_type_sync,
                        'th_internal_id': rec.id,
                        'th_data': th_data,
                        'th_system': 'b2b',
                    }
                    if action == 'create_or_update':
                        val['th_data_send'] = th_data[0]
                        self.sudo().th_func_create_or_update(val)
                    elif action == 'delete':
                        self.sudo().th_func_delete(val)
                else:
                    th_data, th_data_send = self.get_data_sync(rec, action, th_type_sync)
                    val = {
                        'name': rec.name,
                        'th_type_sync': th_type_sync,
                        'th_internal_id': rec.id,
                        'th_data': th_data,
                        'th_module_id': self.env.ref('th_setup_parameters.th_srm_module').id,
                        'th_system': 'b2b',
                    }
                    if action == 'create_or_update':
                        val['th_data_send'] = th_data_send
                        self.sudo().th_func_create_or_update(val)
                    elif action == 'delete':
                        self.sudo().th_func_delete(val)
