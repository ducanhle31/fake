from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


LEVELS = [
    ('gv0', 'GV0'), ('gv1a', 'GV1A'), ('gv1b', 'GV1B'),
    ('gv2a', 'GV2A'), ('gv2b', 'GV2B'), ('gv3', 'GV3'),
]


class ThLpm3LongProject(models.Model):
    _name = 'th.lpm3.long.project'
    _description = 'Dự án Giảng viên dài hạn LPM3'
    _order = 'name'

    th_source_project_id = fields.Many2one('th.project.lpm', string='Dự án LPM1', required=True, ondelete='cascade', index=True)
    name = fields.Char(related='th_source_project_id.name', string='Tên dự án', store=True, readonly=True)
    th_project_code = fields.Char(related='th_source_project_id.th_project_code', string='Mã dự án', store=True, readonly=True)
    th_origin_id = fields.Many2one(related='th_source_project_id.th_university_id', string='Trường', store=True, readonly=True)
    th_course_ids = fields.One2many('th.lpm3.long.course', 'th_project_id', string='Môn học')
    th_course_count = fields.Integer(compute='_compute_course_count', string='Số môn học')
    th_opportunity_count = fields.Integer(compute='_compute_opportunity_count', string='Số cơ hội')

    _sql_constraints = [('source_project_unique', 'unique(th_source_project_id)', 'Dự án LPM1 đã được chuyển sang LPM3.')]

    def _compute_course_count(self):
        for record in self:
            record.th_course_count = len(record.th_course_ids)

    def _compute_opportunity_count(self):
        for record in self:
            record.th_opportunity_count = sum(record.th_course_ids.mapped('th_opportunity_count'))

    def action_view_courses(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('th_lpm3.action_th_lpm3_long_course')
        action['domain'] = [('th_project_id', '=', self.id)]
        action['context'] = {'default_th_project_id': self.id}
        return action


class ThLpm3LongCourse(models.Model):
    _name = 'th.lpm3.long.course'
    _description = 'Môn học Giảng viên dài hạn LPM3'
    _order = 'th_subject_name'
    _rec_name = 'th_subject_name'

    th_project_id = fields.Many2one('th.lpm3.long.project', string='Dự án LPM3', required=True, ondelete='cascade', index=True)
    th_source_course_id = fields.Many2one('th.product.manufacturing', string='Môn học LPM1', required=True, ondelete='cascade', index=True)
    th_aum_code = fields.Char(related='th_source_course_id.th_default_code', string='Mã HL AUM', store=True, readonly=True)
    th_origin_id = fields.Many2one(related='th_source_course_id.th_units_used_id', string='Đơn vị sử dụng', store=True, readonly=True)
    th_major_ids = fields.Many2many(related='th_source_course_id.th_major_ids', string='Ngành học', readonly=True)
    th_subject_name = fields.Char(related='th_source_course_id.th_project_template_id.name', string='Tên học phần', store=True, readonly=True)
    th_credit = fields.Integer(related='th_source_course_id.th_number_of_credits', string='Số tín chỉ', store=True, readonly=True)
    th_opportunity_ids = fields.One2many('th.lpm3.long.opportunity', 'th_course_id', string='Cơ hội Giảng viên')
    th_opportunity_count = fields.Integer(compute='_compute_opportunity_count', string='Số cơ hội')

    _sql_constraints = [('source_course_unique', 'unique(th_source_course_id)', 'Môn học LPM1 đã được chuyển sang LPM3.')]

    def _compute_opportunity_count(self):
        for record in self:
            record.th_opportunity_count = len(record.th_opportunity_ids)

    def action_view_opportunities(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('th_lpm3.action_th_lpm3_long_opportunity')
        action['domain'] = [('th_course_id', '=', self.id)]
        # The course action is intentionally read-only (create=False).  Override
        # that flag when drilling down because opportunities are created here.
        action['context'] = {
            'create': True,
            'default_th_course_id': self.id,
        }
        return action


class ThProjectLpm(models.Model):
    _inherit = 'th.project.lpm'

    th_is_lpm34 = fields.Boolean(string='Đã chuyển sang LPM34', default=False, copy=False, readonly=True)

    def action_transfer_lpm34(self):
        project_model = self.env['th.lpm3.long.project'].sudo()
        course_model = self.env['th.lpm3.long.course'].sudo()
        for source in self:
            project = project_model.search([('th_source_project_id', '=', source.id)], limit=1)
            if not project:
                project = project_model.create({'th_source_project_id': source.id})
            for source_course in source.th_product_manufacturing_ids:
                course = course_model.search([('th_source_course_id', '=', source_course.id)], limit=1)
                values = {'th_project_id': project.id, 'th_source_course_id': source_course.id}
                if course:
                    course.write({'th_project_id': project.id})
                else:
                    course_model.create(values)
            source.th_is_lpm34 = True
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'title': _('LPM3'), 'message': _('Đã cập nhật dự án và môn học sang LPM3.'), 'type': 'success', 'sticky': False},
        }


class ThLpm3LevelState(models.Model):
    _name = 'th.lpm3.level.state'
    _description = 'Trạng thái Level Cơ hội GV'
    _order = 'sequence, id'
    
    name = fields.Char(required=True, string='Tên trạng thái')
    th_level_id = fields.Many2one('th.lpm3.level', string='Level', required=True, domain="[('th_program_type', 'in', ['short', 'long', 'assessment'])]")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)
class ThLpm3CallState(models.Model):
    _name = 'th.lpm3.call.state'
    _description = 'Trạng thái gọi Cơ hội GV'
    _rec_name = 'name'
    _order = 'sequence, id'


    name = fields.Char(required=True, string='Tên trạng thái')
    th_description = fields.Char(string='Mô tả')
    th_level_state_id = fields.Many2one('th.lpm3.level.state', string='Trạng thái Level', required=True)
    th_status_detail_ids = fields.Many2many('th.lpm3.call.detail.state', 'th_call_detail_call_state_rel', 'call_state_id', 'detail_id', string='Trạng thái gọi chi tiết')
    th_is_contract_agreed = fields.Boolean(string='Đồng ý HĐ')
    th_is_information_acquired = fields.Boolean(string='Đã nắm thông tin')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)


class ThLpm3CallDetailState(models.Model):
    _name = 'th.lpm3.call.detail.state'
    _description = 'Trạng thái gọi chi tiết Cơ hội GV'
    _rec_name = 'name'
    _order = 'sequence, id'
    
    name = fields.Char(required=True, string='Tên trạng thái chi tiết')
    th_description = fields.Char(string='Mô tả')
    th_level_ids = fields.Many2many('th.lpm3.call.state', 'th_call_detail_call_state_rel', 'detail_id', 'call_state_id', string='Trạng thái gọi áp dụng')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)

class ThLpm3LongOpportunityHistory(models.Model):
    _name = 'th.lpm3.long.opportunity.history'
    _description = 'Lịch sử Cơ hội GV dài hạn'
    _order = 'th_change_date desc, id desc'

    th_opportunity_id = fields.Many2one('th.lpm3.long.opportunity', required=True, ondelete='cascade', index=True)
    th_change_date = fields.Datetime(default=fields.Datetime.now, required=True, readonly=True, string='Ngày thay đổi')
    th_changed_by_id = fields.Many2one('res.users', default=lambda self: self.env.user, required=True, readonly=True, string='Người thực hiện')
    th_change_type = fields.Selection([('create', 'Khởi tạo'), ('level', 'Level'), ('call', 'Trạng thái gọi'), ('responsible', 'Người phụ trách'), ('contact', 'Thông tin liên hệ')], required=True, readonly=True, string='Loại thay đổi')
    th_old_value = fields.Char(string='Giá trị cũ', readonly=True)
    th_new_value = fields.Char(string='Giá trị mới', readonly=True)
    th_note = fields.Text(string='Thông tin liên hệ chi tiết', readonly=True)



class ThLpm3LongOpportunity(models.Model):
    _name = 'th.lpm3.long.opportunity'
    _description = 'Cơ hội Giảng viên dài hạn'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'
    _rec_name = 'name'

    th_can_edit = fields.Boolean(compute='_compute_th_can_edit', string="Có quyền sửa")
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True, ondelete='restrict', tracking=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã khách hàng', store=True, readonly=True)
    name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', store=True, readonly=True)
    th_work_unit = fields.Char(related='th_lecturer_id.th_work_unit', string='Đơn vị công tác', store=True, readonly=True)
    th_email = fields.Char(string='Email')
    th_phone_1 = fields.Char(string='Số điện thoại 1')
    th_phone_2 = fields.Char(string='Số điện thoại 2')
    th_job = fields.Selection([('production', 'Giảng viên sản xuất'), ('review', 'Giảng viên RSHL'), ('collaborator', 'Cộng tác viên'), ('expert', 'Chuyên gia')], string='Công việc')
    th_course_id = fields.Many2one('th.lpm3.long.course', string='Mã HL AUM', required=True, ondelete='restrict', tracking=True)
    th_allowed_lecturer_ids = fields.Many2many(
        'th.lpm3.lecturer', compute='_compute_allowed_lecturer_ids',
        string='Giảng viên đã được duyệt cấp kho',
    )
    th_aum_code = fields.Char(related='th_course_id.th_aum_code', string='Mã HL AUM', store=True, readonly=True)
    th_origin_id = fields.Many2one(related='th_course_id.th_origin_id', string='Đơn vị sử dụng', store=True, readonly=True)
    th_major_ids = fields.Many2many(related='th_course_id.th_major_ids', string='Ngành học', readonly=True)
    th_subject_name = fields.Char(related='th_course_id.th_subject_name', string='Tên học phần', store=True, readonly=True)
    th_credit = fields.Integer(related='th_course_id.th_credit', string='Số tín chỉ', store=True, readonly=True)
    th_allowed_responsible_ids = fields.Many2many('res.users', compute='_compute_allowed_responsible_ids')
    th_lpm3_user_ids = fields.Many2many('res.users', compute='_compute_lpm3_user_ids')
    th_responsible_01_id = fields.Many2one('res.users', string='Người phụ trách 01', domain="[('id', 'in', th_allowed_responsible_ids)]", tracking=True)
    th_responsible_02_id = fields.Many2one('res.users', string='Người phụ trách 02', tracking=True)
    th_manager_id = fields.Many2one('res.users', string='Người quản lý', compute='_compute_manager_id', store=True)
    th_level_id = fields.Many2one('th.lpm3.level', string='Level', domain="[('th_program_type', '=', 'long')]", group_expand='_read_group_th_level', default=lambda self: self.env['th.lpm3.level'].search([('th_code', '=', 'gv0'), ('th_program_type', '=', 'long')], limit=1).id, required=True, readonly=True, tracking=True, index=True)
    th_level_code = fields.Char(related='th_level_id.th_code', string='Mã Level', store=True)
    th_level_date = fields.Date(string='Ngày lên Level', default=fields.Date.context_today, readonly=True)
    th_level_state_id = fields.Many2one('th.lpm3.level.state', string='Trạng thái Level', tracking=True)
    th_call_state_id = fields.Many2one('th.lpm3.call.state', string='Trạng thái gọi', tracking=True)
    th_call_state_name = fields.Char(related='th_call_state_id.name')
    th_contract_agreed = fields.Boolean(related='th_call_state_id.th_is_contract_agreed', string='Đồng ý HĐ', readonly=True)
    th_information_acquired = fields.Boolean(related='th_call_state_id.th_is_information_acquired', string='Đã nắm thông tin', readonly=True)
    th_contact_detail_note = fields.Text(string='Thông tin liên hệ chi tiết', tracking=True)
    th_call_detail_state_id = fields.Many2one('th.lpm3.call.detail.state', string='Trạng thái gọi chi tiết', tracking=True)
    th_history_ids = fields.One2many('th.lpm3.long.opportunity.history', 'th_opportunity_id', string='Lịch sử', readonly=True)
    th_assessment_id = fields.One2many('th.lpm3.assessment', 'th_long_opportunity_id', string='Phiếu thẩm định', readonly=True)
    th_assessment_result = fields.Selection([('failed', 'Không đạt thẩm định'), ('passed', 'Đạt thẩm định'), ('closed', 'Đóng')], string='Kết quả thẩm định', readonly=True)

    th_is_in_my_team = fields.Boolean(compute='_compute_th_is_in_my_team', search='_search_th_is_in_my_team', string='Thuộc nhóm của tôi')

    def _compute_th_is_in_my_team(self):
        for record in self:
            record.th_is_in_my_team = True

    @api.depends('th_lecturer_id')
    def _compute_lpm3_user_ids(self):
        category = self.env.ref('th_lpm3.module_category_lpm3', raise_if_not_found=False)
        users = self.env['res.users'].search([('groups_id.category_id', '=', category.id)]) if category else self.env['res.users'].browse()
        for record in self:
            record.th_lpm3_user_ids = users.ids

    @api.depends('th_lecturer_id')
    @api.depends_context('uid')
    def _compute_allowed_responsible_ids(self):
        is_admin_or_center = (
            self.env.user.has_group('th_lpm3.group_lpm3_admin')
            or self.env.user.has_group('th_lpm3.group_lpm3_center_manager')
        )

        request_model = self.env['th.lpm3.warehouse.request']
        default_domain = ['|', ('th_lpm3_team_ids', '!=', False), ('th_manager_team_ids', '!=', False)]
        default_users = self.env['res.users'].search(default_domain)

        for record in self:
            if is_admin_or_center:
                record.th_allowed_responsible_ids = default_users
            else:
                if not record.th_lecturer_id:
                    record.th_allowed_responsible_ids = self.env['res.users'].browse()
                else:
                    users = self.env['res.users'].browse()
                    
                    allowed_emps = self.env['res.users'].browse()
                    if record.th_lecturer_id.th_responsible_01_ids:
                        allowed_emps |= record.th_lecturer_id.th_responsible_01_ids
                    
                    requests = request_model.search([
                        ('th_lecturer_id', '=', record.th_lecturer_id.id),
                        ('th_state_code', '=', 'g3')
                    ])
                    allowed_emps |= requests.mapped('create_uid')
                    users |= allowed_emps
                    
                    managers = allowed_emps.mapped('th_lpm3_team_ids.th_manager_id')
                    users |= managers
                    
                    top_managers = self.env['res.users'].search([
                        '|',
                        ('groups_id', 'in', self.env.ref('th_lpm3.group_lpm3_admin').id),
                        ('groups_id', 'in', self.env.ref('th_lpm3.group_lpm3_center_manager').id)
                    ])
                    users |= top_managers
                    
                    record.th_allowed_responsible_ids = users

    @api.depends('th_responsible_01_id')
    def _compute_manager_id(self):
        for record in self:
            if record.th_responsible_01_id:
                if record.th_responsible_01_id.th_lpm3_team_ids:
                    record.th_manager_id = record.th_responsible_01_id.th_lpm3_team_ids[0].th_manager_id
                elif record.th_responsible_01_id.th_manager_team_ids:
                    record.th_manager_id = record.th_responsible_01_id.th_manager_team_ids[0].th_manager_id
                else:
                    record.th_manager_id = False
            else:
                record.th_manager_id = False

    @api.onchange('th_lecturer_id')
    def _onchange_th_lecturer_id(self):
        if self.th_lecturer_id:
            self.th_responsible_01_id = self.th_lecturer_id.th_responsible_01_ids[0] if self.th_lecturer_id.th_responsible_01_ids else False
            self.th_responsible_02_id = self.th_lecturer_id.th_responsible_02_id
            self.th_email = self.th_lecturer_id.th_email
            self.th_phone_1 = self.th_lecturer_id.th_phone_1
            self.th_phone_2 = self.th_lecturer_id.th_phone_2
    @api.model
    def _read_group_th_level(self, levels, domain, order):
        return self.env['th.lpm3.level'].search([('th_program_type', '=', 'long')], order='sequence')


    @api.onchange('th_level_id')
    def _onchange_th_level(self):
        if self.th_level_id:
            level_state = self.env['th.lpm3.level.state'].search([('th_level_id', '=', self.th_level_id.id)], order='sequence, id', limit=1)
            self.th_level_state_id = level_state.id if level_state else False
            if level_state:
                call_state = self.env['th.lpm3.call.state'].search([('th_level_state_id', '=', level_state.id)], order='sequence, id', limit=1)
                self.th_call_state_id = call_state.id if call_state else False
                if call_state:
                    call_detail = self.env['th.lpm3.call.detail.state'].search([('th_level_ids', 'in', call_state.id)], order='sequence, id', limit=1)
                    self.th_call_detail_state_id = call_detail.id if call_detail else False
                else:
                    self.th_call_detail_state_id = False
            else:
                self.th_call_state_id = False
                self.th_call_detail_state_id = False

    @api.depends('th_responsible_01_id', 'th_manager_id')
    def _compute_th_can_edit(self):
        has_write_access = self.env['th.lpm3.long.opportunity'].check_access_rights('write', raise_exception=False)
        has_create_access = self.env['th.lpm3.long.opportunity'].check_access_rights('create', raise_exception=False)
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

    @api.model
    def _search_th_is_in_my_team(self, operator, value):
        if self.env.user.has_group('th_lpm3.group_lpm3_admin') or self.env.user.has_group('th_lpm3.group_lpm3_center_manager'):
            return [(1, '=', 1)] if value else [(0, '=', 1)]
        
        team_manager_ids = self.env.user.th_lpm3_team_ids.th_manager_id.ids
        user_id = self.env.user.id
        
        domain = ['|', '|', ('th_manager_id', 'in', team_manager_ids), ('create_uid', '=', user_id), ('th_responsible_01_id', '=', user_id)]
        if not value:
            domain.insert(0, '!')
        return domain

    @api.depends('th_course_id')
    @api.depends_context('uid')
    def _compute_allowed_lecturer_ids(self):
        can_manage_all = (
            self.env.user.has_group('th_lpm3.group_lpm3_admin')
            or self.env.user.has_group('th_lpm3.group_lpm3_center_manager')
        )
        is_team_manager = self.env.user.has_group('th_lpm3.group_lpm3_team_manager') and not can_manage_all
        
        request_model = self.env['th.lpm3.warehouse.request']
        for record in self:
            origin = record.th_course_id.th_origin_id
            template = record.th_course_id.th_source_course_id.th_project_template_id
            requests = request_model.search([
                ('th_state_code', '=', 'g3'),
                ('th_program_type', '=', 'long'),
                ('th_origin_id', '=', origin.id),
                ('th_product_manufacturing_id.th_project_template_id', '=', template.id),
            ]) if origin and template else request_model.browse()
            lecturers = requests.mapped('th_lecturer_id')

            if not can_manage_all:
                user_requests = requests.filtered(lambda r: r.create_uid == self.env.user)
                created_lecturers = user_requests.mapped('th_lecturer_id')
                if is_team_manager:
                    lecturers = lecturers.filtered(
                        lambda lecturer: self.env.user in lecturer.th_manager_ids or self.env.user in lecturer.th_responsible_01_ids or lecturer in created_lecturers
                    )
                else:
                    lecturers = lecturers.filtered(
                        lambda lecturer: self.env.user in lecturer.th_responsible_01_ids or lecturer in created_lecturers
                    )

            record.th_allowed_lecturer_ids = lecturers

    def _check_approved_lecturer_course(self):
        for record in self:
            origin = record.th_course_id.th_origin_id
            template = record.th_course_id.th_source_course_id.th_project_template_id
            approved = self.env['th.lpm3.warehouse.request'].search_count([
                ('th_state_code', '=', 'g3'),
                ('th_program_type', '=', 'long'),
                ('th_lecturer_id', '=', record.th_lecturer_id.id),
                ('th_origin_id', '=', origin.id),
                ('th_product_manufacturing_id.th_project_template_id', '=', template.id),
            ])
            if not origin or not template or not approved:
                raise ValidationError(_(
                    'Giảng viên chưa được duyệt cấp kho cho học phần đã chọn.'
                ))

    def action_create_assessment(self):
        self.ensure_one()
        if self.th_level_code != 'gv2b' or not self.th_contract_agreed:
            raise ValidationError(_('Chỉ có thể tạo phiếu thẩm định khi ở Level GV2B và Trạng thái gọi là Đồng ý HĐ.'))
        existing = self.env['th.lpm3.assessment'].search([('th_long_opportunity_id', '=', self.id)], limit=1)
        if not existing:
            existing = self.env['th.lpm3.assessment'].create({'th_long_opportunity_id': self.id})
        return {
            'type': 'ir.actions.act_window',
            'name': _('Phiếu thẩm định'),
            'res_model': 'th.lpm3.assessment',
            'res_id': existing.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_create_contract_proposal(self):
        self.ensure_one()
        if self.th_level_code != 'gv3':
            raise ValidationError(_('Cơ hội chưa đạt trạng thái Đồng ý HĐ, không thể chuyển soạn hợp đồng'))
        proposal = self.env['th.lpm3.contract.proposal'].search([('th_long_opportunity_id', '=', self.id)], limit=1)
        if not proposal:
            proposal = self.env['th.lpm3.contract.proposal'].create({
                'th_long_opportunity_id': self.id,
                'state': 'draft'
            })
        action = self.env['ir.actions.act_window']._for_xml_id('th_lpm3.action_th_lpm3_contract_proposal')
        action['res_id'] = proposal.id
        return action

    def unlink(self):
        for record in self:
            histories = self.env['th.lpm3.recall.history'].sudo().search([
                ('th_opportunity_ref', '=', f'{record._name},{record.id}')
            ])
            if histories:
                histories.write({'th_opportunity_ref': False})
        return super().unlink()

    @api.model_create_multi
    def create(self, vals_list):
        defaults = self._default_workflow_values()
        for vals in vals_list:
            lecturer = self.env['th.lpm3.lecturer'].browse(vals.get('th_lecturer_id'))
            is_admin_or_center = (
                self.env.user.has_group('th_lpm3.group_lpm3_admin')
                or self.env.user.has_group('th_lpm3.group_lpm3_center_manager')
            )
            is_team_manager = self.env.user.has_group('th_lpm3.group_lpm3_team_manager') and not is_admin_or_center
            
            allowed = False
            if not lecturer or is_admin_or_center:
                allowed = True
            else:
                if self.env.user in lecturer.th_responsible_01_ids:
                    allowed = True
                elif is_team_manager and self.env.user in lecturer.th_manager_ids:
                    allowed = True
                else:
                    g3_creator = self.env['th.lpm3.warehouse.request'].search_count([
                        ('th_lecturer_id', '=', lecturer.id),
                        ('th_state_code', '=', 'g3'),
                        ('create_uid', '=', self.env.user.id)
                    ])
                    if g3_creator > 0:
                        allowed = True
                        
            if not allowed:
                raise ValidationError(_('Chỉ được tạo cơ hội cho contact đã được cấp cho bạn hoặc bạn đã tạo phiếu đề xuất g3.'))
            vals.setdefault('th_level_id', self.env['th.lpm3.level'].search([('th_code', '=', 'gv0'), ('th_program_type', '=', 'long')], limit=1).id)
            vals.setdefault('th_level_state_id', defaults['th_level_state_id'])
            vals.setdefault('th_call_state_id', defaults['th_call_state_id'])
        records = super().create(vals_list)
        records._check_approved_lecturer_course()
        for record in records:
            record._create_history('create', False, 'GV0', record.th_contact_detail_note)
        return records

    @api.model
    def _default_workflow_values(self):
        level_state = self.env['th.lpm3.level.state'].search([('th_level_id.th_code', '=', 'gv0'), ('th_level_id.th_program_type', '=', 'long')], order='sequence, id', limit=1)
        call_state = self.env['th.lpm3.call.state'].search([('th_level_state_id.th_level_id.th_code', '=', 'gv0'), ('th_level_state_id.th_level_id.th_program_type', '=', 'long')], order='sequence, id', limit=1)
        return {'th_level_state_id': level_state.id, 'th_call_state_id': call_state.id}

    def _create_history(self, th_change_type, th_old_value, th_new_value, th_note=False):
        self.env['th.lpm3.long.opportunity.history'].sudo().create({
            'th_opportunity_id': self.id, 'th_change_type': th_change_type,
            'th_old_value': th_old_value or False, 'th_new_value': th_new_value or False, 'th_note': th_note or False,
            'th_changed_by_id': self.env.user.id,
        })

    def write(self, vals):
        tracked = {record.id: {
            'level': record.th_level_code, 'level_label': record.th_level_id.name,
            'call': record.th_call_state_id.display_name, 'responsible': record.th_responsible_01_id.id,
            'th_note': record.th_contact_detail_note, 'course': record.th_course_id.id,
        } for record in self}
        if 'th_course_id' in vals:
            for record in self:
                if record.th_level_code in ('gv2a', 'gv2b', 'gv3') and vals['th_course_id'] != tracked[record.id]['course']:
                    raise ValidationError(_('Không được thay đổi mã HL AUM ở level này.'))
        if 'th_level_id' in vals and not self.env.context.get('from_assessment'):
            for record in self:
                target_level = self.env['th.lpm3.level'].browse(vals['th_level_id'])
                target = target_level.th_code
                
                if record.th_level_code == 'gv2b':
                    raise ValidationError(_('Level GV2B chỉ nhận kết quả từ thẩm định, không được tự ý chuyển.'))
                
                if target_level.sequence <= record.th_level_id.sequence:
                    raise ValidationError(_('Chỉ có thể chuyển lên Level cao hơn.'))
                
                gv3_level = self.env['th.lpm3.level'].search([('th_code', '=', 'gv3'), ('th_program_type', '=', 'long')], limit=1)
                
                max_skipped = 0
                if record.th_level_code == 'gv0':
                    max_skipped = 1
                elif gv3_level and record.th_level_id.sequence >= gv3_level.sequence:
                    max_skipped = 1
                
                intermediate_levels = self.env['th.lpm3.level'].search_count([
                    ('th_program_type', '=', 'long'),
                    ('sequence', '>', record.th_level_id.sequence),
                    ('sequence', '<', target_level.sequence)
                ])
                
                if intermediate_levels > max_skipped:
                    raise ValidationError(_('Không được chuyển nhảy cóc Level quá %s cấp từ %s sang %s.') % (max_skipped, record.th_level_id.name, target_level.name))
                if target == 'gv2b':
                    if not record.th_call_state_id or not record.th_call_state_id.th_is_information_acquired:
                        raise ValidationError(_('Cần đạt trạng thái gọi “Đã nắm được thông tin” trước khi lên GV2B.'))
        result = super().write(vals)
        if {'th_lecturer_id', 'th_course_id'}.intersection(vals):
            self._check_approved_lecturer_course()
        for record in self:
            old = tracked[record.id]
            if record.th_level_code != old['level']:
                record.th_level_date = fields.Date.context_today(record)
                record._create_history('level', old['level_label'] if old['level_label'] else '', record.th_level_id.name, record.th_contact_detail_note)
                
                # Auto create assessment when reaching GV2B
                # if record.th_level_code == 'gv2b':
                #     existing = self.env['th.lpm3.assessment'].search([('th_long_opportunity_id', '=', record.id)], limit=1)
                #     if not existing:
                #         self.env['th.lpm3.assessment'].create({'th_long_opportunity_id': record.id})

            if record.th_call_state_id.display_name != old['call']:
                if not record.th_call_detail_state_id and record.th_level_code in ('gv1a', 'gv1b', 'gv2a', 'gv2b'):
                    raise ValidationError(_('Vui lòng chọn trạng thái gọi chi tiết'))
                record._create_history('call', old['call'], record.th_call_state_id.display_name, record.th_contact_detail_note)

                record.th_lecturer_id.sudo().action_mark_interacted()
            if record.th_responsible_01_id.id != old['responsible']:
                record._create_history('responsible', self.env['res.users'].browse(old['responsible']).display_name, record.th_responsible_01_id.display_name)
            if 'th_contact_detail_note' in vals and record.th_contact_detail_note != old.get('th_note'):
                record._create_history('contact', old.get('th_note'), record.th_contact_detail_note, record.th_contact_detail_note)
        return result
