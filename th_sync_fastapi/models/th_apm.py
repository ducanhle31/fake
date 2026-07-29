from odoo import api, fields
from odoo.exceptions import UserError
from odoo.models import BaseModel

class ThApm(BaseModel):
    _name = "th.apm"
    _inherit = ["th.apm", "th.intermediate.table"]

    # related_th_origin_id = fields.Many2one(related='th_partner_id.th_apm_contact_trait_ids.th_origin_id',
    #                                        string="Dòng sản phẩm",
    #                                        store=True,
    #                                        help="Là trường related các trường trong page đặc điểm để dùng trigger")
    # related_th_apm_trait_id = fields.Many2one(related='th_partner_id.th_apm_contact_trait_ids.th_apm_trait_id',
    #                                           string="Đặc điểm",
    #                                           store=True,
    #                                           help="Là trường related các trường trong page đặc điểm để dùng trigger")

    # related_th_apm_trait_values_ids = fields.Many2many(related='th_partner_id.th_apm_contact_trait_ids.th_apm_trait_value_ids',
    #                                            string="Giá trị", store=True, help="Là trường related các trường trong page đặc điểm để dùng trigger")

    def map_data_apm_from_sync(self, data_send):
        data = data_send.copy()
        data.update({
            'th_partner_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_partner_id'),
                                                        th_model_name='res.partner'),
            'th_channel_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_channel_id'),
                                                        th_model_name='th.info.channel'),
            'th_origin_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_origin_id'),
                                                        th_model_name='th.origin'),
            'th_source_group_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_source_group_id'),
                                                          th_model_name='th.source.group'),
            'th_status_detail_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_status_detail_id'),
                                                                th_model_name='th.status.detail'),
            'th_status_category_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_status_category_id'),
                                                                 th_model_name='th.status.category'),
            'th_ownership_unit_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_ownership_unit_id'),
                                                          th_model_name='th.ownership.unit'),
            'th_product_ids': self.sudo()._find_internal_id(th_external_ids=data_send.get('th_product_ids'),
                                                          th_model_name='product.template'),
            'th_stage_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_stage_id'),
                                                            th_model_name='th.apm.level'),
            'th_apm_team_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_apm_team_id'),
                                                         th_model_name='th.apm.team'),
            'th_campaign_id': self.sudo()._find_internal_id(th_external_id=data_send.get('th_campaign_id'),
                                                            th_model_name='th.apm.campaign'),
        })
        return data

    def get_data_sync(self, rec, action, th_type_sync):
        data = {
            'name': rec.name if rec.name else False,
            'th_ownership_unit_id': rec.th_ownership_unit_id.id if rec.th_ownership_unit_id else False,
            'th_origin_id': rec.th_origin_id.id if rec.th_origin_id else False,
            'th_description': rec.th_description if rec.th_description else False,
            'th_status_category_id': rec.th_status_category_id.id if rec.th_status_category_id else False,
            'th_status_detail_id': rec.th_status_detail_id.id if rec.th_status_detail_id else False,
            'th_channel_id': rec.th_channel_id.id if rec.th_channel_id else False,
            'th_source_group_id': rec.th_source_group_id.id if rec.th_source_group_id else False,
            'th_stage_id': rec.th_stage_id.id if rec.th_stage_id else False,
            'th_last_check': rec.th_last_check.isoformat() if rec.th_last_check else False,
            'th_level_up_date': rec.th_level_up_date.isoformat() if rec.th_level_up_date else False,
            'th_partner_id': rec.th_partner_id.id if rec.th_partner_id else False,
            'th_partner_reference_id': rec.th_partner_reference_id.id if rec.th_partner_reference_id else False,
            'th_campaign_id': rec.th_campaign_id.id if rec.th_campaign_id else False,
            'th_apm_team_id': rec.th_apm_team_id.id if rec.th_apm_team_id else False,
            # 'th_product_category_ids': rec.th_product_category_ids.ids if rec.th_product_category_ids else False,
            'th_product_ids': rec.th_product_ids.ids if rec.th_product_ids else False,
            'th_apm_contact_trait_ids': rec.th_partner_id.th_apm_contact_trait_ids.ids if rec.th_partner_id.th_apm_contact_trait_ids else False
        }
        data_send = data.copy()
        data_send.update({
            'th_ownership_unit_id': self.sudo()._find_external_id(th_internal_id=rec.th_ownership_unit_id.id, th_model_name='th.ownership.unit')  if rec.th_ownership_unit_id else False,
            'th_origin_id': self.sudo()._find_external_id(th_internal_id=rec.th_origin_id.id, th_model_name='th.origin')  if rec.th_origin_id else False,
            'th_status_category_id': self.sudo()._find_external_id(th_internal_id=rec.th_status_category_id.id, th_model_name='th.status.category')  if rec.th_status_category_id else False,
            'th_status_detail_id': self.sudo()._find_external_id(th_internal_id=rec.th_status_detail_id.id, th_model_name='th.status.detail')  if rec.th_status_detail_id else False,
            'th_channel_id': self.sudo()._find_external_id(th_internal_id=rec.th_channel_id.id, th_model_name='th.info.channel')  if rec.th_channel_id else False,
            'th_source_group_id': self.sudo()._find_external_id(th_internal_id=rec.th_source_group_id.id, th_model_name='th.source.group')  if rec.th_source_group_id else False,
            'th_stage_id': self.sudo()._find_external_id(th_internal_id=rec.th_stage_id.id, th_model_name='th.apm.level') if rec.th_stage_id else False,
            'th_partner_id': self.sudo()._find_external_id(th_internal_id=rec.th_partner_id.id, th_model_name='res.partner') if rec.th_partner_id else False,
            'th_partner_reference_id': self.sudo()._find_external_id(th_internal_id=rec.th_partner_reference_id.id, th_model_name='res.partner') if rec.th_partner_reference_id else False,
            'th_campaign_id': self.sudo()._find_external_id(th_internal_id=rec.th_campaign_id.id, th_model_name='th.apm.campaign') if rec.th_campaign_id else False,
            # 'th_product_category_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_product_category_ids.ids,
            #                                                th_model_name='product.category') if rec.th_product_category_ids else False,
            'th_apm_team_id': self.sudo()._find_external_id(th_internal_id=rec.th_apm_team_id.id,
                                                            th_model_name='th.apm.team') if rec.th_apm_team_id else False,
            'th_product_ids': self.sudo()._find_external_id(th_internal_ids=rec.th_product_ids.product_tmpl_id.ids,
                                                           th_model_name='product.template') if rec.th_product_ids else False,
        })
        if data_send['th_apm_contact_trait_ids']:
            updated_data = []
            for res in data_send.get('th_apm_contact_trait_ids', []):
                external_id = self.sudo()._find_external_id(th_internal_id=res,
                                                            th_model_name='th.apm.contact.trait') if res else False
                if external_id:
                    updated_data.append(external_id)
            if updated_data:
                data_send['th_apm_contact_trait_ids'] = updated_data
        if not data_send['th_partner_id']: # partner mới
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

            if action == 'delete':
                automation = self.env.ref('th_sync_fastapi.th_odoo_trigger_th_apm_delete_' + th_type_sync)
                if not automation:
                    return None
                trigger_field_names = automation.trigger_field_ids.mapped('name')
                data = {field: data[field] for field in trigger_field_names if field in data}

            if 'partner_info' in data:
                data_send['partner_info'] = data['partner_info'].copy()
             # or set a default value
                data_send['partner_info'].update({
                    'th_module_ids': partner.th_module_ids.mapped('th_module_b2b_id') if partner.th_module_ids else [],
                    'title': self.sudo()._find_external_id(th_internal_id=partner.title.id, th_model_name='res.partner.title')  if partner.title else False,
                    'th_ward_id': self.sudo()._find_external_id(th_internal_id=partner.th_ward_id.id, th_model_name='th.country.ward')  if partner.th_ward_id else False,
                    'th_district_id': self.sudo()._find_external_id(th_internal_id=partner.th_district_id.id, th_model_name='th.country.district')  if partner.th_district_id else False,
                    'state_id': self.sudo()._find_external_id(th_internal_id=partner.state_id.id, th_model_name='res.country.state')  if partner.state_id else False,
                    'th_ward_permanent_id': self.sudo()._find_external_id(th_internal_id=partner.th_ward_permanent_id.id, th_model_name='th.country.ward')  if partner.th_ward_permanent_id else False,
                    'th_district_permanent_id': self.sudo()._find_external_id(th_internal_id=partner.th_district_permanent_id.id, th_model_name='th.country.district')  if partner.th_district_permanent_id else False,
                    'th_state_id': self.sudo()._find_external_id(th_internal_id=partner.th_state_id.id, th_model_name='res.country.state')  if partner.th_state_id else False,
                    'th_place_of_birth_id': self.sudo()._find_external_id(th_internal_id=partner.th_place_of_birth_id.id, th_model_name='res.country.state')  if partner.th_place_of_birth_id else False,
                    'th_ethnicity_id':  self.sudo()._find_external_id(th_internal_id=partner.th_ethnicity_id.id, th_model_name='th.ethnicity')  if partner.th_ethnicity_id else False,
                    'th_religion_id':  self.sudo()._find_external_id(th_internal_id=partner.th_religion_id.id, th_model_name='th.religion')  if partner.th_religion_id else False,
                })
        return data, data_send

    @api.model
    def th_trigger_apm_lead(self, records, action, th_type_sync='an_hour'):
        for rec in records:
            mapping = self.env['th.mapping.id'].sudo().search(
                [('th_internal_id', '=', rec.id),('th_external_id', '!=', False), ('th_model_name', '=', 'th.apm')], limit=1)
            if rec.th_ownership_unit_id.th_is_sync or mapping:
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
                        th_type_sync = 'a_day'
                        self.sudo().th_func_delete(val)
                else:
                    th_data, th_data_send = self.get_data_sync(rec, action, th_type_sync)
                    val = {
                        'name': rec.name,
                        'th_type_sync': th_type_sync,
                        'th_internal_id': rec.id,
                        'th_data': th_data,
                        'th_module_id': self.env.ref('th_setup_parameters.th_apm_module').id,
                        'th_system': 'b2b',
                    }
                    if action == 'create_or_update':
                        val['th_data_send'] = th_data_send
                        self.sudo().th_func_create_or_update(val)
                    elif action == 'delete':
                        th_type_sync = 'a_day'
                        self.sudo().th_func_delete(val)
