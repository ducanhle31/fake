import json

from dateutil.relativedelta import relativedelta
from markupsafe import Markup

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
import xmlrpc.client
import requests


class PRMLead(models.Model):
    _name = "prm.lead"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Quản lý quan hệ đối tác"
    _order = 'th_last_check desc'
    _mailing_enabled = True

    name = fields.Char(string='Tên cơ hội', store=True, default="MỚI")
    name_id_sequence = fields.Char()
    th_user_id = fields.Many2one('res.users', string='Người phụ trách', tracking=True,
                                 default=lambda self: self.env.user.id)
    th_partner_id = fields.Many2one(comodel_name="res.partner", domain="[('id', 'in', [])]", string="Tên đối tác",
                                    index=True, tracking=True)
    active = fields.Boolean('Active', default=True, tracking=True)
    th_partner_code = fields.Char(related="th_partner_id.th_customer_code", string="Mã đối tác")
    th_partner_phone = fields.Char(string="Điện thoại", related="th_partner_id.phone", tracking=True)
    th_partner_phone2 = fields.Char(string="Điện thoại 2", related="th_partner_id.th_phone2", tracking=True)
    th_partner_email = fields.Char(string="Email", related="th_partner_id.email", tracking=True)
    th_check_name = fields.Char(string="Tên Import")
    th_check_phone = fields.Char(string="Điện thoại Import")
    th_check_email = fields.Char(string="Email Import")
    th_module_ids = fields.Many2many(comodel_name="therp.module", string="Module",
                                     default=lambda self: self.env.ref('th_setup_parameters.th_prm_module').ids)
    th_type = fields.Selection(string="Loại", selection=[('prm', 'PRM')], default='prm', store=True)
    th_stage_id = fields.Many2one(comodel_name="prm.level", string="Mối quan hệ", domain="[('th_type', '=', 'prm')]",
                                  required=True, tracking=True, default=lambda self: self.env['prm.level'].search(
            [('th_type', '=', 'prm'), ('th_first_status', '=', True)]).id)
    th_first_status_stage = fields.Boolean(related="th_stage_id.th_first_status", string="Trạng thái đầu")
    th_last_status_stage = fields.Boolean(related="th_stage_id.th_last_status")
    th_stage_need_document = fields.Boolean(related="th_stage_id.th_need_document", string="Cần thông tin và giấy tờ")
    th_partner_level = fields.Selection(selection=[('agent_level_1', 'Đại lý cấp 1'),
                                                   ('agent_level_2', 'Đại lý cấp 2'),
                                                   ('agent_level_3', 'Đại lý cấp 3'),
                                                   ('agent_level_4', 'Đại lý cấp 4')], string="Cấp đại lý",
                                        tracking=True)
    th_partner_category = fields.Selection(string="Loại đối tác",
                                           selection=[('affiliate', 'Affiliate'), ('agent', 'Đại lý')], tracking=True)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(),
                                    tracking=True)
    th_description = fields.Text(string="Mô tả", tracking=True)
    th_partner_reference_id = fields.Many2one(comodel_name="res.partner", string="Người kết nối")
    th_affiliate_marketing_code = fields.Char(related="th_partner_reference_id.th_affiliate_code",
                                              string="Mã tiếp thị liên kết", store=True)
    th_commission_policy = fields.Many2one(comodel_name="prm.commission.policy", string="Chính sách hợp tác",
                                           tracking=True)
    th_partner_group_ids = fields.Many2many(comodel_name="prm.partner.group", relation="prm_partner_group_prm_lead_rel",
                                            string="Nhóm đối tác")
    th_par_gr_display = fields.Char(string='Xuất - Nhóm đối tác', compute='_compute_par_gr_display')
    th_partner_source_id = fields.Many2one(comodel_name="prm.partner.source", string="Nguồn đối tác", tracking=True)
    th_collaborative_products_ids = fields.Many2many(comodel_name="prm.collaborative.products",
                                                     relation="collaborative_products_prm_lead_rel",
                                                     string="Sản phẩm hợp tác")
    th_col_pro_display = fields.Char(string='Xuất - Sản phẩm hợp tác', compute='_compute_col_pro_display')
    th_call_status_detail_id = fields.Many2one(comodel_name="th.status.detail", string="Trạng thái chi tiết",
                                               domain="[('th_prm_level', '=?', th_stage_id), ('th_status_category_id', '=?', th_call_status)]",
                                               default=lambda self: self.env['th.status.detail'].search([('th_type', '=', 'prm')], order='sequence asc'),
                                               tracking=True)
    th_call_status = fields.Many2one(comodel_name="th.status.category", string="Tình trạng gọi",
                                     domain="[('th_prm_level_category', '=?', th_stage_id)]",
                                     default=lambda self: self.env['th.status.category'].search([('th_type', '=', 'prm')], order='sequence asc'),
                                     tracking=True)
    th_call_date_p0 = fields.Date(string="Ngày gọi P0")
    th_date_to_level_up_p4 = fields.Date(string="Ngày lên level P4")
    th_date_to_level_up_p5 = fields.Date(string="Ngày lên level P5")
    th_date_to_level_up_p6 = fields.Date(string="Ngày lên level P6")
    th_contract_status = fields.Selection(selection=[('not_sign', 'Không ký'),
                                                     ('signing', 'Đang trình ký'),
                                                     ('signed', 'Đã ký')],
                                          string="Trạng thái hợp đồng",
                                          tracking=True)
    th_contract_number = fields.Char(string="Số hợp đồng", tracking=True)
    th_contract_sign_date = fields.Date(string="Ngày ký hợp đồng", tracking=True)
    th_contract_file = fields.Many2many(comodel_name="ir.attachment",
                                        relation="prm_contract_file_rel",
                                        string="Hợp đồng",
                                        tracking=True)
    th_personal_document = fields.Many2many(comodel_name="ir.attachment",
                                            relation="prm_personal_document_rel",
                                            string="Giấy tờ cá nhân",
                                            tracking=True)
    th_reuse_source = fields.Char(string="Tên nguồn TSD")
    th_reuse = fields.Char(string="Tái sử dụng")
    th_registration_date = fields.Date(string="Ngày đăng ký",
                                       tracking=True)
    th_source_creator = fields.Many2one("res.users",
                                        string="Người tạo nguồn",
                                        domain=lambda self: [('groups_id', '=', self.env.ref('th_prm.group_prm_user').id)],
                                        tracking=True)
    th_storage = fields.Boolean(string="Lưu trữ", default=False)
    th_pom_lead_count = fields.Integer(compute="_compute_th_pom_lead_count")
    th_team_id = fields.Many2one(comodel_name="prm.team", string="Đội/nhóm")
    th_team_leader_ids = fields.Many2many(comodel_name="res.users", relation="th_team_leader_prm_rel", string="Quản lý",
                                          store=True, compute="_compute_th_team_leader_ids")
    th_transferred_from_crm = fields.Boolean(string="Được chuyển từ CRM", default=False)
    th_ownership_unit_id = fields.Many2one("th.ownership.unit", string="Đơn vị sở hữu")
    th_old_ownership_unit_id = fields.Many2one("th.ownership.unit", string="Đơn vị sở hữu cũ")
    th_data_getfly = fields.Text("Data Getfly")
    th_lead_aff_id = fields.Char(string='Cơ hội bên aff')
    th_work_unit = fields.Char(string="Đơn vị công tác")
    th_check_partner_referred = fields.Boolean(copy=False)
    th_bank_ids = fields.One2many(related="th_partner_id.bank_ids")
    th_check_aff = fields.Boolean(string="Check tài khoản aff")
    th_city_id = fields.Many2one("res.country.state", string="Tỉnh/Thành phố",
                                 domain="[('country_id.code', '=', 'VN')]")
    th_district_id = fields.Many2one("th.country.district", string="Quận/Huyện",
                                     domain="[('th_state_id', '=', th_city_id)]")
    th_ward_id = fields.Many2one("th.country.ward", string="Phường/Xã",
                                 domain="[('th_district_id', '=', th_district_id)]")
    th_duplicate_lead_formio = fields.Boolean(string="Check trùng cơ hội từ form nhúng", default=False)
    th_date_duplicate_lead = fields.Date(string="Ngày tái đăng ký")
    th_is_pom = fields.Selection(selection=[('no', 'Chưa lên POM'),
                                            ('yes', 'Đã lên POM')],
                                 string="Trạng thái lên POM",
                                 default="no")
    th_old_partner_id = fields.Many2one('res.partner')
    th_customer_code_aum = fields.Char(string='Mã đối tác')
    th_collaboration_source = fields.Selection(selection=[('organization', 'Tổ chức'),
                                                          ('individual', 'Cá nhân')],
                                               string="Nguồn hợp tác")
    th_form_of_cooperation = fields.Selection(selection=[('cluster', 'Cụm'),
                                                         ('individual', 'Lẻ')],
                                              string="Hình thức hợp tác")

    @api.onchange('th_check_phone')
    def onchange_th_check_phone(self):
        self.ensure_one()
        check_module = self.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')
        if self.th_check_phone:
            domain = ['|', ('phone', '=', self.th_check_phone), ('th_phone2', '=', self.th_check_phone)]
            if check_module:
                domain.append(('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_prm_module').ids))
            partner = self.env['res.partner'].search(domain, limit=1)
            if partner:
                duplicate_lead = self.sudo().search(
                    [('th_partner_id', '=', partner.id), ('th_partner_id', '!=', False),
                     ('th_ownership_unit_id', '=', self.th_ownership_unit_id.id)], limit=1)
                if duplicate_lead:
                    error_message = _(
                        "Trùng cơ hội với tên đối tác '%s', Số điện thoại '%s', Số điện thoại 2 '%s', Email '%s', Người phụ trách '%s' !") % (
                                        duplicate_lead.th_partner_id.name,
                                        duplicate_lead.th_partner_phone or '',
                                        duplicate_lead.th_partner_phone2 or '',
                                        duplicate_lead.th_partner_email or '',
                                        duplicate_lead.th_user_id.name or '')
                    raise UserError(error_message)
                else:
                    self.th_partner_id = partner

    @api.onchange('th_check_email')
    def onchange_th_check_email(self):
        self.ensure_one()
        check_module = self.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')
        if self.th_check_email:
            domain =[('email', '=', self.th_check_email)]
            if check_module:
                domain.append(('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_prm_module').ids))
            partner = self.env['res.partner'].search(domain, limit=1)
            if partner:
                duplicate_lead = self.sudo().search(
                    [('th_partner_id', '=', partner.id), ('th_partner_id', '!=', False),
                     ('th_ownership_unit_id', '=', self.th_ownership_unit_id.id)], limit=1)
                if duplicate_lead:
                    error_message = _(
                        "Trùng cơ hội với tên đối tác '%s', Số điện thoại '%s', Số điện thoại 2 '%s', Email '%s', Người phụ trách '%s' !") % (
                                        duplicate_lead.th_partner_id.name,
                                        duplicate_lead.th_partner_phone or '',
                                        duplicate_lead.th_partner_phone2 or '',
                                        duplicate_lead.th_partner_email,
                                        duplicate_lead.th_user_id.name or '')
                    raise UserError(error_message)
                else:
                    self.th_partner_id = partner

    @api.onchange('th_call_status')
    def onchange_th_call_status(self):
        if self.th_call_status_detail_id and self.th_call_status_detail_id.id not in self.th_call_status.th_status_detail_ids.ids:
            self.th_call_status_detail_id = False

    @api.depends('th_user_id')
    def _compute_th_ownership_unit_id(self):
        for rec in self:
            if rec.th_user_id:
                team = self.env['prm.team'].search(
                    ['|', ('manager_id', '=', rec.th_user_id.ids), ('th_member_ids', 'in', rec.th_user_id.ids)],
                    limit=1, order='id ASC')
                if team:
                    self.th_ownership_unit_id = team.th_ownership_unit_team_id.id
                else:
                    self.th_ownership_unit_id = False

    @api.constrains('th_partner_id')
    def _check_duplicate_values(self):
        for rec in self:
            check_opportunity = self.sudo().search([
                ('id', '!=', rec.id),
                ('th_partner_id', '=', rec.th_partner_id.id),
                ('th_partner_id', '!=', False),
                ('th_ownership_unit_id', '=', rec.th_ownership_unit_id.id)
            ], limit=1)
            if check_opportunity:
                val_name = check_opportunity.th_partner_id.name
                val_phone = check_opportunity.th_partner_phone or ''
                val_phone2 = check_opportunity.th_partner_phone2 or ''
                val_email = check_opportunity.th_partner_email or ''
                val_user = check_opportunity.th_user_id.name or ''
                raise ValidationError(
                    _("Trùng cơ hội với tên đối tác '%s', Số điện thoại '%s', Số điện thoại 2 '%s', Email '%s', Người phụ trách '%s' !") % (
                        val_name, val_phone, val_phone2, val_email, val_user))

    @api.depends('th_user_id', 'th_user_id.th_team_leader_ids')
    def _compute_th_team_leader_ids(self):
        for rec in self:
            rec.th_team_leader_ids = False
            if rec.th_user_id:
                parent_team = self.env['prm.team'].search(
                    ['|', ('manager_id', '=', rec.th_user_id.id), ('th_member_ids', 'in', rec.th_user_id.ids)])

                rec.th_team_leader_ids = [(6, 0, parent_team.mapped('manager_id').ids)]

    def action_open_profile(self):
        self.ensure_one()
        return {
            'name': 'Hồ sơ',
            'view_mode': 'form',
            'res_model': 'res.partner',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self.th_partner_id.id,
            'domain': [('id', '=', self.th_partner_id.id)],
        }

    @api.depends('th_stage_id')
    def _compute_type(self):
        for rec in self:
            rec.th_type = rec.th_stage_id.th_type

    @api.depends('th_last_status_stage')
    def _compute_th_pom_lead_count(self):
        for rec in self:
            rec = rec.sudo()
            rec.th_pom_lead_count = 0
            if rec.th_last_status_stage:
                pom_lead = self.env['pom.lead'].sudo().search([('th_prm_lead_id', '=', rec.id)], limit=1)
                rec.th_pom_lead_count = len(pom_lead)
                if rec.th_pom_lead_count != 0:
                    rec.th_is_pom = 'yes'
                else:
                    rec.th_is_pom = 'no'

    def _inverse_th_address(self):
        for rec in self:
            if not rec.th_partner_id: return
            rec.th_partner_id.street = rec.th_address

    def action_change_state_to_pom(self):
        for record in self:
            if not record.th_partner_phone or not record.th_partner_email:
                raise UserError(
                    "Vui lòng điền vào các trường 'Điện thoại' và 'Email' trước khi chuyển sang trạng thái POM !")
        target_team = self.env['prm.team'].search([('th_auto_assign_pom', '=', True)], limit=1)
        new_user_id = self.th_user_id.id
        if target_team:
            next_user = target_team.sudo().th_get_next_user_for_pom()
            if next_user:
                new_user_id = next_user
        values = {
            'th_partner_id': self.th_partner_id.id,
            'th_user_id': new_user_id,
            'th_partner_level': self.th_partner_level,
            'th_partner_group_ids': self.th_partner_group_ids.ids,
            'th_collaborative_products_ids': self.th_collaborative_products_ids.ids,
            'th_partner_source_id': self.th_partner_source_id.id,
            'th_city_id': self.th_city_id.id,
            'th_district_id': self.th_district_id.id,
            'th_ward_id': self.th_ward_id.id,
            'th_commission_policy': self.th_commission_policy.id,
            'th_contract_status': self.th_contract_status,
            'th_contract_number': self.th_contract_number,
            'th_contract_sign_date': self.th_contract_sign_date,
            'th_contract_file': self.th_contract_file,
            'th_personal_document': self.th_personal_document,
            'th_collaboration_source': self.th_collaboration_source,
            'th_form_of_cooperation': self.th_form_of_cooperation,
            'th_partner_reference_id': self.th_partner_reference_id.id,
            'th_affiliate_marketing_code': self.th_affiliate_marketing_code,
            'th_date_duplicate_lead': self.th_date_duplicate_lead,
            'th_ownership_unit_id': self.th_ownership_unit_id.id,
            'th_prm_lead_id': self.id,
            'th_level_up_date_c0': self.th_date_to_level_up_p6,
            'th_reuse': self.th_reuse,
        }
        self.env["pom.lead"].sudo().create(values)
        return True

    def open_budget_form_view(self):
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'prm.lead',
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(False, "form")],
            'target': 'current',
            'context': {'default_th_type': 'prm'},
        }

    def check_last_status(self):
        if any(self.filtered(
                lambda d: d.th_stage_id and d.th_stage_id.th_last_status == True and d.th_pom_lead_count != False)):
            return True

    def th_action_archive(self):
        for rec in self:
            rec.th_storage = True
            # rec.th_old_user_id = rec.th_user_id
            rec.th_user_id = False
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_create_reuse(self):
        context = self.env.context.copy()
        context.update({'default_th_create_reuse': True})
        self.env['prm.lead.reuse'].browse(self._context.get('active_id')).th_create_reuse = True
        return {
            'name': 'Cấu hình',
            'view_mode': 'form',
            'res_model': 'prm.lead.reuse',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'res_id': self._context.get('active_id'),
            'context': context,
        }

    def action_open_pom_lead(self):
        pom_lead = self.env['pom.lead'].sudo().search([('th_prm_lead_id', '=', self.id)], limit=1)
        if not pom_lead:
            return
        return {
            'name': 'POM',
            'view_mode': 'form',
            'res_model': 'pom.lead',
            'type': 'ir.actions.act_window',
            'res_id': pom_lead.id,
            'context': {'create': False, 'edit': False, 'delete': False, 'copy': False, 'not_open_prm': True},
        }

    def update_th_last_check(self):
        self.update({'th_last_check': fields.Datetime.now()})

    @api.depends('th_partner_group_ids')
    def _compute_col_pro_display(self):
        for record in self:
            record = record.sudo()
            record.th_col_pro_display = ', '.join(record.th_collaborative_products_ids.mapped('display_name'))

    @api.depends('th_partner_group_ids')
    def _compute_par_gr_display(self):
        for record in self:
            record = record.sudo()
            record.th_par_gr_display = ', '.join(record.th_partner_group_ids.mapped('display_name'))

    def write(self, vals):
        if 'th_partner_id' in vals:
            for rec in self:
                rec.th_old_partner_id = rec.th_partner_id
        if 'th_call_status_detail_id' in vals and vals.get('th_call_status_detail_id'):
            for rec in self:
                vals['th_last_check'] = fields.Datetime.today()
        th_stage_id = vals.get('th_stage_id')
        if th_stage_id:
            stage = self.env['prm.level'].browse(th_stage_id)
            stage_name = stage.name if stage else ''
            if stage.th_first_status:
                vals['th_call_date_p0'] = False
            elif not stage.th_first_status and not self.th_call_date_p0 and self.th_stage_id.th_first_status:
                vals['th_call_date_p0'] = fields.Date.today()
            if stage_name == 'P4' and not self.th_date_to_level_up_p4:
                vals['th_date_to_level_up_p4'] = fields.Date.today()
            elif stage_name == 'P5' and not self.th_date_to_level_up_p5:
                vals['th_date_to_level_up_p5'] = fields.Date.today()
            elif stage_name == 'P6' and not self.th_date_to_level_up_p6:
                vals['th_date_to_level_up_p6'] = fields.Date.today()
        if vals.get('th_partner_reference_id', ''):
            for rec in self:
                rec.th_check_partner_referred = True
        res = super(PRMLead, self).write(vals)
        if 'th_partner_id' in vals:
            prm_module = self.env.ref('th_setup_parameters.th_prm_module')
            for rec in self:
                rec.th_partner_id.th_module_ids = [(4, prm_module.id)]
                if rec.th_old_partner_id and not len(rec.th_old_partner_id.th_prm_lead_ids):
                    rec.th_old_partner_id.th_module_ids = [(3, prm_module.id)]
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_prm_record(self):
        for rec in self:
            if rec.th_pom_lead_count != False:
                raise UserError(_('Không thể xóa bản ghi đã tồn tại POM'))

    @api.model
    def _check_import_records(self, vals_list):
        for vals in vals_list:
            th_stage_id = vals.get('th_stage_id')
            if th_stage_id:
                stage = self.env['prm.level'].search([('id', '=', th_stage_id), ('th_type', '=', 'prm')])
                if not stage:
                    raise ValidationError(_('Mối quan hệ không hợp lệ.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if self.env.context.get('import_file') and (vals.get('th_check_phone', False) or vals.get('th_check_email', False)):
                self._check_import_records(vals_list)
                partner_phone = False
                partner_email = False
                module = self.env.ref('th_setup_parameters.th_prm_module')
                check_module = self.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')
                if vals.get('th_check_phone', False):
                    domain = ['|', ('phone', '=', vals['th_check_phone']), ('th_phone2', '=', vals['th_check_phone'])]
                    if check_module:
                        domain.append(('th_module_ids', 'in', module.ids))
                    partner_phone = self.env['res.partner'].sudo().search(domain, limit=1)
                    if partner_phone:
                        vals.update({
                            'th_partner_id': partner_phone.id
                        })
                if not partner_phone and vals.get('th_check_email', False):
                    domain = [('email', '=', vals['th_check_email'])]
                    if check_module:
                        domain.append(('th_module_ids', 'in', module.ids))
                    partner_email = self.env['res.partner'].sudo().search(domain, limit=1)
                    if partner_email:
                        vals.update({
                            'th_partner_id': partner_email.id,
                        })
                if not partner_phone and not partner_email:
                    partner = self.sudo().env['res.partner'].sudo().create(
                        {'name': vals.get('th_check_name', False),
                         'phone': vals.get('th_check_phone', False),
                         'email': vals.get('th_check_email', False),
                         'th_module_ids': [(4, self.env.ref('th_setup_parameters.th_prm_module').id)]})
                    vals.update({
                        'th_partner_id': partner.id,
                    })
            if not vals.get('th_customer_code_aum'):
                vals['th_customer_code_aum'] = self.env['res.partner'].search([('id', '=', vals.get('th_partner_id'))]).th_customer_code
        # if self._context.get('aff_prm_lead'):
        #     vals_list1 = []
        #     for vals in vals_list:
        #         vals_list1.append(self.create_lead_aff(vals))
        #     vals_list = vals_list1
            if vals.get('th_partner_reference_id', ''):
                vals['th_check_partner_referred'] = True
        res = super().create(vals_list)
        for rec in res:
            rec.th_partner_id.write({'th_module_ids': [(4, self.env.ref('th_setup_parameters.th_prm_module').id)]})
        self.clear_caches()
        # tắt do ko dùng tới
        # if res.th_affiliate_marketing_code and not self._context.get('aff_prm_lead', False) and not self._context.get(
        #         'th_test_import', False):
        #     self.action_synchronize_data_api([], res)
        name_id = self.env['ir.sequence'].next_by_code('prm.code')
        if res.name == 'MỚI':
            res.name_id_sequence = name_id
            res.name = "[" + name_id + "]" + "_" + str(res.th_partner_code) + "_" + res.th_partner_id.display_name
        return res

    def create_lead_aff(self, vals):
        th_partner_referred_id = False
        th_formio_pro_id = False
        th_ownership = self.env['th.ownership.unit'].search([('th_code', '=', self._context.get('th_ownership_code'))], limit=1)
        check_module = self.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')
        if vals.get('th_affiliate_code', False):
            th_partner_referred_id = self.env['res.partner'].search(
                [('th_affiliate_code', '=', vals.get('th_affiliate_code'))], limit=1)
        domain = []
        if vals.get('th_phone', False):
            domain = ['|', ('phone', '=', vals.get('th_phone')), ('th_phone2', '=', vals.get('th_phone'))]
        if vals.get('th_email', False):
            domain = ['|', ] + domain + [('email', '=', vals.get('th_email'))] if domain else [('email', '=', vals.get('th_email'))]
        if check_module:
            domain.append(('th_module_ids', 'in', self.env.ref('th_setup_parameters.th_apm_module').ids))
        partner_aff = False
        if domain:
            partner_aff = self.env['res.partner'].search(domain, limit=1)
            if partner_aff.phone and not partner_aff.th_phone2 and vals.get('th_phone', False) and partner_aff.phone != vals.get('th_phone', False):
                partner_aff.write({
                    'th_phone2': vals.get('th_phone'),
                })
            elif not partner_aff.phone and vals.get('th_phone', False):
                partner_aff.write({
                    'phone': vals.get('th_phone'),
                })
            elif partner_aff.th_phone2 and partner_aff.phone and vals.get('th_phone', False) and vals.get('th_phone', False) not in [partner_aff.th_phone2, partner_aff.phone]:
                partner_aff.write({
                    'comment': Markup(
                        partner_aff.comment + 'Số điện thoại mới: ' + vals.get('th_phone', False)) if partner_aff.comment else Markup(
                        'Số điện thoại mới: ' + vals.get('th_phone', False))
                })
        if not partner_aff:
            partner_aff = self.env['res.partner'].create({
                'name': vals['th_customer'] if vals.get('th_customer') else vals.get('th_phone'),
                'phone': vals.get('th_phone', False),
                'email': vals.get('th_email', False),
                'th_module_ids': [(4, self.env.ref('th_setup_parameters.th_prm_module').id)],
            })

        new_opportunity = {
            'th_partner_id': partner_aff.id,
            'th_ownership_unit_id': th_ownership.id,
            'th_partner_reference_id': th_partner_referred_id.id if th_partner_referred_id else False,
            'th_lead_aff_id': vals.get('id', False),
            'th_description': vals.get('th_description', False),
            'th_user_id': False,
        }
        if self._context.get('th_form_id') and self._context.get('aff_prm_lead') == True:
            th_formio_pro_id = self.env['th.formio.builder.field.aff.default'].search(
                [('th_uuid', '=', self._context.get('th_form_id'))])
        if th_formio_pro_id:
            new_opportunity.update({
                'th_partner_group_ids': [[6, 0, th_formio_pro_id.th_partner_group_id.ids]] if th_formio_pro_id.th_partner_group_id else False,
                'th_partner_source_id': th_formio_pro_id.th_partner_source_id.id if th_formio_pro_id.th_partner_source_id else False,
                # 'th_ownership_unit_id': th_formio_pro_id.th_ownership_unit_id.id if th_formio_pro_id.th_ownership_unit_id else False,
                'th_call_status': th_formio_pro_id.th_status_category_id.id if th_formio_pro_id.th_status_category_id else False,
                'th_user_id': th_formio_pro_id.action_assign_leads_prm(),
            })
        if vals.get('th_cooperation_program', False):
            cooperation_text = "Chương trình hợp tác: " + str(vals.get('th_cooperation_program'))
            if new_opportunity.get('th_description'):
                new_opportunity.update({
                    'th_description': f"{new_opportunity.get('th_description')}\n{cooperation_text}",
                })
            else:
                new_opportunity.update({
                    'th_description': cooperation_text,
                })
        try:
            prm_lead = self.sudo().create(new_opportunity)
        except Exception as e:
            print(e)
        prm_lead = False
        if vals.get('id', False) and prm_lead:
            exist_lead = False
            # for rec in prm_lead:
            #     exist_lead = self.env['crm.lead'].search(
            #         [('id', '!=', rec.id), ('th_origin_id', '=', rec.th_origin_id.id),
            #          ('partner_id', '=', rec.partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)], limit=1)
            return {'apm_id': prm_lead.id, 'duplicate': False if not exist_lead else True}
        return {}

    def action_api_create_user(self):
        if not self.th_partner_email:
            raise ValidationError('Vui lòng điền email để tạo tài khoản affiliate!')

        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
                                                      order='id desc')
        if not server_api:
            return False

        try:
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password, 'res.partner',
                                   'check_access_rights', ['read'], {'raise_exception': False})
            user_exists = result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password,
                                                 'res.users', 'search_read', [[['login', '=', self.th_partner_email],
                                                                               ['active', 'in', [False, True]]]],
                                                 {'fields': ['active'], 'limit': 1})
            for rec in user_exists:
                if rec['active']:
                    raise ValidationError(_('Tài khoản đã được tạo!'))
                else:
                    return result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password,
                                                  'res.users', 'write', [[rec['id']], {'active': True}])
            val = {
                'name': self.th_partner_id.name,
                'email': self.th_partner_email,
                'login': self.th_partner_email or "",
                'phone': self.th_partner_phone,
                'th_affiliate_code': self.th_partner_id.th_affiliate_code,
                'th_customer_code': self.th_partner_id.th_customer_code,
                'th_own_code_samp': self.th_ownership_unit_id.th_code,
                'th_partner_samp': self.th_partner_id.id,
                'th_citizen_identification': self.th_partner_id.th_citizen_identification,
                'th_date_identification': self.th_partner_id.th_date_identification,
                'th_place_identification': self.th_partner_id.th_place_identification,
                'th_country': self.th_partner_id.country_id.name if self.th_partner_id.country_id else False,
                'th_district': self.th_partner_id.th_district_id.name if self.th_partner_id.th_district_id.name else False,
                'th_ward': self.th_partner_id.th_ward_id.name if self.th_partner_id.th_ward_id else False,
                'vat': self.th_partner_id.vat,
            }
            result_apis.execute_kw(server_api.th_db_api, server_api.th_uid_api, server_api.th_password, 'res.users',
                                   'create', [val], {'context': {'create_ctv': 'True'}})
            self.th_partner_id.sudo().write({'th_api_state': True})
            self.th_check_aff = True
            if self.th_check_aff:
                msg = "Đã tạo thành công tài khoản AFF"
                self.message_post(body=msg)
                self.env['bus.bus']._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Thông báo",
                        "message": msg,
                        "sticky": True,
                        "warning": False
                    }
                )
        except Exception as e:
            self.th_partner_id.sudo().write({'th_api_state': False})
            print('Error API Pull', e)

    def _log_api(self, state, description, input_data, function_name):
        self.env['th.log.api'].create({
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        })

    @staticmethod
    def _safe_json(resp):
        """Parse JSON an toàn, trả về (data, err_text)."""
        if not resp or not getattr(resp, "content", None) or not resp.content.strip():
            return None, "No response content"
        try:
            return resp.json(), None
        except (ValueError, json.JSONDecodeError):
            txt = (getattr(resp, "text", "") or "").strip()
            return None, (txt[:2000] if txt else "Invalid/Non-JSON response")

    def action_api_create_user_fast(self):
        if not self.th_partner_email:
            raise ValidationError('Vui lòng điền email để tạo tài khoản affiliate!')

        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'b2b')], limit=1, order='id desc'
        )
        if not th_api:
            raise UserError("No active API server configuration found .")

        val = {
            'name': self.th_partner_id.name or "",
            'email': self.th_partner_email or "",
            'login': self.th_partner_email or "",
            'phone': self.th_partner_phone or "",
            'th_affiliate_code': self.th_partner_id.th_affiliate_code or "",
            'th_customer_code': self.th_partner_id.th_customer_code or "",
            'th_own_code_samp': self.th_ownership_unit_id.th_code or "",
            'th_partner_samp': str(self.th_partner_id.id) if self.th_partner_id.id else "",
            'th_citizen_identification': self.th_partner_id.th_citizen_identification or "",
            'th_date_identification': self.th_partner_id.th_date_identification or "",
            'th_place_identification': self.th_partner_id.th_place_identification or "",
            'th_country': self.th_partner_id.country_id.name if self.th_partner_id.country_id else "",
            'th_district': self.th_partner_id.th_district_id.name if self.th_partner_id.th_district_id else "",
            'th_ward': self.th_partner_id.th_ward_id.name if self.th_partner_id.th_ward_id else "",
            'vat': self.th_partner_id.vat or "",
        }

        headers = {
            "api-key": th_api.th_api_key if th_api.th_api_key else "",
            "Content-Type": "application/json",
        }

        try:
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/users"
            response = requests.post(url, json=val, headers=headers)
            response.raise_for_status()

            if response.status_code == 200:
                self.th_partner_id.sudo().write({'th_api_state': True})
                self.th_check_aff = True
                if self.th_check_aff:
                    msg = "Đã tạo thành công tài khoản AFF"
                    self.message_post(body=msg)
                    self.env['bus.bus']._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {"title": "Thông báo", "message": msg, "sticky": True, "warning": False}
                    )
                    self._log_api('success', msg, val, 'action_api_create_user_fast')
            else:
                # ⇩ Giữ nguyên logic: xử lý status != 200 nhưng parse lỗi an toàn
                data, err = self._safe_json(response)
                error_content = data if err is None else err
                self._log_api(
                    'error',
                    f"Failed to create user: {response.status_code}",
                    {'url': url, 'payload': val, 'response': error_content},
                    'action_api_create_user_fast'
                )

        except requests.HTTPError as e:
            # ⇩ Parse nội dung lỗi an toàn + log
            resp = getattr(e, "response", None)
            data, err = self._safe_json(resp)
            error_content = data if err is None else err
            self._log_api(
                'error',
                f"HTTPError when creating user: {getattr(resp, 'status_code', 'N/A')}",
                {'url': url, 'payload': val, 'response': error_content},
                'action_api_create_user_fast'
            )

    @api.model
    def receive_data_from_module(self, data_to_send):
        customer = self.env['res.partner'].search(
            [('phone', '=', data_to_send.get('phone_customer')), ('email', '=', data_to_send.get('mail_customer'))],
            limit=1)
        ctv = self.env['res.partner'].search([('th_affiliate_code', '=', data_to_send.get('th_affiliate_code'))])
        ownership_unit = self.env['th.ownership.unit'].search(
            [('th_code', '=', data_to_send.get('th_ownership_unit_id'))], limit=1)
        if customer:
            if not self.search([('th_partner_id', '=', customer.id)]):
                self.create([{'th_partner_id': customer.id,
                                              'th_description': data_to_send.get('th_description'),
                                              'th_partner_reference_id': ctv.id if ctv else False,
                                              'th_lead_aff_id': data_to_send.get('id_customer'),
                                              'th_ownership_unit_id': ownership_unit.id if ownership_unit else self.env[
                                                  'th.ownership.unit'].search([('th_code', '=', 'aum')], limit=1).id,
                                              }])

        elif not customer:
            partner_id = self.env['res.partner'].create([{'name': data_to_send.get('th_customer'),
                                                          'phone': data_to_send.get('phone_customer'),
                                                          'email': data_to_send.get('mail_customer')}])

            self.create([{'th_partner_id': partner_id.id,
                                          'th_description': data_to_send.get('th_description'),
                                          'th_partner_reference_id': ctv.id if ctv else False,
                                          'th_ownership_unit_id': ownership_unit.id if ownership_unit else self.env[
                                              'th.ownership.unit'].search([('th_code', '=', 'aum')], limit=1).id,
                                          'th_lead_aff_id': data_to_send.get('id_customer'),
                                          }])

    def get_vals_opportunity_aff(self, res):
        data = {}
        for rec in res:
            data['th_lead_id_samp'] = rec.id
            if rec.name:
                data['name'] = rec.name
            if rec.th_partner_reference_id:
                data['th_affiliate_code'] = rec.th_affiliate_marketing_code
            if rec.th_partner_id:
                data['th_customer'] = rec.th_partner_id.name
                data['th_customer_code'] = rec.th_partner_id.th_customer_code
            if rec.th_description:
                data['th_description'] = rec.th_description
            if rec.th_call_status:
                data['th_status_category'] = rec.th_call_status.name
            if rec.th_call_status_detail_id:
                data['th_status_detail'] = rec.th_call_status_detail_id.name
            if rec.th_stage_id:
                data['th_stage'] = rec.th_stage_id.name
            if rec.th_user_id:
                data['th_caregiver'] = rec.th_user_id.name
        return data

    def action_synchronize_data_api(self, data_code_aff=[], res=None):
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
                                                      order='id desc')
        if not server_api:
            return False
        try:
            record = self.search([('th_affiliate_marketing_code', 'in', data_code_aff)])
            if res:
                record = res
            if self._context.get('th_schedule', False):
                today = fields.Datetime.now()
                record = record.filtered(
                    lambda d: today.replace(hour=0, minute=0, second=0, microsecond=0) - relativedelta(
                        days=1) <= d.write_date <= today)
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            db = server_api.th_db_api
            uid_api = server_api.th_uid_api
            password = server_api.th_password

            for rec in record:
                values = self.get_vals_opportunity_aff(rec)
                context = {'module': self.env.ref('th_setup_parameters.th_prm_module').name,
                           'company_code': rec.th_ownership_unit_id.th_code,
                           'th_create': True if not rec.th_lead_aff_id else False,
                           'th_opportunity_aff_id': [int(rec.th_lead_aff_id)] if rec.th_lead_aff_id else [],
                           }
                res_id = result_apis.execute_kw(db, uid_api, password, 'th.opportunity.ctv', 'receive_data',
                                                [[], values], {'context': context})
                rec.write({'th_lead_aff_id': int(res_id.get('id', False))})
        except Exception as e:
            print(e)
        return True

    def th_schedule_action_synchronize_data_api(self):
        # tắt do ko dùng tới
        return True
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
                                                      order='id desc')
        if not server_api:
            return False
        try:
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            db = server_api.th_db_api
            uid_api = server_api.th_uid_api
            password = server_api.th_password
            data_code_aff = result_apis.execute_kw(db, uid_api, password, 'th.opportunity.ctv',
                                                   'th_action_synchronize_data', [[], True])
            self.action_synchronize_data_api([data for data in data_code_aff if data != False], res=None)
        except Exception as e:
            print(e)
        return True

    def get_current_record_url(self):
        url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=prm.lead' % (self.env.cr.dbname, self.id)
        return url

    def th_send_mail_duplicate(self, values=None):
        exist_lead_id = values.get('exist_lead_id', False)
        if exist_lead_id:
            domain = ['']
            url = self.browse(exist_lead_id).get_current_record_url()
            template_id = self.env.ref('th_prm.th_prm_mail_template').id
            template = self.env['mail.template'].browse(template_id)
            user = self.browse(exist_lead_id).th_user_id
            ctx = {
                'email_from': self.env.user.partner_id.email if self.env.user.partner_id.email else 'prm_user@sambala.com',
                'email_to': user.partner_id.email,
                'receiver_name': user.partner_id.name,
                'url': url,
                'description': values.get('th_description', ''),
            }
            template.with_context(ctx).send_mail(self.browse(exist_lead_id).id, force_send=True)
            self.browse(exist_lead_id).update({'th_duplicate_lead_formio': True})
            self.browse(exist_lead_id).update({'th_date_duplicate_lead': fields.Date.today()})
            return True
        return False

    @api.onchange('th_stage_id')
    def required_th_contract_file(self):
        for record in self:
            if record.th_stage_need_document == True and record.th_contract_status == 'signed' and not record.th_contract_file:
                raise UserError(
                    'Thay đổi của hệ thống không thành công, Hợp đồng đã ký nên bạn vui lòng thêm các thông tin về hợp đồng.')

    def unlink(self):
        for rec in self:
            if len(rec.th_partner_id.th_apm_lead_ids) <= 1:
                rec.th_partner_id.th_module_ids = [(3, self.env.ref('th_setup_parameters.th_prm_module').id)]
        return super(PRMLead, self).unlink()
