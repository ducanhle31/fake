from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class ThLpm3SolutionLine(models.Model):
    _name = 'th.lpm3.solution.line'
    _description = 'Dòng giải pháp'
    _rec_name = 'name'
    _order = 'th_code'

    th_code = fields.Char(string='Mã giải pháp', required=True)
    name = fields.Char(string='Tên giải pháp', required=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('th_code_unique', 'unique(th_code)', 'Mã giải pháp đã tồn tại.'),
    ]

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)


class ThLpm3Subject(models.Model):
    _name = 'th.lpm3.subject'
    _description = 'Bộ môn'
    _rec_name = 'name'
    _order = 'th_code'

    th_code = fields.Char(string='Mã bộ môn', required=True)
    name = fields.Char(string='Tên bộ môn', required=True)
    th_solution_line_id = fields.Many2one('th.lpm3.solution.line', string='Dòng giải pháp')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('th_code_unique', 'unique(th_code)', 'Mã bộ môn đã tồn tại.'),
    ]

    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)
class ThLpm3WarehouseRequest(models.Model):
    _name = 'th.lpm3.warehouse.request'
    _description = 'Phiếu đề xuất cấp Kho Giảng viên'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    name = fields.Char(string='Mã phiếu', readonly=True, copy=False, default=lambda self: _('Mới'))
    th_proposer_id = fields.Many2one('res.users', string='Người đề xuất cấp kho', required=True,
                                  readonly=True, default=lambda self: self.env.user, tracking=True)
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True,
                                     readonly=True, ondelete='restrict', tracking=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã khách hàng', store=True, readonly=True)
    lecturer_name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', store=True, readonly=True)
    th_teaching_field_id = fields.Many2one(related='th_lecturer_id.th_teaching_field_id', string='Lĩnh vực giảng dạy', store=True, readonly=True)
    th_program_type = fields.Selection([('long', 'Dài hạn'), ('short', 'Ngắn hạn')],
                                       string='Loại chương trình', required=True, default='long', tracking=True)
    th_available_origin_ids = fields.Many2many('th.origin', compute='_compute_available_origin_ids')
    th_origin_id = fields.Many2one('th.origin', string='Trường')
    th_major_ids = fields.Many2many('th.major', string='Ngành học')
    th_available_major_ids = fields.Many2many('th.major', compute='_compute_available_major_ids')
    th_available_project_template_ids = fields.Many2many(
        'th.product.manufacturing',
        compute='_compute_available_project_template_ids',
    )
    th_product_manufacturing_id = fields.Many2one(
        'th.product.manufacturing', string='Tên học phần/Khóa học sản xuất')
    th_solution_line_id = fields.Many2one('th.lpm3.solution.line', string='Dòng giải pháp')
    th_subject_id = fields.Many2one('th.lpm3.subject', string='Bộ môn')
    th_available_solution_line_ids = fields.Many2many('th.lpm3.solution.line', compute='_compute_available_solution_line_ids')
    th_available_subject_ids = fields.Many2many('th.lpm3.subject', compute='_compute_available_subject_ids')
    th_solution_line_name = fields.Char(related='th_solution_line_id.name', readonly=True)
    th_subject_name = fields.Char(related='th_subject_id.name', readonly=True)
    th_program_name = fields.Char(string='Chương trình', compute='_compute_program_name', store=True)
    th_reason = fields.Text(string='Lý do đề xuất', tracking=True)
    th_manager_id = fields.Many2one('res.users', string='Người quản lý', compute='_compute_manager', store=True, readonly=True)
    th_approver_ids = fields.Many2many(
        'res.users', 
        string='Người phê duyệt', 
        compute='_compute_th_approver_ids',
    )
    th_is_approver = fields.Boolean(compute='_compute_th_is_approver')

    def _compute_th_approver_ids(self):
        approver_ids_str = self.env['ir.config_parameter'].sudo().get_param('th_lpm3.warehouse_approver_ids', default="[]")
        approver_ids = eval(approver_ids_str) if approver_ids_str else []
        for rec in self:
            rec.th_approver_ids = [(6, 0, approver_ids)]

    @api.depends('th_approver_ids')
    def _compute_th_is_approver(self):
        user = self.env.user
        is_admin = user.has_group('th_lpm3.group_lpm3_admin')
        for rec in self:
            rec.th_is_approver = is_admin or (user.id in rec.th_approver_ids.ids)
    th_deadline = fields.Date(string='Deadline dự kiến', tracking=True)
    @api.model
    def _get_default_state(self, code):
        return self.env['th.lpm3.level'].search([('th_code', '=', code), ('th_program_type', '=', 'warehouse_request')], limit=1).id

    th_state_id = fields.Many2one('th.lpm3.level', string='Trạng thái', default=lambda self: self._get_default_state('g0'), required=True, readonly=True, tracking=True, index=True)
    th_state_code = fields.Char(related='th_state_id.th_code', string='Mã Trạng thái')
    th_approved_date = fields.Datetime(string='Ngày duyệt', readonly=True)

    @api.depends('th_proposer_id', 'th_proposer_id.th_lpm3_team_ids')
    def _compute_manager(self):
        for record in self:
            teams = record.th_proposer_id.th_lpm3_team_ids
            record.th_manager_id = teams[0].th_manager_id if teams else False

    @api.depends('th_program_type')
    def _compute_available_origin_ids(self):
        origin_model = self.env['th.origin']
        for record in self:
            module_name = 'APM' if record.th_program_type == 'short' else 'CRM'
            record.th_available_origin_ids = origin_model.search([
                ('th_module_ids.name', '=', module_name),
            ])

    @api.depends('th_origin_id', 'th_origin_id.th_university_major_ids', 'th_origin_id.th_university_major_ids.th_major_id')
    def _compute_available_major_ids(self):
        for record in self:
            record.th_available_major_ids = record.th_origin_id.th_university_major_ids.mapped('th_major_id')

    @api.depends('th_program_type', 'th_origin_id')
    def _compute_available_solution_line_ids(self):
        course_model = self.env['th.lpm3.short.course']
        for record in self:
            if record.th_program_type == 'short' and record.th_origin_id:
                courses = course_model.search([('th_project_id.th_origin_id', '=', record.th_origin_id.id)])
                record.th_available_solution_line_ids = courses.mapped('th_solution_line_id')
            else:
                record.th_available_solution_line_ids = False

    @api.depends('th_program_type', 'th_origin_id', 'th_solution_line_id')
    def _compute_available_subject_ids(self):
        course_model = self.env['th.lpm3.short.course']
        for record in self:
            if record.th_program_type == 'short' and record.th_origin_id and record.th_solution_line_id:
                courses = course_model.search([
                    ('th_project_id.th_origin_id', '=', record.th_origin_id.id),
                    ('th_solution_line_id', '=', record.th_solution_line_id.id)
                ])
                record.th_available_subject_ids = courses.mapped('th_subject_id')
            else:
                record.th_available_subject_ids = False

    @api.depends(
        'th_program_type', 'th_origin_id', 'th_major_ids',
        'th_solution_line_id', 'th_subject_id',
    )
    def _compute_available_project_template_ids(self):
        manufacturing_model = self.env['th.product.manufacturing']
        course_model = self.env['th.lpm3.short.course']
        for record in self:
            if record.th_program_type == 'long' and record.th_origin_id and record.th_major_ids:
                domain = [
                    ('th_units_used_id.th_module_ids.name', '=', 'CRM'),
                    ('th_units_used_id', '=', record.th_origin_id.id),
                    ('th_major_ids', 'in', record.th_major_ids.ids),
                ]
                record.th_available_project_template_ids = manufacturing_model.search(domain)
            elif (record.th_program_type == 'short' and record.th_origin_id
                  and record.th_solution_line_id and record.th_subject_id):
                courses = course_model.search([
                    ('th_project_id.th_origin_id', '=', record.th_origin_id.id),
                    ('th_solution_line_id', '=', record.th_solution_line_id.id),
                    ('th_subject_id', '=', record.th_subject_id.id)
                ])
                record.th_available_project_template_ids = courses.mapped('th_source_course_id')
            else:
                record.th_available_project_template_ids = False

    @api.depends('th_program_type', 'th_origin_id', 'th_major_ids', 'th_product_manufacturing_id', 'th_solution_line_id', 'th_subject_id')
    def _compute_program_name(self):
        for record in self:
            course_name = record.th_product_manufacturing_id.th_project_template_id.name
            major_names = ', '.join(record.th_major_ids.mapped('name'))
            values = ((record.th_origin_id.name, major_names, course_name)
                      if record.th_program_type == 'long'
                      else (record.th_origin_id.name, record.th_solution_line_id.name,
                            record.th_subject_id.name, course_name))
            record.th_program_name = ' / '.join(filter(None, values))

    @api.onchange('th_program_type')
    def _onchange_program_type(self):
        self.th_product_manufacturing_id = False
        self.th_origin_id = False
        self.th_major_ids = False
        self.th_solution_line_id = False
        self.th_subject_id = False

    @api.onchange('th_origin_id')
    def _onchange_origin(self):
        if self.th_major_ids:
            self.th_major_ids = self.th_major_ids & self.th_available_major_ids
        if self.th_solution_line_id and self.th_solution_line_id not in self.th_available_solution_line_ids:
            self.th_solution_line_id = False
        if self.th_subject_id and self.th_subject_id not in self.th_available_subject_ids:
            self.th_subject_id = False
        if self.th_product_manufacturing_id and self.th_product_manufacturing_id.th_units_used_id != self.th_origin_id:
            self.th_product_manufacturing_id = False

    @api.onchange('th_major_ids')
    def _onchange_major(self):
        if self.th_product_manufacturing_id and not (self.th_major_ids & self.th_product_manufacturing_id.th_major_ids):
            self.th_product_manufacturing_id = False

    @api.onchange('th_solution_line_id')
    def _onchange_solution_line(self):
        if self.th_subject_id and self.th_subject_id.th_solution_line_id != self.th_solution_line_id:
            self.th_subject_id = False
        if self.th_product_manufacturing_id and (self.th_product_manufacturing_id.th_c1 or '').strip() != self.th_solution_line_id.name.strip():
            self.th_product_manufacturing_id = False

    @api.onchange('th_subject_id')
    def _onchange_subject(self):
        if self.th_product_manufacturing_id and (self.th_product_manufacturing_id.th_c2 or '').strip() != self.th_subject_id.name.strip():
            self.th_product_manufacturing_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Mới')) == _('Mới'):
                vals['name'] = self.env['ir.sequence'].next_by_code('th.lpm3.warehouse.request') or _('Mới')
            vals['th_proposer_id'] = self.env.user.id
            vals['th_state_id'] = self._get_default_state('g0')
        records = super().create(vals_list)
        return records

    def write(self, vals):
        protected = {'th_proposer_id', 'th_lecturer_id', 'th_state_id'}
        if protected.intersection(vals) and not self.env.context.get('lpm3_workflow_write'):
            raise ValidationError(_('Không được sửa trực tiếp người đề xuất, giảng viên hoặc trạng thái phiếu.'))
        if any(record.th_state_id.th_code not in ('g0', 'g1') for record in self) and not self.env.context.get('lpm3_workflow_write'):
            raise ValidationError(_('Chỉ được chỉnh sửa phiếu ở trạng thái G0 hoặc G1.'))
        result = super().write(vals)
        return result

    def action_submit(self):
        for record in self:
            if record.th_state_id.th_code == 'g0':
                record._check_submit_data()
                record.with_context(lpm3_workflow_write=True).write({'th_state_id': self._get_default_state('g1')})
    def unlink(self):
        if any(record.th_state_id.th_code != 'g0' for record in self):
            raise ValidationError(_('Chỉ được xóa phiếu đang ở trạng thái G0.'))
        return super().unlink()

    def _check_submit_data(self):
        self.ensure_one()
        if not self.th_reason:
            raise ValidationError(_('Vui lòng nhập lý do đề xuất cấp kho'))
        if self.th_program_type == 'long' and (not self.th_origin_id or not self.th_major_ids):
            raise ValidationError(_('Vui lòng chọn đầy đủ thông tin chương trình'))
        if self.th_program_type == 'short' and (not self.th_origin_id or not self.th_solution_line_id or not self.th_subject_id):
            raise ValidationError(_('Vui lòng chọn đầy đủ thông tin chương trình'))

    def action_submit(self):
        for record in self:
            if record.th_state_id.th_code != 'g0':
                raise ValidationError(_('Chỉ phiếu G0 mới được gửi đề xuất.'))
            record._check_submit_data()
            record.with_context(lpm3_workflow_write=True).write({'th_state_id': self._get_default_state('g1')})
        return True

    def _check_manager_action(self):
        user = self.env.user
        is_admin = user.has_group('th_lpm3.group_lpm3_admin')
        approvers_str = self.env['ir.config_parameter'].sudo().get_param('th_lpm3.warehouse_approver_ids', default="[]")
        approvers_ids = eval(approvers_str) if approvers_str else []

        if not is_admin and user.id not in approvers_ids:
            raise ValidationError(_('Chỉ Người cấp kho (được cấu hình trong Thiết lập) hoặc Admin hệ thống mới được phép thực hiện thao tác này.'))

    def action_approve(self):
        self.ensure_one()
        self._check_manager_action()
        if self.th_state_id.th_code != 'g1':
            raise ValidationError(_('Chỉ phiếu G1 mới được duyệt.'))
        previous = self.search_count([('th_lecturer_id', '=', self.th_lecturer_id.id), ('th_state_id.th_code', '=', 'g3'), ('id', '!=', self.id)])
        if previous and not self.env.context.get('confirm_repeated_approval'):
            return {
                'type': 'ir.actions.act_window', 'name': _('Xác nhận duyệt cấp'),
                'res_model': 'th.lpm3.approval.confirm.wizard', 'view_mode': 'form', 'target': 'new',
                'context': {'default_th_request_id': self.id},
            }
        return self._approve()

    def _approve(self):
        self.ensure_one()
        approved_at = fields.Datetime.now()
        self.sudo().with_context(lpm3_workflow_write=True).write({'th_state_id': self._get_default_state('g3'), 'th_approved_date': approved_at})
        update_vals = {
            'th_responsible_01_ids': [(4, self.th_proposer_id.id)]
        }
        if not self.th_lecturer_id.th_responsible_01_ids:
            update_vals.update({
                'th_assign_date': approved_at,
                'th_assignment_state': 'uncontacted',
                'th_last_interaction_date': False,
            })
        self.th_lecturer_id.sudo().write(update_vals)
        return True

    def action_reject(self):
        self._check_manager_action()
        for record in self:
            if record.th_state_id.th_code != 'g1':
                raise ValidationError(_('Chỉ phiếu G1 mới được từ chối.'))
            record.sudo().with_context(lpm3_workflow_write=True).write({'th_state_id': self._get_default_state('g2')})
        return True



class ThProductManufacturing(models.Model):
    _inherit = 'th.product.manufacturing'

    def get_formview_id(self, access_uid=None):
        program_type = self.env.context.get('warehouse_request_program_type')
        if program_type == 'long':
            return self.env.ref('th_lpm3.th_lpm3_product_manufacturing_form_view_readonly').id
        elif program_type == 'short':
            return self.env.ref('th_lpm3.th_lpm3_course_form_view_readonly').id
        return super().get_formview_id(access_uid=access_uid)
