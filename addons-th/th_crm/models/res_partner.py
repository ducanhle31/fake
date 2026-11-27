import logging

from odoo import fields, models, api
import inspect
import xmlrpc.client

from odoo.exceptions import ValidationError, AccessError

_logger = logging.getLogger(__name__)


FIELDS_SYNC = ['name', 'phone', 'th_phone2', 'email', 'th_customer_code', 'th_affiliate_code', 'th_partner_samp_id']


class ResPartner(models.Model):
    _inherit = "res.partner"

    th_partner_aff_id = fields.Integer('Id liên hệ B2B', copy=False)
    phone = fields.Char(string="Điện thoại", required=True)
    th_check_module = fields.Boolean(default=False, copy=False)

    @api.model
    def _action_process_check_module(self):
        crm_module = self.env.ref('th_setup_parameters.th_crm_module', raise_if_not_found=False)
        if not crm_module:
            return

        # Lấy partner và thông tin về các lead liên kết
        query = """
            SELECT p.id, cl.id AS lead_id, cl.active
            FROM res_partner p
            LEFT JOIN crm_lead cl ON p.id = cl.partner_id
            WHERE p.th_check_module = True
        """
        self.env.cr.execute(query)
        partners = self.env.cr.fetchall()

        # Phân loại partners theo trạng thái của các lead
        partner_ids_with_opportunity = []
        partner_ids_without_opportunity = []
        for partner in partners:
            partner_id = partner[0]
            lead_id = partner[1]
            lead_active = partner[2]  # Trạng thái active của cơ hội (lead)

            if lead_id:
                if lead_active:
                    partner_ids_with_opportunity.append(partner_id)  # Lead active, không xóa crm_module
                else:
                    partner_ids_without_opportunity.append(partner_id)  # Lead inactive, xóa crm_module
            else:
                partner_ids_without_opportunity.append(partner_id)  # Không có lead, xóa crm_module

        # Cập nhật th_module_ids của partner có opportunity_ids (active leads)
        if partner_ids_with_opportunity:
            self.env['res.partner'].browse(partner_ids_with_opportunity).sudo().write({
                'th_module_ids': [(4, crm_module.id)]
            })

        # Cập nhật th_module_ids của partner không có opportunity_ids hoặc có lead inactive
        if partner_ids_without_opportunity:
            self.env['res.partner'].browse(partner_ids_without_opportunity).sudo().write({
                'th_module_ids': [(3, crm_module.id)]
            })

    @api.model_create_multi
    def create(self, vals_list):
        if self._context.get('crm_contact'):
            for vals in vals_list:
                if self._context.get('import_file'):
                    vals['th_module_ids'] = [[6, 0, [self.env.ref('th_setup_parameters.th_crm_module').id]]]
                # if self.env.ref('th_setup_parameters.th_crm_module').id not in vals.get('th_module_ids', []):
                #     raise ValidationError('Phải chọn module CRM khi tạo liên hệ tiềm năng trong CRM')
        res = super(ResPartner, self).create(vals_list)
        # for rec in res:
        #     if not self._context.get('th_test_import', False) and rec.th_module_ids and self.env.ref('th_setup_parameters.th_crm_module').id in rec.th_module_ids.ids and not self._context.get('th_test_import', False):
        #         rec.th_action_create_partner_aff(rec)
        return res

    # def write(self, values):
    #     # Add code here
    #     res = super(ResPartner, self).write(values)
    #     for rec in self:
    #         if list(filter(lambda x: x in FIELDS_SYNC, list(values.keys()))) and not self._context.get('th_test_import', False) and rec.th_module_ids and self.env.ref('th_setup_parameters.th_crm_module').id in rec.th_module_ids.ids and not self._context.get('th_test_import', False):
    #             rec.th_action_create_partner_aff(rec)
    #     return res

    def write(self, vals):  
        
        res = super().write(vals)

        for rec in self:
            # Chỉ Admin mới được thực hiện thao tác sửa liên hệ của cơ hội ở trong kho CRM
            crm_module_id = self.env.ref('th_setup_parameters.th_crm_module').id
            if not self.env.user.has_group('th_crm.th_group_admin_crm') and self._context.get("is_lead_archives") and crm_module_id in rec.th_module_ids.ids:
                raise AccessError("Chỉ Admin mới thực hiện được thao tác trong kho CRM")
        return res

    @api.onchange('name')
    def _onchange_name_crm(self):
        crm_lead = self.env['crm.lead'].sudo().search([('partner_id', 'in', self.ids)])
        if crm_lead:
            for rec in crm_lead:
                # name_id = ""
                if rec.name and rec.name.startswith("["):
                    name_id = rec.name.split("]")[0].strip("[")
                else:
                    name_id = self.env['ir.sequence'].next_by_code('crm.lead')
                rec.with_context(crm_create=True).name = "[" + name_id + "]" + "-" + self.name
                # old_name = rec.name
                # if old_name:
                #     split_name = old_name.split('-')
                #     if len(split_name) >= 2:
                #         split_name[1] = self.name
                #         rec.with_context(crm_create=True).name = '-'.join(split_name)
                # else:
                #     name_id = self.env['ir.sequence'].next_by_code('crm.lead')
                #     rec.name = "[" + name_id + "]" + "-" + self.name

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if self._context.get('crm_contact'):
            result['th_module_ids'] = [[6, 0, [self.env.ref('th_setup_parameters.th_crm_module').id]]]
        return result

    # def th_action_create_partner_aff(self, res=None):
    #     return True
    #     vals = {}
    #     server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
    #                                                   order='id desc')
    #     try:
    #         if not res:
    #             raise ValidationError('Không tìm thấy res')
    #         if not server_api:
    #             raise ValidationError('Không tìm thấy server!')
    #         result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         for rec in res:
    #             vals = {'name': rec.name,
    #                     'phone': rec.phone if rec.phone else False,
    #                     'th_phone2': rec.th_phone2 if rec.th_phone2 else False,
    #                     'email': rec.email if rec.email else False,
    #                     'th_customer_code': rec.th_customer_code if rec.th_customer_code else False,
    #                     'th_affiliate_code': rec.th_affiliate_code if rec.th_affiliate_code else False,
    #                     'th_partner_samp_id': rec.id,
    #                     }
    #             # 'th_gender': rec.th_gender if rec.th_gender else False,
    #             # 'th_birthday': rec.th_birthday if rec.th_birthday else False,
    #             # 'th_citizen_identification': rec.th_citizen_identification if rec.th_citizen_identification else False,
    #             # 'th_date_identification': rec.th_date_identification if rec.th_date_identification else False,
    #             # 'th_place_identification': rec.th_place_identification if rec.th_place_identification else False,
    #             # 'th_module_ids':[(6, 0, rec.th_module_ids.mapped('th_module_b2b_id') if rec.th_module_ids.mapped('th_module_b2b_id')!=[0] else [])],
    #             # 'street': rec.street if rec.street else False,
    #             # 'th_ward_id': rec.th_ward_id.th_c_ward_b2b_id if rec.th_ward_id.th_c_ward_b2b_id else False,
    #             # 'th_district_id': rec.th_district_id.th_c_district_b2b_id if rec.th_district_id.th_c_district_b2b_id else False,
    #             # 'state_id': rec.state_id.th_r_c_state_b2b_id if rec.state_id.th_r_c_state_b2b_id else False,
    #             # 'country_id': rec.country_id.th_country_b2b_id if rec.country_id.th_country_b2b_id else False,
    #             # 'th_street': rec.th_street if rec.th_street else False,
    #             # 'th_ward_permanent_id': rec.th_ward_permanent_id.th_c_ward_b2b_id if rec.th_ward_permanent_id.th_c_ward_b2b_id else False,
    #             # 'th_district_permanent_id': rec.th_district_permanent_id.th_c_district_b2b_id if rec.th_district_permanent_id.th_c_district_b2b_id else False,
    #             # 'th_state_id': rec.th_state_id.th_r_c_state_b2b_id if rec.th_state_id.th_r_c_state_b2b_id else False,
    #             # 'th_country_id': rec.th_country_id.th_country_b2b_id if rec.th_country_id.th_country_b2b_id else False,
    #             # 'th_religion_id': rec.th_religion_id.th_religion_b2b_id if rec.th_religion_id.th_religion_b2b_id else False,
    #             # 'th_ethnicity_id': rec.th_ethnicity_id.th_ethnicity_b2b_id if rec.th_ethnicity_id.th_ethnicity_b2b_id else False,
    #             th_partner_aff = result_apis.execute_kw(db, uid_api, password, 'res.partner', 'search', [[['id', '=', rec.th_partner_aff_id]]])
    #             if not th_partner_aff and rec.th_partner_aff_id:
    #                 raise ValidationError('th_partner_aff và rec.th_partner_aff_id không có giá trị!')
    #             if not rec.th_partner_aff_id:
    #                 partner = result_apis.execute_kw(db, uid_api, password, 'res.partner', 'create', [vals], {'context': {'th_test_import': True}})
    #                 if partner:
    #                     rec.with_context(th_test_import=True).write({'th_partner_aff_id': partner})
    #             else:
    #                 partner = result_apis.execute_kw(db, uid_api, password, 'res.partner', 'write', [[rec.th_partner_aff_id], vals], {'context': {'th_test_import': True}})
    #     except Exception as e:
    #         _logger.exception("%s", e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(res.ids if res else 'Không có giá trị!'),
    #             'th_input_data': str(vals),
    #             'th_function_call': str('th_action_create_partner_aff'),
    #         })
    #         return

    # def th_create_partner(self, values):
    #     partner = self.with_context(th_test_import=True).sudo().create(values)
    #     if not partner:
    #         return {}
    #     return {
    #         'id': partner.id,
    #         'th_customer_code': partner.th_customer_code,
    #         'th_affiliate_code': partner.th_affiliate_code,
    #     }

    # def th_sch_partner_aff(self, date_from=None, date_to=None, limit=None, th_ownership_ids=None):
    #     domain = [('th_crm_lead_b2b_id', 'in', [0, False])]
    #     if th_ownership_ids:
    #         domain.append(('th_ownership_id', 'in', th_ownership_ids))
    #     if date_from and date_to:
    #         domain.extend([('create_date', '>=', date_from), ('create_date', '<=', date_to)])
    #
    #     partner_sync = self.env['crm.lead'].search(domain, limit=limit).mapped('partner_id')
    #
    #     for partner in partner_sync.filtered(lambda x: not x.th_partner_aff_id):
    #         data_sync = {
    #             'name': partner .name,
    #             'th_customer_code': partner .th_customer_code,
    #             'th_affiliate_code': partner .th_affiliate_code,
    #             'th_partner_samp_id': partner .id
    #         }
    #         if partner .phone:
    #             data_sync['phone'] = partner .phone
    #         if partner .email:
    #             data_sync['email'] = partner .email
    #         if partner .th_phone2:
    #             data_sync['th_phone2'] = partner .th_phone2
    #         partner .sudo().with_delay(priority=1).th_sync_data_partner(data_sync)

    # def th_sync_data_partner(self, data_sync):
    #     server_api = self.sudo().env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1, order='id desc')
    #     if not server_api:
    #         raise ValidationError('Không tìm thấy server!')
    #     context = {'aff_sch': True}
    #     result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
    #     db = server_api.th_db_api
    #     uid_api = server_api.th_uid_api
    #     password = server_api.th_password
    #     data = result_apis.execute_kw(db, uid_api, password, 'res.partner', 'th_receive_partner', [[], data_sync], {'context': context})
    #     if data.get('th_partner_aff_id', False) and data.get('th_partner_samp_id', False):
    #         if self.browse(data['th_partner_samp_id']).exists():
    #             self.browse(data['th_partner_samp_id']).sudo().write({'th_partner_aff_id': data.get('th_partner_aff_id')})
    #             return self.browse(data['th_partner_samp_id']).th_partner_aff_id