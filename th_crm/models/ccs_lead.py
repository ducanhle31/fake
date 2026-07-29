import json

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
import xmlrpc.client

MAP_FIELDS_PARTNER = {
    'name': 'name',
    'th_email': 'email',
    'th_phone': 'phone',
    'th_phone2': 'th_phone2',
    'th_street': 'street',
    'th_ward_id': 'th_ward_id',
    'th_district_id': 'th_district_id',
    'th_state_id': 'state_id',
    'th_country_id': 'country_id',
    'th_street_permanent': 'th_street',
    'th_ward_permanent_id': 'th_ward_permanent_id',
    'th_district_permanent_id': 'th_district_permanent_id',
    'th_state_permanent_id': 'th_state_id',
    'th_country_permanent_id': 'th_country_id',
    'th_gender': 'th_gender',
    'th_birthday': 'th_birthday',
    'th_place_of_birth_id': 'th_place_of_birth_id',
    'th_ethnicity_id': 'th_ethnicity_id',
    'th_religion_id': 'th_religion_id',
    'th_title_id': 'title',
    'th_function': 'function',
}

MAP_FIELDS_LEAD = {
    'th_admissions_station_id': 'th_admissions_station_id',
    'th_admissions_region_id': 'th_admissions_region_id',
    'th_origin_id': 'th_origin_id',
    'th_channel_id': 'th_channel_id',
    'th_source_group_id': 'th_source_group_id',
    'th_reuse_source': 'th_reuse_source',
}


class CcsLead(models.Model):
    _name = "ccs.lead"
    _description = "Chăm sóc khách hàng"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "th_last_check desc"

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    name = fields.Char(string="Tên khách hàng", required=1, store=True)
    th_partner_id = fields.Many2one(comodel_name="res.partner", string="Khách hàng", index=True, compute='_compute_th_partner_id',store=True)
    th_customer_code = fields.Char(string="Mã khách hàng", related="th_partner_id.th_customer_code", index=True, store=True)
    name_partner = fields.Char(string="Tên KH", index=True,related="th_partner_id.name", store=True)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=fields.Datetime.now(), tracking=True, copy=False)
    th_email = fields.Char(string="Email", tracking=True)
    th_email_partner = fields.Char(string="Email", related="th_partner_id.email", store=True)
    th_phone = fields.Char(string="Số điện thoại", tracking=True, required=1)
    th_phone_partner = fields.Char(string="Số điện thoại",related="th_partner_id.phone", store=True)
    th_phone2 = fields.Char(string="Số điện thoại 2", tracking=True)
    th_phone2_partner = fields.Char(string="Số điện thoại 2", related="th_partner_id.th_phone2", store=True)
    th_stage_id = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ", domain="[('th_type', '=', 'ccs'),('th_auto', '=', False)]",
                                  index=True, tracking=True, readonly=False, store=True, copy=False,
                                  ondelete='restrict', default=lambda lead: lead.env['crm.stage'].search(domain=[('team_id', '=', False), ('fold', '=', False), ('th_type', '=', 'ccs')], order='sequence, id', limit=1).id)
    th_street = fields.Char('Địa chỉ', tracking=True)
    th_ward_id = fields.Many2one(comodel_name='th.country.ward', string='Phường/ Xã', tracking=True,
                                 domain="[('th_district_id', '=?', th_district_id), ('th_district_id.th_state_id', '=?', th_state_id)]")
    th_district_id = fields.Many2one(comodel_name='th.country.district', string='Quận/ Huyện', tracking=True,
                                     domain="[('th_state_id', '=?', th_state_id)]")
    th_state_id = fields.Many2one(comodel_name="res.country.state", string='Tỉnh/ Thành phố', tracking=True, copy=False,
                                  domain="[('country_id', '=?', th_country_id)]")
    th_country_id = fields.Many2one(comodel_name='res.country', string='Quốc Gia', tracking=True,
                                    default=lambda x: x.env.ref('base.vn'))

    th_street_permanent = fields.Char(tracking=True, string="Địa chỉ (Hộ khẩu)")
    th_ward_permanent_id = fields.Many2one(comodel_name='th.country.ward', string='Phường/ Xã (Hộ khẩu)',
                                           domain="[('th_district_id', '=?', th_district_permanent_id), ('th_district_id.th_state_id', '=?', th_state_permanent_id)]",
                                           tracking=True)
    th_district_permanent_id = fields.Many2one(comodel_name='th.country.district', string='Quận/ Huyện (Hộ khẩu)',
                                               domain="[('th_state_id', '=?', th_state_permanent_id)]", tracking=True)
    th_state_permanent_id = fields.Many2one("res.country.state", string='Tỉnh/ TP (Hộ khẩu)', ondelete='restrict',
                                            domain="[('country_id', '=?', th_country_permanent_id)]", tracking=True)
    th_country_permanent_id = fields.Many2one('res.country', string='Quốc gia (Hộ khẩu)', ondelete='restrict',
                                              tracking=True)
    th_ethnicity_id = fields.Many2one(comodel_name="th.ethnicity", string="Dân tộc", tracking=True)
    th_religion_id = fields.Many2one(comodel_name="th.religion", string="Tôn giáo", tracking=True)
    th_gender = fields.Selection(string="Giới tính", selection=[('male', 'Nam'), ('female', 'Nữ'), ('other', 'Khác'), ], tracking=True)
    th_birthday = fields.Date(string="Ngày sinh", tracking=True)
    th_place_of_birth_id = fields.Many2one(comodel_name="res.country.state", string="Nơi sinh", tracking=True)
    th_title_id = fields.Many2one(comodel_name="res.partner.title", string="Xưng hô", tracking=True)
    th_function = fields.Char(string="Chức danh", tracking=True)

    th_team_id = fields.Many2one(comodel_name="crm.team", string="Đội CSKH", domain="[('th_is_ccs', '=', True)]", copy=False, tracking=True)
    th_user_id = fields.Many2one(comodel_name="res.users", string="Tên CSKH", copy=False, tracking=True)
    th_level_up_date = fields.Date(string="Ngày gọi", tracking=True, copy=False)
    th_status_detail_id = fields.Many2one(comodel_name="th.status.detail", domain="[('th_type', '=', 'ccs')]",
                                          string="Tình trạng gọi CSKH", copy=False, tracking=True)
    th_major_ids = fields.Many2many(comodel_name="th.major", string="Ngành đăng ký(bỏ)", copy=False)
    th_major_id = fields.Many2one(comodel_name="th.major", string="Ngành đăng ký", copy=False)
    th_description = fields.Text(string="Mô tả", tracking=True)
    th_admissions_station_id = fields.Many2one(comodel_name="th.admissions.station", string="Trạm tuyển sinh",
                                               tracking=True)
    th_admissions_region_id = fields.Many2one(comodel_name="th.admissions.region", string="Vùng tuyển sinh",
                                              tracking=True)
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường", tracking=True)
    th_reuse_origin_ids = fields.Many2many(comodel_name="th.origin", string="Trường từng tái sử dụng")
    th_channel_id = fields.Many2one(comodel_name="th.info.channel", string="Kênh", tracking=True)
    th_source_group_id = fields.Many2one(comodel_name="th.source.group", string="Nhóm nguồn", tracking=True)
    th_reuse_source = fields.Char(string="Tái sử dụng CSKH", tracking=True)
    th_is_won = fields.Boolean(string="", related="th_stage_id.is_won", copy=False)
    th_opportunity_ready = fields.Char(string="Đã tạo cơ hội", default=False, readonly=True, copy=False)
    th_opportunity_ready_count = fields.Integer(string="Số lần tái sử dụng", default=False, readonly=True, copy=False)
    th_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội")
    th_is_lead_dup = fields.Boolean( string="Cơ hội bị trùng", related="th_lead_id.th_is_a_duplicate_opportunity", store=True)
    th_crm_status_group_id = fields.Many2one(related="th_lead_id.th_status_group_id", string="Tình trạng gọi")
    crm_stage_id = fields.Many2one(related="th_lead_id.stage_id", string="Mối quan hệ")
    crm_user_id = fields.Many2one(related="th_lead_id.user_id", string="Người phụ trách cơ hội")
    th_domain_user_id = fields.Char(compute="_compute_th_domain_user")
    # th_domain_stage = fields.Char()
    th_block_css = fields.Boolean(copy=False,string="Block khi có cơ hội crm lead")
    th_block_css_lead = fields.Boolean(copy=False,string="Danh sách đen")
    th_css_lead_b2b_id = fields.Integer('ID CSKH B2B')
    th_customer_attitude_id = fields.Many2one(comodel_name="th.customer.attitude", string="Phân loại thái độ khách hàng")
    th_dividing_ring_id = fields.Many2one(comodel_name='th.dividing.ring', string='Vòng chia')
    th_source_code = fields.Char(string='Mã nguồn')
    th_source_code_ccs = fields.Char(string='Mã nguồn CSKH')
    th_source_code_reused = fields.Char(string="Mã nguồn CSKH từng TSD")
    th_source_name = fields.Char(string='Tên nguồn')
    th_ownership_id = fields.Many2one(comodel_name="th.ownership.unit", string="Đơn vị sở hữu", default=lambda self: self.env.user.th_ownership_id.id, tracking=True)
    th_partner_referred_id = fields.Many2one(comodel_name="res.partner", string="Người giới thiệu", tracking=True)
    th_check_waiting_lead = fields.Boolean()

    @api.constrains('th_ownership_id')
    def _check_ownership_unit(self):
        for rec in self:
            if not rec.th_ownership_id:
                raise ValidationError(
                    _("Bạn chưa được gán Đơn vị sở hữu, không thể tạo Cơ hội, liên hệ admin.")
                )

    def action_open_ccs_partner(self):
        self.ensure_one()
        return {
            'name': 'Khách hàng',
            'view_mode': 'form',
            'res_model': 'res.partner',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.th_partner_id.id,
            'domain': [('id', '=', self.th_partner_id.id)],
        }

    def action_black_list_ccs_lead(self):
        for rec in self:
            rec.th_block_css_lead = True

    def action_cancel_black_list_ccs_lead(self):
        for rec in self:
            rec.th_block_css_lead = False

    def action_archive_to_warehouse(self):
        for rec in self:
            if rec.th_block_css == False:
                lead_archive_to_warehouse = rec.with_context(archive_to_warehouse=True).action_create_crm_lead()
                lead_archive_to_warehouse.th_storage = True
            else:
                raise UserError('Không thể thu hồi cơ hội đã bị block!')

    @api.onchange('th_dividing_ring_id')
    def _onchange_th_user_id(self):
        for rec in self:
            rec.th_user_id = False

    @api.onchange('th_ward_id')
    def onchange_th_ward_id(self):
        if self.th_ward_id:
            self.th_district_id = self.th_ward_id.th_district_id.id
            self.th_state_id = self.th_district_id.th_state_id.id
            self.th_country_id = self.th_state_id.country_id.id

    @api.onchange('th_district_id')
    def onchange_th_district_id(self):
        if self.th_district_id:
            self.th_state_id = self.th_district_id.th_state_id.id
            self.th_country_id = self.th_state_id.country_id.id
        if self.th_district_id != self.th_ward_id.th_district_id:
            self.th_ward_id = False

    @api.onchange('th_state_id')
    def onchange_th_state_id(self):
        if self.th_state_id:
            self.th_country_id = self.th_state_id.country_id.id
        if self.th_state_id != self.th_district_id.th_state_id:
            self.th_district_id = False

    @api.depends('th_email', 'th_phone', 'th_phone2', 'th_partner_id.phone','th_partner_id.th_phone2','th_partner_id.email')
    def _compute_th_partner_id(self):
        for rec in self:
            rec = rec.sudo()
            if not rec.th_partner_id:
                partner = self.env['res.partner']
                rec.th_partner_id = False
                domain_partner = []
                if rec.th_phone:
                    phone = [rec.th_phone]
                    if rec.th_phone2:
                        phone.append(rec.th_phone2)
                    domain_partner.append(('phone', 'in', phone))
                if rec.th_phone2:
                    if domain_partner:
                        domain_partner.insert(0, '|')
                    domain_partner.append(('th_phone2', 'in', [rec.th_phone, rec.th_phone2]))
                if rec.th_email and (not rec.th_phone or not rec.th_phone2):
                    if domain_partner:
                        domain_partner.insert(0, '&')
                    domain_partner.append(('email', '=', rec.th_email))
                partner_exist = partner.search(domain_partner)
                if domain_partner and not partner_exist:
                    rec.th_partner_id = False
                if domain_partner and partner_exist:
                    rec.write({'th_partner_id': partner_exist.id,
                               'name': partner_exist.name,
                               'th_phone': partner_exist.phone,
                               'th_phone2': partner_exist.th_phone2,
                               'th_email': partner_exist.email,
                               })
            else:
                rec.write({'th_partner_id': rec.th_partner_id.id,
                           'name': rec.th_partner_id.name,
                           'th_phone': rec.th_partner_id.phone,
                           'th_phone2': rec.th_partner_id.th_phone2,
                           'th_email': rec.th_partner_id.email,
                           })

    @api.onchange('th_ward_permanent_id')
    def onchange_th_ward_permanent_id(self):
        if self.th_ward_permanent_id:
            self.th_district_permanent_id = self.th_ward_permanent_id.th_district_id.id
            self.th_state_permanent_id = self.th_district_permanent_id.th_state_id.id
            self.th_country_permanent_id = self.th_state_permanent_id.country_id.id

    @api.onchange('th_district_permanent_id')
    def onchange_th_district_permanent_id(self):
        if self.th_district_permanent_id:
            self.th_state_permanent_id = self.th_district_permanent_id.th_state_id.id
            self.th_country_permanent_id = self.th_state_permanent_id.country_id.id
        if self.th_district_permanent_id != self.th_ward_permanent_id.th_district_id:
            self.th_ward_permanent_id = False

    @api.onchange('th_country_permanent_id')
    def onchange_th_country_permanent_id(self):
        if self.th_country_permanent_id != self.th_state_permanent_id.country_id:
            self.th_state_permanent_id = False

    @api.onchange('th_state_permanent_id')
    def onchange_th_state_permanent_id(self):
        if self.th_state_permanent_id:
            self.th_country_permanent_id = self.th_state_permanent_id.country_id.id
        if self.th_state_permanent_id != self.th_district_permanent_id.th_state_id:
            self.th_district_permanent_id = False

    @api.onchange('th_country_id')
    def onchange_th_country_id(self):
        if self.th_country_id != self.th_state_id.country_id:
            self.th_state_id = False

    @api.onchange('th_user_id')
    def onchange_th_user_id(self):
        if self.th_user_id and self.th_user_id.id in self.env['crm.team'].search([('th_is_ccs', '=', True)]).mapped('member_ids').ids:
            count = self.env['crm.team'].search_count([('th_is_ccs','=',True),('member_ids', '=', self.th_user_id.id)])
            if count == 1:
                self.th_team_id = self.env['crm.team'].search([('th_is_ccs','=',True),('member_ids', '=', self.th_user_id.id)])
            elif count > 1:
                if not self.th_team_id:
                    self.th_team_id = self.env['crm.team'].search([('th_is_ccs','=',True),('member_ids', '=', self.th_user_id.id)], limit=1)
                return {'domain': {'team_id': [('id', 'in', self.env['crm.team'].search([('th_is_ccs','=',True),('member_ids', '=', self.th_user_id.id)]).ids)]}}
        elif self.th_user_id and self.th_user_id.id not in self.env['crm.team'].search([('th_is_ccs', '=', True)]).mapped('member_ids').ids:
            self.th_team_id = False

    @api.onchange('th_team_id')
    def _onchange_th_team_id(self):
        if not self.th_user_id.id in self.th_team_id.mapped('member_ids').ids and self.th_user_id:
            self.th_user_id = False

    @api.model_create_multi
    def create(self, vals_list):
        res = super(CcsLead, self).create(vals_list)
        for rec in res:
            if rec.th_team_id and not rec.th_user_id:
                rec.th_user_id = rec.th_team_id.action_assign_leads(rec)[rec.th_team_id.id]
            if rec.th_partner_id and rec.th_origin_id and not self._context.get('crm_reuse', False):
                exist_lead = self.env['crm.lead'].sudo().search(
                    [('th_origin_id', '=', rec.th_origin_id.id), ('th_check_unlink_record', '=', False),
                     ('partner_id', '=', rec.th_partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)], limit=1)
                if exist_lead:
                    rec.th_block_css = True
                    msg = ("Cơ hội này đã bị block vì đã có cơ hội mới %s" % exist_lead.name)
                    rec.message_post(body=msg)
        return res

    # def _sync_data_css(self, ready=None):
    #     ex_data = {}
    #     server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
    #                                                   order='id desc')
    #     try:
    #         if not server_api:
    #             raise ValidationError('Không tìm thấy server!')
    #         result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         # data_crm = []
    #         for rec in self:
    #             if not ready:
    #                 ex_data = {
    #                     'name': rec.name,
    #                     'th_origin_id': rec.th_origin_id.th_origin_b2b_id if rec.th_origin_id else False,
    #                     'th_major_id': rec.th_major_id.th_major_b2b_id if rec.th_major_id else False,
    #                     'th_status_detail_id': rec.th_status_detail_id.th_s_c_d_b2b_id if rec.th_status_detail_id else False,
    #                     'th_level_up_date': rec.th_level_up_date,
    #                     'th_phone': rec.th_phone if rec.th_phone else '',
    #                     'th_phone2': rec.th_phone2 if rec.th_phone2 else '',
    #                     'th_admissions_station_id': rec.th_admissions_station_id.th_station_b2b_id if rec.th_admissions_station_id else False,
    #                     'th_admissions_region_id': rec.th_admissions_region_id.th_region_b2b_id if rec.th_admissions_region_id else False,
    #                     'th_channel_id': rec.th_channel_id.th_channel_b2b_id if rec.th_channel_id else False,
    #                     'th_source_group_id': rec.th_source_group_id.th_source_b2b_id if rec.th_source_group_id else False,
    #                     'th_reuse_source': rec.th_reuse_source if rec.th_reuse_source else '',
    #                 }
    #                 # context = {
    #                 #     'module': rec.env.ref('th_setup_parameters.th_crm_module').name,
    #                 #     'origin': rec.th_origin_id.th_code,
    #                 #     'company_code': rec.th_ownership_id.th_code,
    #                 #     'th_create': True if not rec.th_lead_aff_id else False,
    #                 #     'th_opportunity_aff_id': [rec.th_lead_aff_id] if rec.th_lead_aff_id else []}
    #                 # data_crm.append(ex_data)
    #                 res_id = result_apis.execute_kw(db, uid_api, password, 'ccs.lead', 'create', [ex_data])
    #                 if res_id:
    #                     rec.sudo().write({'th_css_lead_b2b_id': res_id})
    #             else:
    #                 val = {'th_opportunity_ready': True}
    #                 result_apis.execute_kw(db, uid_api, password, 'ccs.lead', 'write', [rec.th_css_lead_b2b_id, val])
    #     except Exception as e:
    #         print(e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(self.ids),
    #             'th_input_data': str(ex_data),
    #             'th_function_call': str('_sync_data_css'),
    #         })
    #     return True

    def write(self, values):
        if values.get('th_description'):
            values['th_last_check'] = fields.Date.today()
        if values.get('th_team_id') and not self._context.get('th_test_import', False):
            for rec in self:
                values['th_user_id'] = self.env['crm.team'].browse(values.get('th_team_id')).action_assign_leads(rec)[values.get('th_team_id')]
        res = super(CcsLead, self).write(values)
        if values.get('th_dividing_ring_id'):
            self.th_user_id = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
        if values.get('th_origin_id') or values.get('th_partner_id'):
            for rec in self:
                if rec.th_partner_id and rec.th_origin_id:
                    exist_lead = self.env['crm.lead'].sudo().search(
                        [('th_origin_id', '=', rec.th_origin_id.id),
                         ('partner_id', '=', rec.th_partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)],
                        limit=1)
                    if exist_lead and rec.th_lead_id != exist_lead:
                        exist_lead = exist_lead.sudo()
                        rec.th_block_css = True
                        msg = ("CSKH này đã bị block vì đã có cơ hội %s" % exist_lead.name)
                        rec.message_post(body=msg)
        return res

    def action_create_crm_lead(self):
        new_lead = False
        for rec in self:
            data = rec.copy_data()
            vals_partner = {f"{MAP_FIELDS_PARTNER.get(f'{key}')}": data[0].get(f'{key}') for key in MAP_FIELDS_PARTNER.keys()}
            vals_lead = {f"{MAP_FIELDS_LEAD.get(f'{key}')}": data[0].get(f'{key}') for key in MAP_FIELDS_LEAD.keys()}
            vals_partner['th_module_ids'] = [[6, 0, [self.env.ref('th_setup_parameters.th_crm_module').id]]]
            partner = self.env['res.partner']
            domain_partner = []
            if not rec.th_partner_id:
                if rec.th_phone:
                    phone = [rec.th_phone]
                    if rec.th_phone2:
                        phone.append(rec.th_phone2)
                    domain_partner.append(('phone', 'in', phone))
                if rec.th_phone2:
                    domain_partner.insert(0, '|')
                    domain_partner.append(('th_phone2', 'in', [rec.th_phone, rec.th_phone2]))
                if rec.th_email:
                    domain_partner.insert(0, '&')
                    domain_partner.append(('email', '=', rec.th_email))
                if domain_partner and not partner.search(domain_partner):
                    partner |= self.env['res.partner'].create(vals_partner)
                    vals_lead['partner_id'] = partner.id
                else:
                    vals_lead['partner_id'] = partner.search(domain_partner).id
                    partner |= partner.search(domain_partner)
                    partner.name = rec.name
            else:
                partner = rec.th_partner_id
                vals_lead['partner_id'] = partner.id
            vals_lead['name'] = 'MỚI'
            vals_lead['team_id'] = rec.th_team_id.id
            vals_lead['th_dividing_ring_id'] = rec.th_dividing_ring_id.id
            if not rec.th_origin_id.id:
                rec.th_origin_id = self.env.ref('th_setup_parameters.th_aum_university_origin')
                vals_lead['th_origin_id'] = self.env.ref('th_setup_parameters.th_aum_university_origin').id
            else:
                vals_lead['th_origin_id'] = rec.th_origin_id.id
            vals_lead['th_major_ids'] = [(6, 0, rec.th_major_ids.ids)]
            vals_lead['th_major_id'] = rec.th_major_id.id
            vals_lead['th_description'] = rec.th_description
            vals_lead['th_reuse_ccs_getfly'] = str(rec.th_level_up_date) if rec.th_level_up_date else False
            vals_lead['th_name_ccs_getfly'] = rec.th_user_id.name if rec.th_user_id else False
            vals_lead['th_code_ccs_getfly'] = rec.th_source_code_ccs
            vals_lead['th_ownership_id'] = rec.th_ownership_id.id if rec.th_ownership_id else False
            vals_lead['th_partner_referred_id'] = rec.th_partner_referred_id.id if rec.th_partner_referred_id else False
            vals_lead['th_source_name'] = rec.th_source_name
            ex_stage = self.env['th.status.detail'].search([('th_is_new_stage_lead', '=', True)])
            if ex_stage:
                vals_lead['th_status_group_id'] = ex_stage.th_status_category_id.id
                vals_lead['th_status_detail_id'] = ex_stage.id
            vals_lead['th_channel_id'] = self.env.ref('th_setup_parameters.th_aum_info_channel_loc').id
            if self._context.get('archive_to_warehouse'):
                vals_lead['th_ccs_status_detail_id'] = rec.th_status_detail_id.id if rec.th_status_detail_id else False
                vals_lead['th_ccs_customer_attitude_id'] = rec.th_customer_attitude_id.id if rec.th_customer_attitude_id else False
                vals_lead['th_ccs_reuse_origin_ids'] = rec.th_reuse_origin_ids.ids if rec.th_reuse_origin_ids else False
                vals_lead['th_ccs_source_code_ccs'] = rec.th_source_code_ccs
                vals_lead['th_ccs_source_code_reused'] = rec.th_source_code_reused
            new_lead = self.env['crm.lead'].sudo().with_context(id_ccs=rec.id).create(vals_lead)
            if self._context.get('archive_to_warehouse'):
                rec.unlink()
            else:
                rec.th_lead_id = new_lead.id
                rec.th_opportunity_ready = True
                # if rec.th_css_lead_b2b_id:
                #     rec._sync_data_css(ready=True)
                rec.th_partner_id = partner.id
        return new_lead

    def action_create_crm_lead_lst(self):
        if self.filtered(lambda t: not t.th_stage_id.is_won == True) or self.filtered(lambda t: t.th_opportunity_ready != False):
            stage = self.env['crm.stage'].search([('is_won', '=', True), ('th_type', '=', 'ccs')], limit=1)
            raise ValidationError(_(f"Tồn tại bản ghi không phải mối quan hệ {stage.name} hoặc bản ghi đã tạo cơ hội"))
        check_block_css_lead = self.filtered(lambda x: x.th_block_css != False)
        if check_block_css_lead:
            raise ValidationError("Tồn tại cơ hội chăm sóc bị block, vui lòng xem lại!")
        else:
            view_id = self.env.ref('th_crm.th_lead_reuse_view_form2').id
            context = self.env.context.copy()
            context.update({'default_th_create_from_ccs': True})
            context.update({'is_crm': True})
            # if not self._context.get('active_ids') or self._context.get('active_id'):
            #     context.update({'crm_form_id': self.id})
            # self.env['crm.lead.reuse'].browse(self._context.get('active_id')).th_create_reuse = True
            return {
                'name': 'Tạo cơ hội và chia',
                'view_mode': 'form',
                'res_model': 'crm.lead.reuse',
                'type': 'ir.actions.act_window',
                'target': 'new',
                'views': [[view_id, 'form']],
                # 'res_id': self._context.get('active_id'),
                'context': context,
            }

    def action_create_crm_lead_form(self):
        if self.filtered(lambda t: not t.th_stage_id.is_won == True) or self.filtered(lambda t: t.th_opportunity_ready != False):
            stage = self.env['crm.stage'].search([('is_won', '=', True), ('th_type', '=', 'ccs')], limit=1)
            raise ValidationError(_(f"Tồn tại bản ghi không phải mối quan hệ {stage.name} hoặc bản ghi đã tạo cơ hội"))
        check_block_css_lead = self.filtered(lambda x: x.th_block_css != False)
        if check_block_css_lead:
            raise ValidationError("Tồn tại cơ hội chăm sóc bị block, vui lòng xem lại!")
        else:
            view_id = self.env.ref('th_crm.th_lead_reuse_view_form2').id
            context = self.env.context.copy()
            context.update({'default_th_create_from_ccs': True})
            context.update({'is_crm': True})
            # if not self._context.get('active_ids') or self._context.get('active_id'):
            context.update({'crm_form_id': self.id})
            # self.env['crm.lead.reuse'].browse(self._context.get('active_id')).th_create_reuse = True
            return {
                'name': 'Tạo cơ hội và chia',
                'view_mode': 'form',
                'res_model': 'crm.lead.reuse',
                'type': 'ir.actions.act_window',
                'target': 'new',
                'views': [[view_id, 'form']],
                # 'res_id': self._context.get('active_id'),
                'context': context,
            }

    def update_th_last_check(self):
        self.update({'th_last_check': fields.Datetime.now()})

    @api.depends('th_dividing_ring_id')
    def _compute_th_domain_user(self):
        for rec in self:
            domain = []
            if rec.th_dividing_ring_id:
                team_member_ids = self.env['th.dividing.ring'].search([('id', '=', rec.th_dividing_ring_id.id)]).th_user_ids.ids
                domain.append(('id', 'in', team_member_ids))
            rec.th_domain_user_id = json.dumps(domain)

    # @api.depends('th_stage_id')
    # def _compute_th_stage_id(self):
    #     for rec in self:
    #         domain = []
    #         if rec.th_stage_id:
    #             level = self.env['th.status.detail'].search([('th_crm_level_ids', '=', rec.th_stage_id.id)]).ids
    #             domain.append(('id', 'in', level))
    #         rec.th_domain_stage = json.dumps(domain)

    @api.onchange('th_stage_id')
    def onchange_status_detail(self):
        for rec in self:
            if rec.th_status_detail_id not in rec.env['th.status.detail'].search(
                    [('th_crm_level_ids', '=', rec.th_stage_id.id)]):
                rec.th_status_detail_id = False

    def action_open_crm_lead(self):
        self.ensure_one()
        return {
            'name': 'Cơ hội CRM',
            'view_mode': 'form',
            'res_model': 'crm.lead',
            'type': 'ir.actions.act_window',
            'context': {'create': False, 'edit': False, 'delete': False, 'copy': False, 'is_css_lead': True},
            'res_id': self.th_lead_id.id,
            'domain': [('id', '=', self.th_lead_id.id)],
        }
