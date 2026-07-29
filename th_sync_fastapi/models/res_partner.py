import logging
from odoo import models, fields, api
from odoo.tools.view_validation import relaxng

_logger = logging.getLogger(__name__)
class ResPartner(models.Model):
    _name = "res.partner"
    _inherit = ["res.partner", "th.intermediate.table"]


    def map_data_res_partner_from_sync(self, data_send):
        data = data_send.copy()
        data.update({
            'title': self.sudo()._find_internal_id(th_external_id=data_send.get('title'),
                                                   th_model_name='res.partner.title') if data_send.get('title') else False,
            'th_ward_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_ward_id'),
                                                        th_model_name='th.country.ward') if data_send.get('th_ward_id') else False,
            'th_district_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_district_id'),
                                                            th_model_name='th.country.district') if data_send.get('th_district_id') else False,
            'state_id': self.sudo()._find_internal_id(th_external_id=data_send.get('state_id'),
                                                      th_model_name='res.country.state') if data_send.get('state_id') else False,
            'th_ward_permanent_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_ward_permanent_id'),
                                                                  th_model_name='th.country.ward') if data_send.get('th_ward_permanent_id') else False,
            'th_district_permanent_id':self.sudo()._find_internal_id(th_external_id=data_send.get('th_district_permanent_id'),
                                                                  th_model_name='th.country.district') if data_send.get('th_district_permanent_id') else False,
            'th_state_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_state_id'),
                                                         th_model_name='res.country.state') if data_send.get('th_state_id') else False,
            'th_place_of_birth_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_place_of_birth_id'),
                                                                  th_model_name='res.country.state') if data_send.get('th_place_of_birth_id') else False,
            'th_ethnicity_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_ethnicity_id'),
                                                             th_model_name='th.ethnicity') if data_send.get('th_ethnicity_id') else False,
            'th_religion_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_religion_id'),
                                                            th_model_name='th.religion') if data_send.get('th_religion_id')  else False,
        })
        return data

    def get_contact_data_sync(self, partner, action, th_type_sync='ontime'):
        """
        Chuẩn bị dữ liệu đối tác để đồng bộ với hệ thống bên ngoài qua FastAPI.

            Args:
                partner: Bản ghi (res.partner).
                action: Loại hành động ('update' hoặc khác).
                th_type_sync: Kiểu đồng bộ (mặc định 'ontime').

            Returns:
                Tuple chứa dữ liệu đối tác (`data`) và dữ liệu đã chuyển đổi (`data_send`).
        """
        data = {
            'th_customer_code': partner.th_customer_code if partner.th_customer_code else False,
            'name': partner.name if partner.name else False,
            'phone': partner.phone.strip() if partner.phone else False,
            'th_phone2': partner.th_phone2.strip() if partner.th_phone2 else False,
            'email': partner.email.strip() if partner.email else False,

            'th_gender': partner.th_gender if isinstance(partner.th_gender, str) else False,
            'th_birthday': partner.th_birthday.strftime('%Y-%m-%d') if partner.th_birthday else False,
            'th_place_of_birth_id': str(partner.th_place_of_birth_id.id) if partner.th_place_of_birth_id else False,

            'title': partner.title.id if partner.title else False,
            'function': partner.function.strip() if partner.function else False,
            'th_citizen_identification': partner.th_citizen_identification.strip() if partner.th_citizen_identification else False,
            'th_date_identification': partner.th_date_identification.isoformat() if partner.th_date_identification else False,
            'th_place_identification': partner.th_place_identification.strip() if partner.th_place_identification else False,
            'vat': partner.vat.strip() if partner.vat else False,
            'lang': partner.lang.strip() if partner.lang else False,

            'street': partner.street.strip() if partner.street else False,
            'th_ward_id': partner.th_ward_id.id if partner.th_ward_id else False,
            'th_district_id': partner.th_district_id.id if partner.th_district_id else False,
            'state_id': partner.state_id.id if partner.state_id else False,
            'country_id': partner.country_id.code if partner.country_id else False,

            'th_street': partner.th_street if partner.th_street else False,
            'th_ward_permanent_id': partner.th_ward_permanent_id.id if partner.th_ward_permanent_id else False,
            'th_ethnicity_id': partner.th_ethnicity_id.id if partner.th_ethnicity_id else False,
            'th_religion_id': partner.th_religion_id.id if partner.th_religion_id else False,
            'th_district_permanent_id': partner.th_district_permanent_id.id if partner.th_district_permanent_id else False,
            'th_state_id': partner.th_state_id.id if partner.th_state_id else False,
            'th_country_id': partner.th_country_id.code if partner.th_country_id else False,
            'th_module_ids': partner.th_module_ids.ids if partner.th_module_ids else False,
            'th_apm_contact_trait_ids': partner.th_apm_contact_trait_ids.ids if partner.th_apm_contact_trait_ids else False
        }

        if action == 'update':
            automation = self.env.ref('th_sync_fastapi.th_odoo_trigger_partner_update_'+th_type_sync)
            if not automation:
                return None
            trigger_field_names = automation.trigger_field_ids.mapped('name')
            data = {field: data[field] for field in trigger_field_names if field in data}

        data_send = data.copy()
        data_send.update({
            'th_place_of_birth_id': self.sudo()._find_external_id(th_internal_id=partner.th_place_of_birth_id.id,
                                                                  th_model_name='res.country.state') if partner.th_place_of_birth_id else False,
            'th_ward_id': self.sudo()._find_external_id(th_internal_id=partner.th_ward_id.id,
                                                        th_model_name='th.country.ward') if partner.th_ward_id else False,
            'th_district_id': self.sudo()._find_external_id(th_internal_id=partner.th_district_id.id,
                                                            th_model_name='th.country.district') if partner.th_district_id else False,
            'state_id': self.sudo()._find_external_id(th_internal_id=partner.state_id.id,
                                                      th_model_name='res.country.state') if partner.state_id else False,
            'th_ward_permanent_id': self.sudo()._find_external_id(th_internal_id=partner.th_ward_permanent_id.id,
                                                                  th_model_name='th.country.ward') if partner.th_ward_permanent_id else False,
            'th_district_permanent_id': self.sudo()._find_external_id(th_internal_id=partner.th_district_permanent_id.id,
                                                                      th_model_name='th.country.district') if partner.th_district_permanent_id else False,
            'th_state_id': self.sudo()._find_external_id(th_internal_id=partner.th_state_id.id,
                                                         th_model_name='res.country.state') if partner.th_state_id else False,
            'th_ethnicity_id': self.sudo()._find_external_id(th_internal_id=partner.th_ethnicity_id.id,
                                                             th_model_name='th.ethnicity') if partner.th_ethnicity_id else False,
            'th_religion_id': self.sudo()._find_external_id(th_internal_id=partner.th_religion_id.id,
                                                            th_model_name='th.religion') if partner.th_religion_id else False,
            'title': self.sudo()._find_external_id(th_internal_id=partner.title.id,
                                                   th_model_name='res.partner.title') if partner.title else False,
            # 'th_module_ids': self.sudo()._find_external_id(th_internal_ids=partner.th_module_ids.ids,
            #                                                th_model_name='therp.module') if partner.th_module_ids else False,
        })
        if data_send.get('th_apm_contact_trait_ids',False):
            updated_data = []
            for res in data_send.get('th_apm_contact_trait_ids', []):
                external_id = self.sudo()._find_external_id(th_internal_id=res,
                                                            th_model_name='th.apm.contact.trait') if res else False
                if external_id:
                    updated_data.append(external_id)
            if updated_data:
                data_send['th_apm_contact_trait_ids'] = updated_data
        return data, data_send
    @api.model
    def th_trigger_update_contact(self, records, action, th_type_sync='ontime'):
        for rec in records:
            th_data, th_data_send = self.get_contact_data_sync(rec, action, th_type_sync)
            val = {
                'name': rec.name,
                'th_type_sync': th_type_sync,
                'th_internal_id': rec.id,
                'th_data': th_data,
                'th_data_send': th_data_send,
                'th_system': 'b2b',
            }
            self.sudo().th_func_create_or_update(val)