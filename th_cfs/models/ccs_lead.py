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
    # th_stage_id = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ", domain="[('th_type', '=', 'ccs'),('th_auto', '=', False)]",
    #                               index=True, tracking=True, readonly=False, store=True, copy=False,
    #                               ondelete='restrict', default=lambda lead: lead.env['crm.stage'].search(domain=[('team_id', '=', False), ('fold', '=', False), ('th_type', '=', 'ccs')], order='sequence, id', limit=1).id)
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

    # th_team_id = fields.Many2one(comodel_name="crm.team", string="Đội CSKH", domain="[('th_is_ccs', '=', True)]", copy=False, tracking=True)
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
    # th_is_won = fields.Boolean(string="", related="th_stage_id.is_won", copy=False)
    th_opportunity_ready = fields.Char(string="Đã tạo cơ hội", default=False, readonly=True, copy=False)
    th_opportunity_ready_count = fields.Integer(string="Số lần tái sử dụng", default=False, readonly=True, copy=False)
    # th_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội")
    # th_is_lead_dup = fields.Boolean( string="Cơ hội bị trùng", related="th_lead_id.th_is_a_duplicate_opportunity", store=True)
    # th_crm_status_group_id = fields.Many2one(related="th_lead_id.th_status_group_id", string="Tình trạng gọi")
    # crm_stage_id = fields.Many2one(related="th_lead_id.stage_id", string="Mối quan hệ")
    # crm_user_id = fields.Many2one(related="th_lead_id.user_id", string="Người phụ trách cơ hội")
    # th_domain_user_id = fields.Char(compute="_compute_th_domain_user")
    # th_domain_stage = fields.Char()
    th_block_css = fields.Boolean(copy=False,string="Block khi có cơ hội crm lead")
    th_block_css_lead = fields.Boolean(copy=False,string="Danh sách đen")
    th_css_lead_b2b_id = fields.Integer('ID CSKH B2B')
    # th_dividing_ring_id = fields.Many2one(comodel_name='th.dividing.ring', string='Vòng chia')
    th_source_code = fields.Char(string='Mã nguồn')
    th_source_code_ccs = fields.Char(string='Mã nguồn CSKH')
    th_source_code_reused = fields.Char(string="Mã nguồn CSKH từng TSD")
    th_source_name = fields.Char(string='Tên nguồn')
    th_ownership_id = fields.Many2one(comodel_name="th.ownership.unit", string="Đơn vị sở hữu", tracking=True)
    th_partner_referred_id = fields.Many2one(comodel_name="res.partner", string="Người giới thiệu", tracking=True)
    th_check_waiting_lead = fields.Boolean()
    th_level_c2_datetime = fields.Datetime(string="Ngày lên C2", readonly=True)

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


    # def action_archive_to_warehouse(self):
    #     for rec in self:
    #         if rec.th_block_css == False:
    #             lead_archive_to_warehouse = rec.with_context(archive_to_warehouse=True).action_create_crm_lead()
    #             lead_archive_to_warehouse.th_storage = True
    #         else:
    #             raise UserError('Không thể thu hồi cơ hội đã bị block!')

    # @api.onchange('th_dividing_ring_id')
    # def _onchange_th_user_id(self):
    #     for rec in self:
    #         rec.th_user_id = False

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

    @api.depends('th_email', 'th_phone', 'th_phone2', 'th_partner_id.phone', 'th_partner_id.th_phone2', 'th_partner_id.email')
    def _compute_th_partner_id(self):
        Partner = self.env['res.partner'].sudo()

        for rec in self:

            # Nếu đã có partner_id -> sync lại info nhưng KHÔNG dùng write()
            if rec.th_partner_id:
                partner = rec.th_partner_id
                rec.name = partner.name or rec.name
                rec.th_phone = partner.phone or rec.th_phone
                rec.th_phone2 = partner.th_phone2 or rec.th_phone2
                rec.th_email = partner.email or rec.th_email
                continue

            # Không có partner_id -> tìm partner
            domain = []

            if rec.th_phone:
                phones = [rec.th_phone]
                if rec.th_phone2:
                    phones.append(rec.th_phone2)
                domain.append(('phone', 'in', phones))

            if rec.th_phone2:
                if domain:
                    domain.insert(0, '|')
                domain.append(('th_phone2', 'in', [rec.th_phone, rec.th_phone2]))

            if rec.th_email and (not rec.th_phone or not rec.th_phone2):
                if domain:
                    domain.insert(0, '&')
                domain.append(('email', '=', rec.th_email))

            if not domain:
                rec.th_partner_id = False
                continue

            partner_exist = Partner.search(domain, limit=1)

            if partner_exist:
                # Gắn trực tiếp – KHÔNG write
                rec.th_partner_id = partner_exist.id
                rec.name = partner_exist.name
                rec.th_phone = partner_exist.phone
                rec.th_phone2 = partner_exist.th_phone2
                rec.th_email = partner_exist.email
            else:
                rec.th_partner_id = False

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

    def update_th_last_check(self):
        self.update({'th_last_check': fields.Datetime.now()})

