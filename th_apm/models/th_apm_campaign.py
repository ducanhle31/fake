import json

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.http import request, _logger
from uuid import uuid4

READONLY_STATES = {
    'approve': [('readonly', True)],
    'completed': [('readonly', True)],
    'refuse': [('readonly', True)],
}

ORIGIN_LINE = ['th_setup_parameters.th_origin_vmc', 'th_setup_parameters.th_origin_vstep', ]


class ThApmCampaign(models.Model):
    _name = 'th.apm.campaign'
    _description = 'Bảng chiến dịch'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # def _domain_th_origin(self):
    #     rec = self.env.ref('th_setup_parameters.th_apm_module')
    #     return [('th_module_ids', 'in', rec.ids)]
    active = fields.Boolean('Active', default=True)
    name = fields.Char(string="Tên chiến dịch", tracking=True)
    state = fields.Selection(
        selection=[('draft', 'Nháp'),
                   ('pending', 'Chờ duyệt'),
                   ('approve', 'Đang chạy'),
                   ('completed', 'Hoàn thành'),
                   ('refuse', 'Từ chối'), ],
        string="Trạng thái",
        default='draft', tracking=True
    )
    # th_product_line_id = fields.Many2one('th.apm.product.line', string="Dòng sản phẩm", tracking=True, states=READONLY_STATES)
    th_origin_id = fields.Many2one('th.origin', string="Dòng sản phẩm", tracking=True, states=READONLY_STATES)
    th_program_ids = fields.Many2many('loyalty.program',
                                      string="Chương trình khuyến mãi",
                                      domain="[('th_origin_id', '=?', th_origin_id)]",
                                      tracking=True,
                                      states=READONLY_STATES)
    # th_contact_filter_condition = fields.Text(string="Điều kiện lọc liên hệ", tracking=True)
    th_apm_team_ids = fields.Many2many('th.apm.team', string="Đội tham gia", tracking=True, readonly=False)
    th_divide = fields.Selection(
        [('none', 'Không chia'),
         ('automatic', 'Vòng chia'),
         ('individual', 'Cá nhân'),
         ],
        string="Cách chia", default='none', tracking=True, states=READONLY_STATES
    )
    qty = fields.Integer(string="Số lượng cơ hội cần tạo", tracking=True, help="Nếu không điền thông tin trường này thì sẽ tự động lấy tất cả các liên hệ thỏa mãn điều kiện, còn nếu điền thì sẽ chỉ lấy theo số lượng yêu cầu", states=READONLY_STATES)
    # th_potential_customers = fields.Many2many('res.partner', string="Những khách hàng tiềm năng",
    #                                           domain="['|', ('th_contact_type_ids.name', '!=', 'Khách hàng tiềm năng'), ('th_contact_type_ids', '!=', False)]",tracking=True)
    th_apm_trait_ids = fields.Many2many('th.apm.trait', string="Đặc điểm", tracking=True, states=READONLY_STATES)
    th_apm_trait_value_ids = fields.Many2many('th.apm.trait.value', string="Giá trị đặc điểm", tracking=True, store=True, states=READONLY_STATES)
    th_trait_domain = fields.Char(compute='_compute_th_trait_domain')
    th_trait_value_domain = fields.Char(compute='_compute_th_trait_value_domain')
    th_number_contact = fields.Integer('Số liên hệ tìm được', compute="_compute_th_number_contact", store=True,)
    th_product_ids = fields.Many2many(comodel_name="product.product", string="Sản phẩm", states=READONLY_STATES)
    th_product_category_id = fields.Many2one(comodel_name="product.category", string="Nhóm sản phẩm", states=READONLY_STATES)
    th_product_domain = fields.Char(compute='_compute_th_product_domain')
    th_product_category_domain = fields.Char(compute='_compute_th_trait_domain')
    th_apm_lead_count = fields.Integer(compute="_compute_th_apm_lead_count")
    th_system_campaign = fields.Boolean(string="Là chiến dịch hệ thống", default=False)
    th_check_group = fields.Boolean(string="Là chiến dịch hệ thống", default=False)
    is_campaign_auto = fields.Boolean("Tất cả nhân viên được xem", tracking=True)
    is_no_lead = fields.Boolean('Không tạo cơ hội',states=READONLY_STATES)
    th_apm_divide_ring_ids = fields.Many2many('th.apm.dividing.ring', string="Vòng chia")
    th_apm_divide_ring_domain_ids = fields.Many2many(comodel_name='th.apm.dividing.ring', string="Vòng chia theo miền", compute='_compute_th_apm_dividing_ring_domain')
    
    
    th_campaign_manager_ids = fields.Many2many('res.users', 'campaign_manager_rel', 'campaign_id', 'user_id',string="Người quản lý chiến dịch",help="Các tài khoản có quyền quản lý có thể chỉnh sửa tất cả cơ hội của chiến dịch")
    th_campaign_member_ids = fields.Many2many('res.users','campaign_member_rel', 'campaign_id', 'user_id', string="Thành viên chiến dịch",help="Các thành viên chỉ có thể xem cơ hội thuộc chiến dịch")
    th_domain_manager = fields.Char(string="Domain manager", compute="_compute_th_domain_manager")
    th_domain_member = fields.Char(string="Domain member", compute="_compute_th_domain_member")
    th_is_admin = fields.Boolean(compute='_compute_is_admin')
    th_opportunity_recipient_id = fields.Many2one(
        'res.users',
        string="Cá nhân",
    )
    opportunity_recipient_domain = fields.Char(string="Domain member", compute="_compute_opportunity_recipient")
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    #
    @api.depends('th_opportunity_recipient_id')
    def _compute_opportunity_recipient(self):
        """Doamin tất cả các user có quyền vào APM"""
        for rec in self:
            domain =[]
            user = self.env['res.users'].search([
                ('groups_id', 'in', [self.env.ref('th_apm.group_apm_user').id])
            ]).ids
            domain.append(('id', 'in', user))
            rec.opportunity_recipient_domain = json.dumps(domain)

    # kiểm tra nếu là admin thì được thao tác phân quyền trong chiến dịch
    @api.depends('th_campaign_manager_ids')
    def _compute_is_admin(self):
        for record in self:
            record.th_is_admin = self.env.user.has_group('th_apm.group_apm_administrator')

    @api.depends('th_campaign_manager_ids')
    def _compute_th_domain_manager(self):
        """Lấy domain cho người quản lý chiến dịch - chỉ lọc group_apm_leader"""
        for rec in self:
            try:
                group_leader = self.env.ref('th_apm.group_apm_leader')
                if group_leader:
                    domain = [('groups_id', 'in', [group_leader.id])]
                    rec.th_domain_manager = json.dumps(domain)
                else:
                    rec.th_domain_manager = json.dumps([])
            except:
                rec.th_domain_manager = json.dumps([])

    @api.depends('th_campaign_member_ids')
    def _compute_th_domain_member(self):
        """Lấy domain cho thành viên chiến dịch - lọc group_apm_user"""
        for rec in self:
            try:
                group_user = self.env.ref('th_apm.group_apm_user')
                if group_user:
                    domain = [('groups_id', 'in', [group_user.id])]
                    rec.th_domain_member = json.dumps(domain)
                else:
                    rec.th_domain_member = json.dumps([])
            except:
                rec.th_domain_member = json.dumps([])
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        res = super(ThApmCampaign, self).create(vals_list)
        if self.env.user.has_group('th_apm.group_leader_apm_after_order'):
            res.write({'th_check_group': True})

        return res

    @api.onchange('th_divide')
    def _onchange_th_divide(self):
        if self.th_divide == 'none':
            self.th_apm_team_ids = False
            self.qty = 0
            self.is_no_lead = True

    @api.onchange('is_no_lead')
    def onchange_is_no_lead(self):
        for rec in self:
            if rec.is_no_lead == True:
                rec.qty = 0

    @api.onchange('th_origin_id')
    def onchange_th_origin_id(self):
        if self.th_origin_id and self.th_product_category_id and self.th_origin_id.id not in self.th_product_category_id.th_origin_ids.ids:
            self.th_product_category_id = False

    @api.onchange('th_product_category_id')
    def onchange_th_product_category_id(self):
        if self.th_product_category_id and self.th_product_ids and self.th_product_ids.mapped('categ_id') != self.th_product_category_id:
            self.th_product_ids = False

    def _compute_th_apm_lead_count(self):
        for rec in self:
            rec.th_apm_lead_count = len(self.env['th.apm'].search([('th_campaign_id', '=', rec.id)]))

    def action_open_apm_lead(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_apm.apm_lead_view_act')
        action['domain'] = [('id', 'in', self.env['th.apm'].search([('th_campaign_id', '=', self.id)]).ids)]
        action['context'] = {'create': 0}
        return action

    def get_current_record_url(self):
        url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=th.apm.campaign' % (request.env.cr.dbname, self.id)
        return url

    def action_send_for_approval(self):
        if self.is_no_lead == True:
            self.state = 'approve'
        else:
            self.state = 'pending'
            # if not self.th_number_contact:
            #     raise ValidationError('Không tìm thấy liên hệ phù hợp với chiến dịch!')
            # if self.qty == 0:
            #     raise ValidationError('Vui lòng điền số lượng cơ hội cần tạo khác 0!')
            # if len(self.th_apm_team_ids.mapped('th_member_ids')) <= 0 and self.th_divide == 'automatic':
            #     raise ValidationError('Đội nhóm được chọn không có thành viên!')
            url = self.get_current_record_url()
            template_id = self.env.ref('th_apm.th_apm_mail_template').id
            template = self.env['mail.template'].browse(template_id)
            th_manager_ids = self.env['ir.config_parameter'].sudo().get_param('th_manager_ids')
            th_manager_ids = eval(th_manager_ids or '[]')
            users = self.env['res.users'].browse(th_manager_ids)
            if not users:
                raise ValidationError(_("Chưa có 'Quản lý kho liên hệ tiềm năng'. Vui lòng liên hệ với Admin!"))
            for user in users:
                ctx = {
                    'email_from': self.env.user.partner_id.email if self.env.user.partner_id.email else 'apm_user@sambala.com',
                    'email_to': user.partner_id.email,
                    'receive_name': user.partner_id.name,
                    'url': url
                }
                template.with_context(ctx).send_mail(self.id, force_send=True)
        return True

    def action_approved(self):
        th_contact_type_id = self.env.ref('th_setup_parameters.th_apm_module')
        all_partner = self.env['res.partner'].sudo().search(self.th_action_check_users(self)) \
            if self.env['res.partner'].sudo().search(self.th_action_check_users(self)) \
            else self.env['res.partner'].sudo().search([('th_module_ids', 'in', th_contact_type_id.ids)])
        exist_partner = self.env['th.apm'].search([('th_partner_id', 'in', all_partner.ids), ('th_origin_id', '=', self.th_origin_id.id), ('th_reason', '=', False), ('th_order_id', '=', False)]).th_partner_id.ids
        res_partner = self.env['res.partner'].search([('id', 'in', all_partner.ids), ('id', 'not in', exist_partner)], limit=int(self.qty))
        if self.qty == 0:
            res_partner = self.env['res.partner']
        if self.th_number_contact == 0 and self.qty > 0 or self.th_number_contact < self.qty:
            raise ValidationError("Số lượng cần tạo không được lớn hơn số lượng liên hệ tìm đuợc")
        data = res_partner.ids
        self.state = 'approve'

        if len(data) > 100:
            _logger.info("Số lượng lớn, chia batch chạy queue")
            batch_size = 100
            for i in range(0, len(data), batch_size):
                batch_ids = data[i:i + batch_size]
                self.with_delay(priority=20)._job_create_apm_records(batch_ids)
            new = len(data)
        else:
            _logger.info("Dưới 100 bản ghi -> tạo ngay")
            new = self._create_apm_records(data)

        return self.th_notifications(new)

    def _job_create_apm_records(self, partner_ids):
        """Job chạy trong queue"""
        return self._create_apm_records(partner_ids)

    def _create_apm_records(self, partner_ids):
        """Xử lý tạo APM"""
        new = 0
        if partner_ids:
            list_dividing_ring = self.th_apm_divide_ring_ids.sorted('id')
            ring_count = len(list_dividing_ring)

            for idx, rec in enumerate(partner_ids):
                vals = {
                    'th_partner_id': rec,
                    'th_campaign_id': self.id,
                    'th_origin_id': self.th_origin_id.id,
                    'th_product_category_id': self.th_product_category_id.id,
                    'th_product_ids': [(6, 0, self.th_product_ids.ids)],
                }

                if self.th_divide == 'individual':
                    vals['th_user_id'] = self.th_opportunity_recipient_id.id
                    self.env['th.apm'].sudo().create(vals)

                elif self.th_divide == 'automatic' and ring_count:
                    ring = list_dividing_ring[idx % ring_count]
                    vals['th_apm_dividing_ring_id'] = ring.id
                    lead = self.env['th.apm'].sudo().create(vals)
                    lead.th_user_id = ring.action_assign_leads_dividing_ring()
                new += 1
        return new


    def th_notifications(self, e):
        message = "Thành công: %s cơ hội được tạo " % e
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Success!',
                'message': message,
                'type': 'info',
                'sticky': True,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

    def action_completed(self, campaign=None):
        self.state = 'completed'
        opportunity_of_campaign = self.env['th.apm'].search([('th_campaign_id.id', '=', self.id)])
        for rec in opportunity_of_campaign:
            rec.active = False
        data = self.env['th.apm'].run_opportunity_sync(res=True, campaign=self)
        return True, data

    def action_refuse(self):
        self.state = 'refuse'
        return True

    def th_action_check_users(self, data):
            domain = []
            if data.th_origin_id:
                domain.append(('th_apm_contact_trait_ids.th_origin_id', '=', data.th_origin_id.id))

            if data.th_apm_trait_ids:
                domain.append(('th_apm_contact_trait_ids.th_apm_trait_id', 'in', data.th_apm_trait_ids.ids))

            if data.th_apm_trait_value_ids:
                domain.append(('th_apm_contact_trait_ids.th_apm_trait_value_ids', 'in', data.th_apm_trait_value_ids.ids))

            return domain

    @api.depends('th_origin_id', 'th_apm_trait_ids', 'th_apm_trait_value_ids')
    def _compute_th_number_contact(self):
        for rec in self:
            rec.th_number_contact = 0
            if rec.state in ['draft', 'pending'] and rec.th_origin_id:
                th_contact_type_id = self.env.ref('th_setup_parameters.th_apm_module')
                all_partner = self.env['res.partner'].sudo().search(self.th_action_check_users(rec)) \
                    if self.env['res.partner'].sudo().search(self.th_action_check_users(rec)) \
                    else self.env['res.partner'].sudo().search([('th_module_ids', 'in', th_contact_type_id.ids)])
                exist_partner = self.env['th.apm'].search([
                    ('th_partner_id', 'in', all_partner.ids), ('th_origin_id', '=', rec.th_origin_id.id),
                    ('th_reason', '=', False), ('th_order_id', '=', False)]).th_partner_id.ids
                res_partner = self.env['res.partner'].search([
                    ('id', 'in', all_partner.ids), ('id', 'not in', exist_partner)
                ])
                rec.th_number_contact = len(res_partner)


    @api.depends('th_apm_trait_ids')
    def _compute_th_trait_value_domain(self):
        for rec in self:
            domain = []
            if rec.th_apm_trait_ids:
                domain.append(('th_apm_trait_id', 'in', self.th_apm_trait_ids.ids))
                for th_apm_trait in rec.th_apm_trait_value_ids.mapped('th_apm_trait_id').ids:
                    if th_apm_trait not in rec.th_apm_trait_ids.ids:
                        rec.th_apm_trait_value_ids = False
            else:
                rec.th_apm_trait_value_ids = False
            rec.th_trait_value_domain = json.dumps(domain)

    @api.depends('th_origin_id')
    def _compute_th_trait_domain(self):
        for rec in self:
            domain = []
            domain_category = []
            if rec.th_origin_id:
                domain.append(('th_origin_id', 'in', rec.th_origin_id.ids))
                category_ids = rec.env['product.category'].search([]).filtered(lambda lam: self.env.ref('th_setup_parameters.th_apm_module').id in lam.th_module_ids.ids and rec.th_origin_id.id in lam.th_origin_ids.ids).ids
                domain_category.append(('id', 'in', category_ids))
                if rec.th_apm_trait_ids and rec.th_origin_id.id not in rec.th_apm_trait_ids.mapped('th_origin_id').ids:
                    rec.th_apm_trait_value_ids = False
                    rec.th_apm_trait_ids = False
            else:
                rec.th_apm_trait_ids = False
                rec.th_apm_trait_value_ids = False
            rec.th_trait_domain = json.dumps(domain)
            rec.th_product_category_domain = json.dumps(domain_category)

    # @api.onchange('th_product_line_id')
    # def _onchange_th_product_line_id(self):
    #     if self.th_product_line_id:
    #         for rec in self.th_product_line_id:
    #             self.th_product_category_id = rec.th_product_category_id

    @api.depends('th_product_category_id')
    def _compute_th_product_domain(self):
        for rec in self:
            domain = []
            if rec.th_product_category_id:
                domain.append(('categ_id', '=',  rec.th_product_category_id.id))
            else:
                categ_ids = self.env['product.category'].search([]).filtered(
                    lambda lam: self.env.ref('th_setup_parameters.th_apm_module').id in
                                lam.th_module_ids.ids and rec.th_origin_id.id in lam.th_origin_ids.ids).ids
                domain.append(('categ_id', 'in', categ_ids))
                rec.th_product_ids = False
            rec.th_product_domain = json.dumps(domain)

    def unlink(self):
        for rec in self:
            if rec.state in ['approve', 'completed']:
                raise ValidationError('Không thể xóa chiến dịch này')
        return super().unlink()

    def write(self, values):
        for res in self:
            team_ids = res.th_apm_team_ids
        res = super(ThApmCampaign, self).write(values)
        for rec in self:
            if values.get('th_apm_team_ids', False) and rec.state == 'approve':
                after_th_apm_team_ids = values.get('th_apm_team_ids', False)
                for record in team_ids.ids :
                    if record not in after_th_apm_team_ids[0][2]:
                        raise ValidationError('Chỉ có thể thêm đội mới,không thể xóa đội cũ')
        return res
    
    @api.depends('th_origin_id')
    def _compute_th_apm_dividing_ring_domain(self):
        for rec in self:
            if rec.th_origin_id:
                rec.th_apm_divide_ring_domain_ids = self.env['th.apm.dividing.ring'].search(
                    [('th_origin_id', '=', rec.th_origin_id.id), ('th_is_opportunity_dividing', '=', True)])
            else:
                rec.th_apm_divide_ring_domain_ids = self.env['th.apm.dividing.ring'].search(
                    [('th_is_opportunity_dividing', '=', True)])
