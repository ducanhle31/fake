import re

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
class ThLpm3TeachingField(models.Model):
    _name = 'th.lpm3.teaching.field'
    _description = 'Lĩnh vực giảng dạy'
    _rec_name = 'name'
    _order = 'th_code'

    th_code = fields.Char(string='Mã lĩnh vực', required=True)
    name = fields.Char(string='Tên lĩnh vực', required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('th_code_unique', 'unique(th_code)', 'Mã lĩnh vực đã tồn tại.'),
    ]

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)


class ThLpm3ProfessionalStandard(models.Model):
    _name = 'th.lpm3.professional.standard'
    _description = 'Tiêu chuẩn chuyên môn'
    _rec_name = 'name'
    _order = 'th_code'

    th_code = fields.Char(string='Mã tiêu chuẩn', required=True)
    name = fields.Char(string='Tên tiêu chuẩn', required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('th_code_unique', 'unique(th_code)', 'Mã tiêu chuẩn đã tồn tại.'),
    ]

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)


class ThLpm3Lecturer(models.Model):
    _name = 'th.lpm3.lecturer'
    _description = 'Kho Giảng viên'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'create_date desc, id desc'

    th_customer_code = fields.Char(string='Mã khách hàng', related='th_partner_id.th_customer_code', store=True, readonly=True, copy=False, index=True, tracking=True)
    th_partner_id = fields.Many2one('res.partner', string='Họ và tên', tracking=True)
    name = fields.Char(string='Họ và tên', related='th_partner_id.name', tracking=True, index=True)
    th_can_edit = fields.Boolean(compute='_compute_th_can_edit', string="Có quyền sửa")
    th_can_see_private_info = fields.Boolean(compute='_compute_th_can_see_private_info', string="Có quyền xem thông tin cá nhân")
    th_email = fields.Char(string='Email', related='th_partner_id.email', store=True)
    th_phone_1 = fields.Char(string='Số điện thoại 1', related='th_partner_id.phone', store=True, readonly=False, tracking=True, index=True)
    th_phone_2 = fields.Char(string='Số điện thoại 2', related='th_partner_id.th_phone2', store=True)
    th_birthday = fields.Date(string='Ngày sinh', related='th_partner_id.th_birthday', store=True)
    th_gender = fields.Selection([('male', 'Nam'), ('female', 'Nữ')], string='Giới tính', related='th_partner_id.th_gender', store=True)
    th_province_id = fields.Many2one('res.country.state', string='Tỉnh/ Thành phố (Sinh sống)')
    
    # TRM Address fields
    th_country_id = fields.Many2one('res.country', string='Quốc Gia', default=lambda self: self.env.ref('base.vn'), related='th_partner_id.country_id', store=True)
    th_state_id = fields.Many2one('res.country.state', string='Tỉnh/ Thành phố', domain="[('country_id', '=?', th_country_id)]", related='th_partner_id.state_id', store=True)
    th_district_id = fields.Many2one('th.country.district', string='Quận/ Huyện', domain="[('th_state_id', '=?', th_state_id)]", related='th_partner_id.th_district_id', store=True)
    th_ward_id = fields.Many2one('th.country.ward', string='Phường/ Xã', domain="[('th_district_id', '=?', th_district_id), ('th_district_id.th_state_id', '=?', th_state_id)]", related='th_partner_id.th_ward_id', store=True)
    th_street = fields.Char(string='Đường phố', related='th_partner_id.street', store=True)

    th_country_tax_id = fields.Many2one('res.country', string='Quốc Gia (Xuất chứng từ thuế)', default=lambda self: self.env.ref('base.vn'))
    th_state_tax_id = fields.Many2one('res.country.state', string='Tỉnh/ Thành phố (Xuất chứng từ thuế)', domain="[('country_id', '=?', th_country_tax_id)]")
    th_district_tax_id = fields.Many2one('th.country.district', string='Quận/ Huyện (Xuất chứng từ thuế)', domain="[('th_state_id', '=?', th_state_tax_id)]")
    th_ward_tax_id = fields.Many2one('th.country.ward', string='Phường/ Xã (Xuất chứng từ thuế)', domain="[('th_district_id', '=?', th_district_tax_id), ('th_district_id.th_state_id', '=?', th_state_tax_id)]")

    th_contact_address = fields.Char(string='Địa chỉ liên lạc (Cũ)')
    th_merge_address = fields.Char(string='Địa chỉ sau sáp nhập')
    th_new_country_id = fields.Many2one('res.country', string='Quốc gia (Mới)', default=lambda self: self.env.ref('base.vn'))
    th_new_ward_id = fields.Many2one('th.new.wardname', string="Phường/Xã (Mới)", domain="[('th_new_province_id', '=?', th_new_state_id)]")
    th_new_state_id = fields.Many2one('res.country.state', string='Tỉnh/TP (Mới)', domain="[('country_id', '=?', th_new_country_id)]")
    th_work_unit = fields.Char(string='Đơn vị công tác')
    th_teaching_field_id = fields.Many2one('th.lpm3.teaching.field', string='Lĩnh vực giảng dạy', tracking=True, index=True)
    th_teaching_subject = fields.Char(string='Môn học giảng dạy')
    th_experience = fields.Text(string='Kinh nghiệm làm việc')
    th_profile_link = fields.Char(string='Link hồ sơ')
    th_title = fields.Char(string='Chức danh')
    th_academic_rank_1 = fields.Char(string='Học hàm 1')
    th_academic_rank_2 = fields.Char(string='Học hàm 2')
    th_degree_1 = fields.Char(string='Bằng cấp 1')
    th_degree_2 = fields.Char(string='Bằng cấp 2')
    th_degree_3 = fields.Char(string='Bằng cấp 3')
    th_degree_image = fields.Many2many('ir.attachment', 'th_lpm3_lecturer_degree_image_rel', 'lecturer_id', 'attachment_id', string='Ảnh bằng cấp')
    th_degree_image_name = fields.Char(string='Tên tệp ảnh bằng cấp')
    th_certificate_1 = fields.Char(string='Chứng chỉ 1')
    th_certificate_2 = fields.Char(string='Chứng chỉ 2')
    th_certificate_3 = fields.Char(string='Chứng chỉ 3')
    th_certificate_image = fields.Many2many('ir.attachment', 'th_lpm3_lecturer_certificate_image_rel', 'lecturer_id', 'attachment_id', string='Ảnh chứng chỉ')
    th_certificate_image_name = fields.Char(string='Tên tệp ảnh chứng chỉ')
    th_grade_code_id = fields.Many2one('th.lpm3.grade.code', string='Mã ngạch')
    th_bank_ids = fields.One2many(related='th_partner_id.bank_ids', readonly=False, string='Ngân hàng')
    th_number = fields.Char(string='Số CCCD', related='th_partner_id.th_citizen_identification', store=True)
    th_issue_date = fields.Date(string='Ngày cấp', related='th_partner_id.th_date_identification', store=True)
    th_issue_place = fields.Char(string='Nơi cấp', related='th_partner_id.th_place_identification', store=True)
    th_image = fields.Many2many('ir.attachment', 'th_lpm3_lecturer_image_rel', 'lecturer_id', 'attachment_id', string='Ảnh CCCD')
    th_image_name = fields.Char(string='Tên tệp ảnh CCCD')
    th_tax_code = fields.Char(string='Mã số thuế', related='th_partner_id.vat', store=True)
    th_tax_address = fields.Char(string='Địa chỉ xuất chứng từ thuế')
    th_profile_status = fields.Selection([('enough', 'Đã đủ'), ('missing', 'Chưa đủ'), ('minimum', 'Đã đủ tối thiểu')], string='Tình trạng hồ sơ')
    th_handover_status = fields.Selection([('waiting', 'Chờ bàn giao'), ('not_handover', 'Chưa bàn giao'), ('done', 'Đã bàn giao')], string='Tình trạng bàn giao KT')
    th_handover_date = fields.Date(string='Ngày bàn giao')
    th_attachment = fields.Many2many('ir.attachment', 'th_lpm3_lecturer_attachment_rel', 'lecturer_id', 'attachment_id', string='Tệp đính kèm')
    th_attachment_name = fields.Char(string='Tên tệp đính kèm')
    th_note = fields.Text(string='Ghi chú')
    th_ethics = fields.Selection([('good', 'Tốt'), ('average', 'Trung bình'), ('poor', 'Kém')], string='Phẩm chất đạo đức')
    th_work_attitude = fields.Char(string='Thái độ làm việc')
    th_collaboration_level = fields.Selection([('poor', 'Chưa tốt'), ('pass', 'Đạt'), ('good', 'Tốt'), ('excellent', 'Rất tốt')], string='Mức độ phối hợp')
    th_reputation = fields.Selection([('on_time', 'Đảm bảo kế hoạch'), ('sometimes_late', 'Thi thoảng chậm kế hoạch'), ('often_late', 'Thường xuyên chậm kế hoạch')], string='Mức độ uy tín')
    th_long_term_coop = fields.Selection([('ready', 'Sẵn sàng'), ('average', 'Trung bình'), ('not_ready', 'Không sẵn sàng')], string='Hợp tác lâu dài')
    th_teaching_skill = fields.Selection([('good', 'Tốt'), ('average', 'Trung bình'), ('poor', 'Chưa đạt')], string='Khả năng sư phạm')
    th_performance_skill = fields.Char(string='Khả năng diễn xuất')
    th_voice = fields.Selection([('standard', 'Phổ thông, rõ ràng dễ nghe'), ('lisp', 'Có ngọng'), ('regional_clear', 'Giọng vùng miền, dễ nghe'), ('regional_difficult', 'Giọng vùng miền, khó nghe')], string='Giọng nói')
    th_word_skill = fields.Selection([('good', 'Tốt'), ('basic', 'Biết cơ bản'), ('need_help', 'Chưa thành thạo, cần hướng dẫn'), ('poor', 'Yếu')], string='Kỹ năng Word')
    th_powerpoint_skill = fields.Selection([('good', 'Tốt'), ('basic', 'Biết cơ bản'), ('need_help', 'Chưa thành thạo, cần hướng dẫn'), ('poor', 'Yếu')], string='Kỹ năng PowerPoint')
    th_excel_skill = fields.Selection([('good', 'Tốt'), ('basic', 'Biết cơ bản'), ('need_help', 'Chưa thành thạo, cần hướng dẫn'), ('poor', 'Yếu')], string='Kỹ năng Excel')
    th_comment = fields.Text(string='Nhận xét khác')
    def _domain_th_responsible_01_ids(self):
        teams = self.env['th.lpm3.team'].sudo().search([])
        user_ids = (teams.mapped('th_member_ids') | teams.mapped('th_manager_id')).ids
        return [('id', 'in', user_ids)]

    th_responsible_01_ids = fields.Many2many(
        'res.users', 
        'th_lpm3_lecturer_responsible_01_rel',
        'lecturer_id', 'user_id',
        string='Người phụ trách 01', 
        domain=_domain_th_responsible_01_ids,
        tracking=True
    )
    th_responsible_02_id = fields.Many2one(
        'res.users', 
        string='Người phụ trách 02',
        domain=lambda self: [('groups_id', 'in', [self.env.ref('th_lpm3.group_lpm3_employee_02').id])]
    )
    th_manager_ids = fields.Many2many('res.users', 'th_lpm3_lecturer_manager_rel', 'lecturer_id', 'user_id', string='Người quản lý', compute='_compute_manager_id', store=True)
    th_request_ids = fields.One2many('th.lpm3.warehouse.request', 'th_lecturer_id', string='Phiếu đề xuất cấp kho')
    th_opportunity_count = fields.Integer(compute='_compute_opportunity_count', string='Số cơ hội')
    th_request_count = fields.Integer(string='Số phiếu đề xuất', compute='_compute_request_count')
    th_assign_date = fields.Datetime(string='Ngày cấp kho', readonly=True, tracking=True)
    th_assignment_state = fields.Selection([
        ('uncontacted', 'GV0 - Chưa tương tác'),
        ('interacted', 'Đã tương tác'),
        ('recalled', 'Đã thu hồi'),
    ], string='Trạng thái cấp kho', readonly=True, tracking=True)
    th_last_interaction_date = fields.Datetime(string='Lần tương tác gần nhất', readonly=True)
    th_recall_history_ids = fields.One2many('th.lpm3.recall.history', 'th_lecturer_id', string='Lịch sử thu hồi', readonly=True)
    th_assessment_ids = fields.One2many('th.lpm3.assessment', 'th_lecturer_id', string='Phiếu thẩm định', readonly=True)
    th_assessment_sub_ids = fields.One2many('th.lpm3.assessment.sub.lecturer', 'th_lecturer_id', string='Phiếu thẩm định (phụ)', readonly=True)
    th_is_in_my_team = fields.Boolean(compute='_compute_th_is_in_my_team', search='_search_th_is_in_my_team', string='Thuộc nhóm của tôi')


    @api.onchange('th_phone_1', 'th_phone_2')
    def _onchange_phones(self):
        for rec in self:
            phones = [p for p in (rec.th_phone_1, rec.th_phone_2) if p]
            if phones and not rec.th_partner_id:
                domain = []
                for p in phones:
                    domain.extend(['|', ('phone', '=', p), ('th_phone2', '=', p)])
                # Balance the OR operators. If 1 phone: 1 OR. If 2 phones: 3 ORs.
                if len(phones) == 1:
                    domain = ['|', ('phone', '=', phones[0]), ('th_phone2', '=', phones[0])]
                elif len(phones) == 2:
                    domain = ['|', '|', '|', ('phone', '=', phones[0]), ('th_phone2', '=', phones[0]), ('phone', '=', phones[1]), ('th_phone2', '=', phones[1])]
                partner = self.env['res.partner'].search(domain, limit=1)
                if partner:
                    rec.th_partner_id = partner

    
    @api.depends('th_responsible_01_ids', 'th_responsible_02_id', 'th_manager_ids')
    def _compute_th_can_see_private_info(self):
        is_admin = self.env.user.has_group('th_lpm3.group_lpm3_admin')
        is_center_manager = self.env.user.has_group('th_lpm3.group_lpm3_center_manager')
        approvers_str = self.env['ir.config_parameter'].sudo().get_param('th_lpm3.warehouse_approver_ids', default="[]")
        approver_ids = eval(approvers_str) if approvers_str else []
        user_id = self.env.user.id
        
        for record in self:
            if is_admin or is_center_manager or (user_id in approver_ids):
                record.th_can_see_private_info = True
                continue
            can_see = False
            if not record.id or isinstance(record.id, models.NewId):
                can_see = True
            elif record.th_responsible_01_ids and user_id in record.th_responsible_01_ids.ids:
                can_see = True
            elif record.th_manager_ids and user_id in record.th_manager_ids.ids:
                can_see = True
            elif record.th_responsible_02_id and user_id == record.th_responsible_02_id.id:
                can_see = True
                
            record.th_can_see_private_info = can_see


    @api.depends('th_responsible_01_ids', 'th_manager_ids')
    def _compute_th_can_edit(self):
        has_write_access = self.env['th.lpm3.lecturer'].check_access_rights('write', raise_exception=False)
        has_create_access = self.env['th.lpm3.lecturer'].check_access_rights('create', raise_exception=False)
        for record in self:
            can_edit = False
            if not record.id or isinstance(record.id, models.NewId):
                can_edit = has_create_access
            elif has_write_access:
                try:
                    record.check_access_rule('write')
                    can_edit = True
                except Exception:
                    pass
            record.th_can_edit = can_edit

    def _compute_th_is_in_my_team(self):
        for record in self:
            record.th_is_in_my_team = True

    def read(self, fields=None, load='_classic_read'):
        res = super(ThLpm3Lecturer, self).read(fields, load=load)
        if self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            return res

        sensitive_fields = {'th_phone_1', 'th_phone_2', 'th_email', 'th_contact_address', 'th_merge_address'}
        if fields:
            fields_to_mask = sensitive_fields.intersection(set(fields))
        else:
            fields_to_mask = sensitive_fields
            
        if not fields_to_mask:
            return res
            
        record_ids = [r['id'] for r in res if 'id' in r]
        if not record_ids:
            return res
            
        recalled_ids = self.env['th.lpm3.lecturer'].search([
            ('id', 'in', record_ids),
            ('th_assignment_state', '=', 'recalled')
        ]).ids
        
        recalled_set = set(recalled_ids)
        for record in res:
            if record.get('id') in recalled_set:
                for f in fields_to_mask:
                    if record.get(f):
                        record[f] = '***'
        return res

    @api.model
    def _search_th_is_in_my_team(self, operator, value):
        if self.env.user.has_group('th_lpm3.group_lpm3_admin') or self.env.user.has_group('th_lpm3.group_lpm3_center_manager'):
            return [(1, '=', 1)] if value else [(0, '=', 1)]
        
        team_manager_ids = (self.env.user.th_lpm3_team_ids.mapped('th_manager_id') | (self.env.user if self.env.user.th_manager_team_ids else self.env['res.users'])).ids
        user_id = self.env.user.id
        
        domain = ['|', '|', ('th_manager_ids', 'in', team_manager_ids), ('create_uid', '=', user_id), ('th_responsible_01_ids', 'in', [user_id])]
        if not value:
            domain.insert(0, '!')
        return domain

    _sql_constraints = [
        ('phone_1_unique', 'unique(th_phone_1)', 'Lỗi, contact đã có trên hệ thống'),
        ('customer_code_unique', 'unique(th_customer_code)', 'Mã khách hàng đã tồn tại.'),
        ('th_partner_id_unique', 'unique(th_partner_id)', 'Khách hàng này đã được gắn với một giảng viên khác trên hệ thống.'),
    ]

    @api.depends('th_responsible_01_ids')
    def _compute_manager_id(self):
        all_teams = self.env['th.lpm3.team'].sudo().search([])
        manager_user_ids = set(all_teams.mapped('th_manager_id').ids)

        for record in self:
            managers = self.env['res.users']
            if record.th_responsible_01_ids:
                for user in record.th_responsible_01_ids:
                    origin_user = user._origin if hasattr(user, '_origin') and user._origin else user
                    u_id = origin_user.id
                    if not u_id:
                        continue

                    # Nếu người phụ trách 01 là quản lý nhóm rồi thì lấy chính nó làm người quản lý
                    if u_id in manager_user_ids or origin_user.has_group('th_lpm3.group_lpm3_team_manager'):
                        managers |= origin_user
                    else:
                        # Nếu là thành viên thì lấy đúng người quản lý của đội nhóm mà nhân sự thuộc về
                        member_teams = all_teams.filtered(lambda t: u_id in t.th_member_ids.ids)
                        if member_teams:
                            managers |= member_teams.mapped('th_manager_id').filtered(lambda m: m.id)

            record.th_manager_ids = managers

    @api.onchange('th_responsible_01_ids')
    def _onchange_th_responsible_01_ids(self):
        self._compute_manager_id()

    def _compute_request_count(self):
        counts = self.env['th.lpm3.warehouse.request'].read_group(
            [('th_lecturer_id', 'in', self.ids)], ['th_lecturer_id'], ['th_lecturer_id']
        )
        mapped = {item['th_lecturer_id'][0]: item['th_lecturer_id_count'] for item in counts}
        for record in self:
            record.th_request_count = mapped.get(record.id, 0)

    def _compute_opportunity_count(self):
        for record in self:
            long_count = self.env['th.lpm3.long.opportunity'].sudo().search_count([('th_lecturer_id', '=', record.id)])
            short_count = self.env['th.lpm3.short.opportunity'].sudo().search_count([('th_lecturer_id', '=', record.id)])
            record.th_opportunity_count = long_count + short_count

    def action_propose_warehouse_assignment(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('th_lpm3.action_th_lpm3_warehouse_request')
        action['context'] = {'default_th_lecturer_id': self.id}
        action['view_mode'] = 'form'
        action['views'] = [(False, 'form')]
        action['target'] = 'current'
        return action

    def action_view_warehouse_requests(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('th_lpm3.action_th_lpm3_warehouse_request')
        action['domain'] = [('th_lecturer_id', '=', self.id)]
        action['context'] = {'default_th_lecturer_id': self.id}
        return action

    def action_open_partner(self):
        self.ensure_one()
        if not self.th_partner_id:
            return False
        return {
            'name': _('Thông tin khách hàng'),
            'type': 'ir.actions.act_window',
            'res_model': 'res.partner',
            'res_id': self.th_partner_id.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }

    def action_view_opportunities_wizard(self):
        self.ensure_one()
        long_opps = self.env['th.lpm3.long.opportunity'].sudo().search([('th_lecturer_id', '=', self.id)])
        short_opps = self.env['th.lpm3.short.opportunity'].sudo().search([('th_lecturer_id', '=', self.id)])
        
        long_lines = []
        for opp in long_opps:
            long_lines.append((0, 0, {
                'th_origin_name': opp.th_origin_id.name if opp.th_origin_id else '',
                'th_course_name': opp.th_subject_name or '',
                'th_level_name': opp.th_level_id.name if opp.th_level_id else '',
            }))
            
        short_lines = []
        for opp in short_opps:
            solution_lines = ', '.join(opp.th_solution_line_ids.mapped('name'))
            subjects = ', '.join(opp.th_subject_ids.mapped('name'))
            short_lines.append((0, 0, {
                'th_solution_line_name': solution_lines,
                'th_subject_name': subjects,
                'th_level_name': opp.th_level_id.name if opp.th_level_id else '',
            }))
            
        wizard = self.env['th.lpm3.lecturer.opportunity.wizard'].create({
            'th_lecturer_id': self.id,
            'th_long_opportunity_ids': long_lines,
            'th_short_opportunity_ids': short_lines,
        })
        
        return {
            'name': 'Danh sách cơ hội',
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm3.lecturer.opportunity.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_mark_interacted(self):
        assigned = self.filtered('th_responsible_01_ids')
        assigned.write({
            'th_assignment_state': 'interacted',
            'th_last_interaction_date': fields.Datetime.now(),
        })
        return True
    @api.onchange('th_new_ward_id')
    def _onchange_th_new_ward_id(self):
        if self.th_new_ward_id:
            if self.th_new_ward_id.th_new_province_id:
                self.th_new_state_id = self.th_new_ward_id.th_new_province_id
            if self.th_new_state_id and self.th_new_state_id.country_id:
                self.th_new_country_id = self.th_new_state_id.country_id

    @api.onchange('th_new_state_id')
    def _onchange_th_new_state_id(self):
        if self.th_new_state_id:
            if self.th_new_state_id.country_id:
                self.th_new_country_id = self.th_new_state_id.country_id
            if self.th_new_ward_id and self.th_new_ward_id.th_new_province_id != self.th_new_state_id:
                self.th_new_ward_id = False
        return {
            'domain': {
                'th_new_ward_id': [('th_new_province_id', '=', self.th_new_state_id.id)] if self.th_new_state_id else []
            }
        }

    @api.onchange('th_new_country_id')
    def _onchange_th_new_country_id(self):
        if self.th_new_country_id:
            if self.th_new_state_id and self.th_new_state_id.country_id != self.th_new_country_id:
                self.th_new_state_id = False
                self.th_new_ward_id = False
        return {
            'domain': {
                'th_new_state_id': [('country_id', '=', self.th_new_country_id.id)] if self.th_new_country_id else []
            }
        }

    @api.onchange('th_ward_tax_id')
    def _onchange_th_ward_tax_id(self):
        if self.th_ward_tax_id:
            if self.th_ward_tax_id.th_district_id:
                self.th_district_tax_id = self.th_ward_tax_id.th_district_id
            if self.th_district_tax_id and self.th_district_tax_id.th_state_id:
                self.th_state_tax_id = self.th_district_tax_id.th_state_id
            if self.th_state_tax_id and self.th_state_tax_id.country_id:
                self.th_country_tax_id = self.th_state_tax_id.country_id

    @api.onchange('th_district_tax_id')
    def _onchange_th_district_tax_id(self):
        if self.th_district_tax_id:
            if self.th_district_tax_id.th_state_id:
                self.th_state_tax_id = self.th_district_tax_id.th_state_id
            if self.th_state_tax_id and self.th_state_tax_id.country_id:
                self.th_country_tax_id = self.th_state_tax_id.country_id
            if self.th_ward_tax_id and self.th_ward_tax_id.th_district_id != self.th_district_tax_id:
                self.th_ward_tax_id = False
        return {
            'domain': {
                'th_ward_tax_id': [('th_district_id', '=', self.th_district_tax_id.id)] if self.th_district_tax_id else (
                    [('th_district_id.th_state_id', '=', self.th_state_tax_id.id)] if self.th_state_tax_id else []
                )
            }
        }

    @api.onchange('th_state_tax_id')
    def _onchange_th_state_tax_id(self):
        if self.th_state_tax_id:
            if self.th_state_tax_id.country_id:
                self.th_country_tax_id = self.th_state_tax_id.country_id
            if self.th_district_tax_id and self.th_district_tax_id.th_state_id != self.th_state_tax_id:
                self.th_district_tax_id = False
                self.th_ward_tax_id = False
        return {
            'domain': {
                'th_district_tax_id': [('th_state_id', '=', self.th_state_tax_id.id)] if self.th_state_tax_id else [],
                'th_ward_tax_id': [('th_district_id.th_state_id', '=', self.th_state_tax_id.id)] if self.th_state_tax_id else []
            }
        }

    @api.onchange('th_country_tax_id')
    def _onchange_th_country_tax_id(self):
        if self.th_country_tax_id:
            if self.th_state_tax_id and self.th_state_tax_id.country_id != self.th_country_tax_id:
                self.th_state_tax_id = False
                self.th_district_tax_id = False
                self.th_ward_tax_id = False
        return {
            'domain': {
                'th_state_tax_id': [('country_id', '=', self.th_country_tax_id.id)] if self.th_country_tax_id else []
            }
        }

    # @api.constrains('th_phone_1', 'th_phone_2')
    # def _check_phone(self):
    #     for record in self:
    #         if record.th_phone_1 and not re.fullmatch(r'\d{10}', record.th_phone_1):
    #             raise ValidationError(_('Số điện thoại không hợp lệ, vui lòng nhập đủ 10 số'))
    #         if record.th_phone_2 and not re.fullmatch(r'\d{10}', record.th_phone_2):
    #             raise ValidationError(_('Số điện thoại 2 không hợp lệ, vui lòng nhập đủ 10 số'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name') and isinstance(vals['name'], str):
                vals['name'] = vals['name'].strip()
            if not vals.get('th_partner_id') and vals.get('name'):
                partner_vals = {}
                mapping = {
                    'name': 'name',
                    'th_phone_1': 'phone',
                }
                for lec_field, part_field in mapping.items():
                    if lec_field in vals:
                        partner_vals[part_field] = vals[lec_field]
                if partner_vals:
                    partner = self.env['res.partner'].sudo().create(partner_vals)
                    vals['th_partner_id'] = partner.id
                    
            
            # Gắn partner_id vào các lệnh tạo tài khoản ngân hàng để tránh lỗi của res.partner.bank
            if vals.get('th_partner_id') and vals.get('th_bank_ids'):
                for command in vals['th_bank_ids']:
                    if command[0] in (0, 1) and isinstance(command[2], dict):
                        command[2]['partner_id'] = vals['th_partner_id']
                        
        res = super().create(vals_list)
        for record in res:
            if record.th_responsible_01_ids:
                record._compute_manager_id()
        return res

    def write(self, vals):
        if vals.get('name') and isinstance(vals['name'], str):
            vals['name'] = vals['name'].strip()
        # Gắn partner_id vào các lệnh tạo/sửa tài khoản ngân hàng
        if 'th_bank_ids' in vals:
            for record in self:
                partner_id = vals.get('th_partner_id', record.th_partner_id.id)
                if partner_id:
                    for command in vals['th_bank_ids']:
                        if command[0] in (0, 1) and isinstance(command[2], dict):
                            command[2]['partner_id'] = partner_id
        if 'th_responsible_01_ids' in vals and 'th_manager_ids' in vals:
            vals.pop('th_manager_ids', None)
        res = super().write(vals)
        if 'th_responsible_01_ids' in vals:
            for record in self:
                record._compute_manager_id()
        return res
