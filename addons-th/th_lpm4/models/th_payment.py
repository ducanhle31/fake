# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class ThLpm4Payment(models.Model):
    _name = 'th.lpm4.payment'
    _description = 'Phiếu đề xuất thanh toán Giảng viên Dài hạn'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _rec_name = 'name'

    name = fields.Char(string='Mã phiếu đề xuất', required=True, copy=False, readonly=True, default='Mới', index=True)
    
    # Liên kết Hợp đồng & Dự án
    contract_id = fields.Many2one('th.lpm4.contract', string='Hợp đồng liên kết', required=True, ondelete='restrict', index=True, tracking=True)
    project_id = fields.Many2one('th.lpm4.project', string='Dự án', related='contract_id.project_id', store=True, readonly=True)
    opportunity_id = fields.Many2one('th.lpm3.long.opportunity', string='Cơ hội LPM3', related='contract_id.opportunity_id', store=True, readonly=True)
    
    # Thông tin môn học (Đồng bộ từ Hợp đồng Dài hạn)
    th_contract_code = fields.Char(related='contract_id.th_contract_code', string='Mã hợp đồng', store=True, readonly=True)
    th_aum_code = fields.Char(related='contract_id.th_aum_code', string='Mã HL AUM', store=True, readonly=True)
    th_units_used_id = fields.Many2one(related='contract_id.th_units_used_id', string='Đơn vị sử dụng (Trường)', store=True, readonly=True)
    th_category = fields.Selection(related='contract_id.th_category', string='Loại', readonly=True)
    th_subject_group = fields.Char(related='contract_id.th_subject_group', string='Nhóm môn', readonly=True)
    th_major_ids = fields.Many2many(related='contract_id.th_major_ids', string='Ngành học', readonly=True)
    th_subject_code = fields.Char(related='contract_id.th_subject_code', string='Mã học phần', store=True, readonly=True)
    th_subject_name = fields.Char(related='contract_id.th_subject_name', string='Tên học phần', store=True, readonly=True)
    th_subject_full_name = fields.Char(related='contract_id.th_subject_full_name', string='Tên học phần đầy đủ', readonly=True)
    th_number_of_credits = fields.Integer(related='contract_id.th_number_of_credits', string='Số tín chỉ', readonly=True)
    th_production_status = fields.Selection(related='contract_id.th_production_status', string='Tình trạng sản xuất', readonly=True)
    th_approval_decision_number = fields.Char(
        string='Số quyết định phê duyệt',
        compute='_compute_approval_info',
        store=True,
        readonly=False,
        tracking=True,
        help='Số quyết định phê duyệt đồng bộ từ LPM2 hoặc tự điền tay'
    )
    th_material_approval_date = fields.Date(
        string='Ngày phê duyệt học liệu',
        tracking=True,
        help='Ngày phê duyệt học liệu tự điền tay'
    )

    # Nhân sự phụ trách
    th_primary_assignee_id = fields.Many2one(
        'res.users', string='Người phụ trách 01 gốc (LPM3)', readonly=True, copy=False, index=True,
        help='Lưu nhân sự phụ trách 01 gốc được chuyển từ Cơ hội LPM3 sang.'
    )
    th_assignee_1_ids = fields.Many2many(
        'res.users', 'th_lpm4_payment_assignee_1_rel', 'payment_id', 'user_id',
        string='Người phụ trách 01', tracking=True,
        domain=lambda self: self._get_lpm4_assignee_1_domain(),
        help='Nhân sự HL phụ trách chính (nhân viên học liệu và kế toán)'
    )
    th_assignee_2_id = fields.Many2one(
        'res.users', string='Người phụ trách 02', tracking=True,
        domain=lambda self: self._get_lpm4_assignee_2_domain(),
        help='Nhân sự HL phụ trách phụ'
    )
    th_manager_id = fields.Many2one(
        'res.users', string='Người quản lý', readonly=True, copy=False, tracking=True,
        domain=lambda self: self._get_lpm4_manager_domain(),
        help='Quản lý nhóm/trung tâm phụ trách (đồng bộ từ LPM3, chỉ xem)'
    )

    # Tài chính & Phương thức thanh toán
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', default=lambda self: self.env.company.currency_id)
    th_payment_method = fields.Selection([
        ('bank', 'Chuyển khoản'),
        ('cash', 'Tiền mặt')
    ], string='Hình thức thanh toán', default='bank', required=True, tracking=True)
    
    th_payment_line_ids = fields.One2many('th.lpm4.payment.line', 'payment_id', string='Danh sách Giảng viên thanh toán', readonly=True)
    th_sub_lecturer_ids = fields.Many2many(
        'th.lpm3.lecturer',
        related='contract_id.th_sub_lecturer_ids',
        string='Giảng viên phụ',
        readonly=True,
        help='Danh sách Giảng viên phụ được đồng bộ từ Hợp đồng liên kết, chỉ hiển thị tham khảo.'
    )
    th_total_contract_value = fields.Monetary(
        string='Tổng giá trị Hợp đồng', currency_field='currency_id',
        compute='_compute_totals', store=True, tracking=True
    )
    th_total_contract_limit = fields.Monetary(
        string='Tổng hạn mức Hợp đồng', currency_field='currency_id',
        compute='_compute_totals', store=True, tracking=True
    )
    th_total_pit_deduction = fields.Monetary(
        string='Tổng Thuế TNCN khấu trừ (10%)', currency_field='currency_id',
        compute='_compute_totals', store=True, tracking=True
    )
    th_total_payment = fields.Monetary(
        string='Tổng thanh toán thực nhận', currency_field='currency_id',
        compute='_compute_totals', store=True, tracking=True
    )
    th_note = fields.Text(string='Ghi chú', tracking=True)
    th_reject_reason = fields.Text(string='Lý do không duyệt / Hủy đề xuất', tracking=True)

    # Quản lý Level & Trạng thái Level (th_program_type = 'payment_long')
    th_level_id = fields.Many2one(
        'th.lpm4.level', string='Level Thanh toán',
        domain="[('th_program_type', '=', 'payment_long')]",
        default=lambda self: self._default_level(),
        group_expand='_read_group_th_level',
        required=True, tracking=True, index=True
    )
    th_level_code = fields.Char(related='th_level_id.th_code', string='Mã Level', store=True, index=True)
    th_is_level_clickable = fields.Boolean(
        related='th_level_id.th_is_clickable',
        string='Level cho phép chuyển trực tiếp',
        readonly=True
    )
    th_level_state_id = fields.Many2one(
        'th.lpm4.level.state', string='Trạng thái Level',
        domain="[('th_level_id', '=', th_level_id)]",
        tracking=True, index=True
    )
    th_level_sub_state = fields.Char(related='th_level_state_id.name', string='Trạng thái chi tiết', store=True)
    th_level_date = fields.Datetime(string='Ngày lên level', default=fields.Datetime.now, readonly=True)
    th_level_history_ids = fields.One2many('th.lpm4.level.history', 'th_payment_id', string='Lịch sử Level', readonly=True)

    # Phê duyệt tuần tự 4 cấp tại TT04 (Cấp 1 & 2: Quản lý -> Cấp 3 & 4: Quản lý + Xem tất cả)
    th_approver_1_id = fields.Many2one(
        'res.users', string='Người phê duyệt Lần 1 (QL Nhóm HL)',
        domain=lambda self: self._get_approver_l1_l2_domain(), tracking=True
    )
    th_approver_2_id = fields.Many2one(
        'res.users', string='Người phê duyệt Lần 2 (QL Nhóm KT)',
        domain=lambda self: self._get_approver_l1_l2_domain(), tracking=True
    )
    th_approver_3_id = fields.Many2one(
        'res.users', string='Người phê duyệt Lần 3 (QL Trung tâm HL)',
        domain=lambda self: self._get_approver_l3_l4_domain(), tracking=True
    )
    th_approver_4_id = fields.Many2one(
        'res.users', string='Người phê duyệt Lần 4 (QL Trung tâm KT)',
        domain=lambda self: self._get_approver_l3_l4_domain(), tracking=True
    )

    th_approval_1_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L1', default='pending', tracking=True)
    th_approval_2_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L2', default='pending', tracking=True)
    th_approval_3_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L3', default='pending', tracking=True)
    th_approval_4_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L4', default='pending', tracking=True)

    th_approval_1_date = fields.Datetime(string='Thời gian duyệt L1', readonly=True)
    th_approval_2_date = fields.Datetime(string='Thời gian duyệt L2', readonly=True)
    th_approval_3_date = fields.Datetime(string='Thời gian duyệt L3', readonly=True)
    th_approval_4_date = fields.Datetime(string='Thời gian duyệt L4', readonly=True)

    # Quyền phê duyệt động per-user
    th_allow_approve_level_1 = fields.Boolean(compute='_compute_approval_rights', string='Có quyền duyệt L1')
    th_allow_approve_level_2 = fields.Boolean(compute='_compute_approval_rights', string='Có quyền duyệt L2')
    th_allow_approve_level_3 = fields.Boolean(compute='_compute_approval_rights', string='Có quyền duyệt L3')
    th_allow_approve_level_4 = fields.Boolean(compute='_compute_approval_rights', string='Có quyền duyệt L4')
    th_allow_reject_approval = fields.Boolean(compute='_compute_approval_rights', string='Có quyền từ chối duyệt')

    # Domain helpers
    def _get_lpm4_assignee_1_domain(self):
        """Lọc danh sách Chuyên viên phụ trách chính (Nhân viên 01), loại trừ Quản lý/Admin và người tích Xem tất cả"""
        group_emp01 = self.env.ref('th_lpm4.group_lpm4_employee_01', raise_if_not_found=False)
        group_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        group_view_all = self.env.ref('th_lpm4.group_lpm4_view_all', raise_if_not_found=False)
        domain = [('share', '=', False)]
        if group_emp01:
            domain.append(('groups_id', 'in', [group_emp01.id]))
        excluded_ids = [g.id for g in [group_mgr, group_view_all] if g]
        if excluded_ids:
            domain.append(('groups_id', 'not in', excluded_ids))
        return domain

    def _get_lpm4_assignee_2_domain(self):
        """Lọc danh sách Chuyên viên phụ trách phụ (Nhân viên 02), loại trừ Nhân viên 01/Quản lý/Admin"""
        group_emp02 = self.env.ref('th_lpm4.group_lpm4_employee_02', raise_if_not_found=False)
        group_emp01 = self.env.ref('th_lpm4.group_lpm4_employee_01', raise_if_not_found=False)
        domain = [('share', '=', False)]
        if group_emp02:
            domain.append(('groups_id', 'in', [group_emp02.id]))
        if group_emp01:
            domain.append(('groups_id', 'not in', [group_emp01.id]))
        return domain

    def _get_lpm4_user_domain(self):
        """Lọc danh sách nhân sự được phân quyền trong LPM4 (tương thích ngược)"""
        return self._get_lpm4_assignee_1_domain()

    def _get_lpm4_manager_domain(self):
        """Lọc danh sách Quản lý trong LPM4 (Quản lý, Admin)"""
        group = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        if group:
            return [('groups_id', 'in', [group.id]), ('share', '=', False)]
        return [('share', '=', False)]

    def _get_approver_l1_l2_domain(self):
        group = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        if group:
            return [('groups_id', 'in', [group.id]), ('share', '=', False)]
        return [('share', '=', False)]

    def _get_approver_l3_l4_domain(self):
        g_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        g_view_all = self.env.ref('th_lpm4.group_lpm4_view_all', raise_if_not_found=False)
        g_admin = self.env.ref('th_lpm4.group_lpm4_admin', raise_if_not_found=False)
        if g_mgr and g_view_all and g_admin:
            return [
                '&', ('share', '=', False),
                '|',
                '&', ('groups_id', 'in', [g_mgr.id]), ('groups_id', 'in', [g_view_all.id]),
                ('groups_id', 'in', [g_admin.id])
            ]
        return [('share', '=', False)]

    def _get_effective_lpm_role(self, user, module_key):
        if not user:
            return False, ''
        u = user.sudo()
        if module_key == 'lpm4':
            if u.has_group('th_lpm4.group_lpm4_admin'):
                return 'admin', _('Admin')
            if u.has_group('th_lpm4.group_lpm4_manager'):
                return 'manager', _('Quản lý')
            if u.has_group('th_lpm4.group_lpm4_employee_01'):
                return 'employee_01', _('Nhân viên')
            if u.has_group('th_lpm4.group_lpm4_employee_02'):
                return 'employee_02', _('Chỉ xem')
            return False, _('Chưa được phân quyền')

        prefix = f'th_{module_key}.group_{module_key}'
        if u.has_group(f'{prefix}_admin'):
            return 'admin', _('Admin')
        if u.has_group(f'{prefix}_center_manager'):
            return 'manager', _('Quản lý trung tâm')
        if u.has_group(f'{prefix}_team_manager'):
            return 'manager', _('Quản lý nhóm')
        if u.has_group(f'{prefix}_employee_01'):
            return 'employee_01', _('Nhân viên 01')
        if u.has_group(f'{prefix}_employee_02'):
            return 'employee_02', _('Nhân viên 02 (Chỉ xem)')
        return False, _('Chưa được phân quyền')

    @api.constrains('th_assignee_1_ids', 'th_primary_assignee_id')
    def _check_primary_assignee_in_assignees(self):
        for rec in self:
            if rec.th_primary_assignee_id and rec.th_primary_assignee_id not in rec.th_assignee_1_ids:
                raise ValidationError(_(
                    'Không được phép xóa Người phụ trách 01 gốc (%s) khỏi danh sách Người phụ trách!'
                ) % (rec.th_primary_assignee_id.name or ''))

    @api.constrains('th_assignee_1_ids', 'th_assignee_2_id', 'th_manager_id')
    def _check_personnel_roles_consistency(self):
        for rec in self:
            for user in rec.th_assignee_1_ids:
                r3_code, r3_label = rec._get_effective_lpm_role(user, 'lpm3')
                r4_code, r4_label = rec._get_effective_lpm_role(user, 'lpm4')
                if not r4_code:
                    raise ValidationError(_('Người phụ trách 01 (%s) chưa được phân quyền tại phân hệ LPM4.') % (user.name or ''))
                if r3_code and r3_code != r4_code:
                    raise ValidationError(_('Không đồng nhất phân quyền: Người phụ trách 01 (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4.') % (user.name or '', r3_label, r4_label))
                if r4_code != 'employee_01':
                    raise ValidationError(_('Sai vai trò phân công: Người phụ trách 01 (%s) đang có quyền "%s". Vị trí Người phụ trách 01 bắt buộc phải là "Nhân viên 01".') % (user.name or '', r4_label))

            if rec.th_manager_id:
                m3_code, m3_label = rec._get_effective_lpm_role(rec.th_manager_id, 'lpm3')
                m4_code, m4_label = rec._get_effective_lpm_role(rec.th_manager_id, 'lpm4')
                if not m4_code:
                    raise ValidationError(_('Người quản lý (%s) chưa được phân quyền tại phân hệ LPM4.') % (rec.th_manager_id.name or ''))
                if m3_code and m3_code != m4_code:
                    raise ValidationError(_('Không đồng nhất phân quyền: Người quản lý (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4.') % (rec.th_manager_id.name or '', m3_label, m4_label))
                if m4_code not in ('manager', 'team_manager', 'center_manager', 'admin'):
                    raise ValidationError(_('Sai vai trò phân công: Người quản lý (%s) đang có quyền "%s", không có quyền Quản lý tại LPM4.') % (rec.th_manager_id.name or '', m4_label))

            if rec.th_assignee_2_id:
                s3_code, s3_label = rec._get_effective_lpm_role(rec.th_assignee_2_id, 'lpm3')
                s4_code, s4_label = rec._get_effective_lpm_role(rec.th_assignee_2_id, 'lpm4')
                if not s4_code:
                    raise ValidationError(_('Người phụ trách 02 (%s) chưa được phân quyền tại phân hệ LPM4.') % (rec.th_assignee_2_id.name or ''))
                if s3_code and s3_code != s4_code:
                    raise ValidationError(_('Không đồng nhất phân quyền: Người phụ trách 02 (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4.') % (rec.th_assignee_2_id.name or '', s3_label, s4_label))
                if s4_code != 'employee_02':
                    raise ValidationError(_('Sai vai trò phân công: Người phụ trách 02 (%s) đang có quyền "%s". Vị trí Người phụ trách 02 bắt buộc phải là "Nhân viên 02 (Chỉ xem)".') % (rec.th_assignee_2_id.name or '', s4_label))

    # Defaults & Computes
    @api.model
    def _default_level(self):
        return self.env['th.lpm4.level'].search([('th_code', '=', 'tt01'), ('th_program_type', '=', 'payment_long')], limit=1).id

    @api.depends('th_aum_code')
    def _compute_approval_info(self):
        for rec in self:
            if not rec.th_approval_decision_number:
                if rec.th_aum_code:
                    lpm2_course = self.env['th.course.lpm2'].search([('th_aum_code', '=', rec.th_aum_code)], limit=1)
                    if lpm2_course and lpm2_course.th_approval_decision_number:
                        rec.th_approval_decision_number = str(lpm2_course.th_approval_decision_number)
                    else:
                        rec.th_approval_decision_number = False
                else:
                    rec.th_approval_decision_number = False

    @api.depends('th_payment_line_ids.th_contract_value', 'th_payment_line_ids.th_contract_limit',
                 'th_payment_line_ids.th_pit_deduction', 'th_payment_line_ids.th_total_payment')
    def _compute_totals(self):
        for record in self:
            lines = record.th_payment_line_ids
            record.th_total_contract_value = sum(lines.mapped('th_contract_value'))
            record.th_total_contract_limit = sum(lines.mapped('th_contract_limit'))
            record.th_total_pit_deduction = sum(lines.mapped('th_pit_deduction'))
            record.th_total_payment = sum(lines.mapped('th_total_payment'))

    @api.model
    def _read_group_th_level(self, levels, domain, order):
        return self.env['th.lpm4.level'].search([('th_program_type', '=', 'payment_long')], order='th_sequence')

    @api.depends('th_level_code', 'th_approval_1_state', 'th_approval_2_state', 
                 'th_approval_3_state', 'th_approval_4_state',
                 'th_approver_1_id', 'th_approver_2_id', 'th_approver_3_id', 'th_approver_4_id')
    def _compute_approval_rights(self):
        current_user = self.env.user
        is_admin = self.env.is_admin() or current_user.has_group('th_lpm4.group_lpm4_admin')
        for rec in self:
            c1 = c2 = c3 = c4 = can_reject = False
            if rec.th_level_code == 'tt04':
                # Cấp 1: Khi L1 chưa duyệt
                if rec.th_approval_1_state != 'approved':
                    if is_admin or (rec.th_approver_1_id and current_user == rec.th_approver_1_id):
                        c1 = True
                        can_reject = True
                # Cấp 2: Khi L1 ĐÃ DUYỆT, L2 chưa duyệt
                elif rec.th_approval_2_state != 'approved':
                    if is_admin or (rec.th_approver_2_id and current_user == rec.th_approver_2_id):
                        c2 = True
                        can_reject = True
                # Cấp 3: Khi L1 & L2 ĐÃ DUYỆT, L3 chưa duyệt
                elif rec.th_approval_3_state != 'approved':
                    if is_admin or (rec.th_approver_3_id and current_user == rec.th_approver_3_id):
                        c3 = True
                        can_reject = True
                # Cấp 4: Khi L1, L2, L3 ĐÃ DUYỆT, L4 chưa duyệt
                elif rec.th_approval_4_state != 'approved':
                    if is_admin or (rec.th_approver_4_id and current_user == rec.th_approver_4_id):
                        c4 = True
                        can_reject = True

            rec.th_allow_approve_level_1 = c1
            rec.th_allow_approve_level_2 = c2
            rec.th_allow_approve_level_3 = c3
            rec.th_allow_approve_level_4 = c4
            rec.th_allow_reject_approval = can_reject

    # Onchanges & Level helpers
    def _get_default_state_for_level(self, level_id):
        """Tìm trạng thái mặc định của Level dựa theo cấu hình th_default_state_id hoặc sequence đầu tiên"""
        if not level_id:
            return False
        level = self.env['th.lpm4.level'].browse(level_id)
        if level.th_default_state_id:
            return level.th_default_state_id.id
        st = self.env['th.lpm4.level.state'].search([
            ('th_level_id', '=', level.id)
        ], order='sequence, id', limit=1)
        return st.id if st else False

    @api.onchange('th_level_state_id')
    def _onchange_th_level_state_id(self):
        """Giữ nguyên trạng thái người dùng vừa chọn trên giao diện trước khi bấm Lưu để write() ghi nhận đủ 2 bước lịch sử (Trạng thái đạt ĐK -> Tự động chuyển Level mới)"""
        return

    @api.onchange('th_level_id')
    def _onchange_th_level_id(self):
        """Khi đổi Level trên giao diện, tự động reset Trạng thái Level (th_level_state_id) sang trạng thái hợp lệ của Level mới"""
        if self.th_level_id:
            if not self.th_level_state_id or self.th_level_state_id.th_level_id != self.th_level_id:
                self.th_level_state_id = self._get_default_state_for_level(self.th_level_id.id)
            if self.th_level_id.th_code in ('tt00', 'tt01', 'tt02a', 'tt03'):
                self.th_reject_reason = False

    def _sync_to_contract_hd09a(self):
        """Khi Phiếu thanh toán hoàn tất TT08, tự động kích hoạt Hợp đồng Dài hạn liên kết sang Level HĐ09A (BR-01 & BR-05 & TC-04.1)"""
        for rec in self:
            if not rec.contract_id:
                continue
            contract = rec.contract_id
            # Chỉ chuyển nếu HĐ chưa lên HĐ09A hoặc các level thanh lý/chứng từ sau đó
            if contract.th_level_code in ['hd09a', 'hd09b', 'hd10']:
                continue

            note = _('Tự động kích hoạt sang HĐ09A từ Phiếu thanh toán %s đạt TT08 (Hoàn tất thanh toán)') % rec.name
            contract._set_level_by_code('hd09a', 'Hoàn thành TT, chờ BBNTTL', note)

            # Ghi nhận vào Chatter
            msg = _('Hợp đồng đã được tự động chuyển sang Level <b>HĐ09A: Hoàn tất BBNTTL</b> (Trạng thái: <i>Hoàn thành TT, chờ BBNTTL</i>) sau khi Phiếu thanh toán <b>%s</b> hoàn tất giải ngân tại TT08.') % rec.name
            contract.message_post(body=msg, subtype_xmlid='mail.mt_note')
            rec.message_post(body=_('Đã tự động đồng bộ kích hoạt Hợp đồng liên kết <b>%s</b> sang Level <b>HĐ09A: Hoàn tất BBNTTL</b>.') % contract.name, subtype_xmlid='mail.mt_note')

    def _set_level_by_code(self, level_code, state_name=None, note=None):
        self.ensure_one()
        level = self.env['th.lpm4.level'].search([
            ('th_code', '=', level_code),
            ('th_program_type', '=', 'payment_long')
        ], limit=1)
        if not level:
            return False

        vals = {'th_level_id': level.id, 'th_level_date': fields.Datetime.now()}
        if state_name:
            state = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', level.id),
                ('name', '=ilike', state_name)
            ], limit=1)
            if state:
                vals['th_level_state_id'] = state.id
        elif level.th_default_state_id:
            vals['th_level_state_id'] = level.th_default_state_id.id
        else:
            first_state = self.env['th.lpm4.level.state'].search([('th_level_id', '=', level.id)], order='sequence, id', limit=1)
            if first_state:
                vals['th_level_state_id'] = first_state.id

        res = self.with_context(force_level_change=True, level_change_note=note).write(vals)
        return res

    def _set_state_by_name(self, state_name, note=None):
        self.ensure_one()
        if not self.th_level_id:
            return False
        state = self.env['th.lpm4.level.state'].search([
            ('th_level_id', '=', self.th_level_id.id),
            ('name', '=ilike', state_name)
        ], limit=1)
        if state:
            self.with_context(level_change_note=note).write({'th_level_state_id': state.id})
            return True
        return False

    # Navigation actions
    def action_view_contract(self):
        self.ensure_one()
        if not self.contract_id:
            return False
        return {
            'name': _('Hợp đồng Giảng viên: %s') % self.contract_id.display_name,
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract',
            'view_mode': 'form',
            'res_id': self.contract_id.id,
            'target': 'current',
        }

    @api.onchange('contract_id')
    def _onchange_contract_id_sync_lines(self):
        if self.contract_id:
            lines_cmds = [(5, 0, 0)]
            for cline in self.contract_id.th_contract_line_ids:
                lines_cmds.append((0, 0, {
                    'th_contract_line_id': cline.id,
                    'th_lecturer_id': cline.th_lecturer_id.id,
                    'th_bank_id': cline.th_bank_id.id if cline.th_bank_id else False,
                    'th_contract_value': cline.th_contract_value,
                    'th_contract_limit': cline.th_contract_limit,
                    'th_pit_deduction': cline.th_pit_deduction,
                    'th_total_payment': cline.th_total_payment,
                    'th_note': cline.th_note,
                }))
            self.th_payment_line_ids = lines_cmds

    # CRUD Overrides
    @api.model
    def create(self, vals):
        if vals.get('name', 'Mới') == 'Mới':
            seq_code = 'th.lpm4.payment'
            vals['name'] = self.env['ir.sequence'].next_by_code(seq_code) or f"TT-DH-{fields.Date.today().strftime('%Y%m')}-0001"

        # Tự động kế thừa Người phụ trách 01 gốc, Người quản lý và Danh sách Giảng viên từ Hợp đồng
        if vals.get('contract_id'):
            contract = self.env['th.lpm4.contract'].browse(vals['contract_id'])
            if not vals.get('th_primary_assignee_id') and contract.th_primary_assignee_id:
                vals['th_primary_assignee_id'] = contract.th_primary_assignee_id.id
            if not vals.get('th_manager_id') and contract.th_manager_id:
                vals['th_manager_id'] = contract.th_manager_id.id
            if not vals.get('th_payment_line_ids') and contract.th_contract_line_ids:
                vals['th_payment_line_ids'] = [
                    (0, 0, {
                        'th_contract_line_id': cline.id,
                        'th_lecturer_id': cline.th_lecturer_id.id,
                        'th_bank_id': cline.th_bank_id.id if cline.th_bank_id else False,
                        'th_contract_value': cline.th_contract_value,
                        'th_contract_limit': cline.th_contract_limit,
                        'th_pit_deduction': cline.th_pit_deduction,
                        'th_total_payment': cline.th_total_payment,
                        'th_note': cline.th_note,
                    })
                    for cline in contract.th_contract_line_ids
                ]

        # Đảm bảo Người phụ trách 01 gốc luôn có mặt trong danh sách Người phụ trách 01
        primary_id = vals.get('th_primary_assignee_id')
        if not primary_id and not vals.get('th_assignee_1_ids'):
            r4_code, _r4_label = self._get_effective_lpm_role(self.env.user, 'lpm4')
            if r4_code == 'employee_01':
                vals['th_assignee_1_ids'] = [(4, self.env.user.id)]
        if primary_id:
            assignee_cmds = vals.get('th_assignee_1_ids')
            if not assignee_cmds:
                vals['th_assignee_1_ids'] = [(4, primary_id)]
            else:
                has_primary = False
                for cmd in assignee_cmds:
                    if cmd[0] == 6 and primary_id in cmd[2]:
                        has_primary = True
                        break
                    elif cmd[0] == 4 and cmd[1] == primary_id:
                        has_primary = True
                        break
                if not has_primary:
                    cmd_6 = next((cmd for cmd in assignee_cmds if cmd[0] == 6), None)
                    if cmd_6:
                        cmd_6[2].append(primary_id)
                    else:
                        vals['th_assignee_1_ids'].append((4, primary_id))

        record = super(ThLpm4Payment, self.with_context(th_initial_creation=True, th_sync_from_contract=True)).create(vals)
        if record.contract_id and record.contract_id.th_contract_line_ids:
            record.contract_id._sync_lines_to_payments()

        if record.th_level_id and not record.th_level_state_id:
            default_state = record.th_level_id.th_default_state_id
            if not default_state:
                default_state = self.env['th.lpm4.level.state'].search([('th_level_id', '=', record.th_level_id.id)], order='sequence, id', limit=1)
            if default_state:
                record.th_level_state_id = default_state.id

        self.env['th.lpm4.level.history'].sudo().create({
            'th_payment_id': record.id,
            'th_new_level': record.th_level_id.th_name if record.th_level_id else '',
            'th_new_state': record.th_level_state_id.name if record.th_level_state_id else '',
            'th_note': _('Khởi tạo phiếu đề xuất thanh toán Giảng viên Dài hạn'),
        })

        if record.th_level_code == 'tt08':
            record._sync_to_contract_hd09a()

        return record

    def write(self, vals):
        for rec in self:
            vals_copy = dict(vals)
            if 'th_manager_id' in vals_copy and not self.env.context.get('th_initial_creation'):
                new_mgr_id = vals_copy.get('th_manager_id') or False
                if new_mgr_id != rec.th_manager_id.id:
                    raise ValidationError(_('Trường "Người quản lý" chỉ được phép xem, không được phép sửa hoặc thay đổi tại LPM4!'))

            if (
                'th_payment_line_ids' in vals_copy
                and not self.env.context.get('th_initial_creation')
                and not self.env.context.get('th_sync_from_contract')
                and not self.env.context.get('install_mode')
            ):
                raise ValidationError(_(
                    'Danh sách Giảng viên & Tài chính trên Phiếu thanh toán chỉ được phép xem (đồng bộ 100% từ Hợp đồng). '
                    'Mọi chỉnh sửa thông tin giảng viên và số tiền vui lòng thực hiện bên Hợp đồng liên kết!'
                ))

            # 0. Tự động chuyển Level theo cấu hình trên Trạng thái Level (Dynamic Transition)
            qualifying_state = False
            if 'th_level_state_id' in vals_copy and vals_copy['th_level_state_id'] and 'th_level_id' not in vals_copy:
                st_obj = self.env['th.lpm4.level.state'].browse(vals_copy['th_level_state_id'])
                if st_obj and st_obj.th_target_level_id:
                    qualifying_state = st_obj
                    vals_copy['th_level_id'] = st_obj.th_target_level_id.id
                    if st_obj.th_target_state_id:
                        vals_copy['th_level_state_id'] = st_obj.th_target_state_id.id
                    else:
                        vals_copy['th_level_state_id'] = rec._get_default_state_for_level(st_obj.th_target_level_id.id)

                    # Đồng bộ lý do nếu chuyển sang Level hủy/dừng (TT02B)
                    if st_obj.th_target_level_id.th_code == 'tt02b':
                        reason = vals_copy.get('th_reject_reason') or rec.th_reject_reason or _('Đối soát dữ liệu không đạt')
                        vals_copy['th_reject_reason'] = reason

            # 1. Kiểm tra khi đổi Level trực tiếp (trên statusbar)
            if 'th_level_id' in vals_copy:
                target_level_id = vals_copy['th_level_id']
                level_changed = (target_level_id != rec.th_level_id.id)
                if level_changed:
                    # Ràng buộc cấu hình động:
                    # - TT00 đến TT03: được phép chuyển tay trực tiếp trên thanh Level (th_is_clickable == True)
                    # - Từ TT04 trở đi: KHÔNG được chuyển tay trên thanh Level (th_is_clickable == False), phải dựa vào Trạng thái Level
                    target_lvl = self.env['th.lpm4.level'].browse(target_level_id)
                    is_current_not_clickable = bool(rec.th_level_id and not rec.th_level_id.th_is_clickable)
                    is_target_not_clickable = bool(target_lvl and not target_lvl.th_is_clickable)

                    st_id = vals_copy.get('th_level_state_id')
                    st_obj = self.env['th.lpm4.level.state'].browse(st_id) if st_id else False
                    transition_states = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', rec.th_level_id.id),
                        ('th_target_level_id', '=', target_level_id)
                    ]) if rec.th_level_id else self.env['th.lpm4.level.state']

                    if (is_current_not_clickable or is_target_not_clickable) and not self.env.context.get('force_level_change'):
                        is_dynamic_transition = bool(
                            (st_obj and st_obj.th_level_id.id == rec.th_level_id.id and st_obj.th_target_level_id.id == target_level_id)
                            or
                            (transition_states and st_obj and st_obj.th_level_id.id == target_level_id)
                            or
                            (rec.th_level_state_id and rec.th_level_state_id.th_target_level_id.id == target_level_id)
                        )
                        if not is_dynamic_transition:
                            raise ValidationError(_(
                                'Từ Level TT04 trở đi (hoặc Level hiện tại %s) được cấu hình không cho phép chuyển tay trực tiếp trên thanh Level. '
                                'Việc chuyển Level phải dựa vào việc cập nhật Trạng thái Level theo quy trình.'
                            ) % (rec.th_level_id.th_name or (target_lvl.th_name if target_lvl else '')))

                    if not qualifying_state and transition_states and not self.env.context.get('force_level_change'):
                        if st_obj and st_obj.th_level_id.id == rec.th_level_id.id and st_obj.th_target_level_id.id == target_level_id:
                            qualifying_state = st_obj
                        elif st_obj and st_obj.th_level_id.id == target_level_id:
                            matched_tr = transition_states.filtered(lambda s: s.th_target_state_id.id == st_obj.id)
                            qualifying_state = matched_tr[0] if matched_tr else (transition_states[0] if is_current_not_clickable else False)

                    # Đảm bảo state thuộc level mới
                    st_id = vals_copy.get('th_level_state_id', rec.th_level_state_id.id if rec.th_level_state_id else False)
                    st_obj = self.env['th.lpm4.level.state'].browse(st_id) if st_id else False
                    if not st_obj or st_obj.th_level_id.id != target_level_id:
                        vals_copy['th_level_state_id'] = rec._get_default_state_for_level(target_level_id)

                    if target_lvl and target_lvl.th_code == 'tt02b':
                        vals_copy['th_reject_reason'] = vals_copy.get('th_reject_reason') or rec.th_reject_reason or _('Hủy đề xuất thanh toán (TT02B)')
                    elif target_lvl and target_lvl.th_code in ('tt00', 'tt01', 'tt02a', 'tt03', 'tt05', 'tt06', 'tt07', 'tt08') and 'th_reject_reason' not in vals:
                        vals_copy['th_reject_reason'] = False

                    vals_copy['th_level_date'] = fields.Datetime.now()

            old_lvl_name = rec.th_level_id.th_name if rec.th_level_id else ''
            old_st_name = rec.th_level_state_id.name if rec.th_level_state_id else ''
            old_st_id = rec.th_level_state_id.id if rec.th_level_state_id else False

            super(ThLpm4Payment, rec).write(vals_copy)

            if 'contract_id' in vals_copy and rec.contract_id:
                rec.contract_id._sync_lines_to_payments()

            # Ghi log lịch sử sau khi ghi dữ liệu
            if 'th_level_id' in vals_copy or 'th_level_state_id' in vals_copy:
                cur_lvl_name = rec.th_level_id.th_name if rec.th_level_id else ''
                cur_st_name = rec.th_level_state_id.name if rec.th_level_state_id else ''
                if (old_lvl_name != cur_lvl_name) and qualifying_state:
                    # Bước 1: Ghi nhận từ (Level cũ - Trạng thái cũ) -> (Level cũ - Trạng thái đạt điều kiện lên Level)
                    if old_st_id != qualifying_state.id:
                        step1_note = self.env.context.get('level_change_note') or (
                            _('Cập nhật trạng thái: %s (Đạt điều kiện chuyển sang %s)') % (qualifying_state.name, cur_lvl_name)
                        )
                        self.env['th.lpm4.level.history'].sudo().create({
                            'th_payment_id': rec.id,
                            'th_user_id': self.env.user.id,
                            'th_date': fields.Datetime.now(),
                            'th_old_level': old_lvl_name,
                            'th_new_level': old_lvl_name,
                            'th_old_state': old_st_name,
                            'th_new_state': qualifying_state.name,
                            'th_note': step1_note,
                        })
                    # Bước 2: Ghi nhận tự động chuyển từ (Level cũ - Trạng thái đạt điều kiện) -> (Level mới - Trạng thái mới)
                    step2_note = _('Tự động chuyển sang %s (Trạng thái: %s)') % (cur_lvl_name, cur_st_name)
                    if rec.th_level_code == 'tt02b':
                        step2_note += _(' - Lý do: %s') % (rec.th_reject_reason or '')
                    self.env['th.lpm4.level.history'].sudo().create({
                        'th_payment_id': rec.id,
                        'th_user_id': self.env.user.id,
                        'th_date': fields.Datetime.now(),
                        'th_old_level': old_lvl_name,
                        'th_new_level': cur_lvl_name,
                        'th_old_state': qualifying_state.name,
                        'th_new_state': cur_st_name,
                        'th_note': step2_note,
                    })
                elif (old_lvl_name != cur_lvl_name) or (old_st_name != cur_st_name):
                    note = self.env.context.get('level_change_note')
                    if not note:
                        if old_lvl_name != cur_lvl_name:
                            note = _('Chuyển sang %s (Trạng thái: %s)') % (cur_lvl_name, cur_st_name)
                            if rec.th_level_code == 'tt02b':
                                note += _(' - Lý do: %s') % (rec.th_reject_reason or '')
                        else:
                            note = _('Cập nhật trạng thái: %s') % cur_st_name
                    self.env['th.lpm4.level.history'].sudo().create({
                        'th_payment_id': rec.id,
                        'th_user_id': self.env.user.id,
                        'th_date': fields.Datetime.now(),
                        'th_old_level': old_lvl_name,
                        'th_new_level': cur_lvl_name,
                        'th_old_state': old_st_name,
                        'th_new_state': cur_st_name,
                        'th_note': note,
                    })

            # Kích hoạt tự động đồng bộ sang Hợp đồng HĐ09A khi đạt TT08
            if rec.th_level_code == 'tt08':
                rec._sync_to_contract_hd09a()

        return True

    # Business Actions (TT03 -> TT08)
    def action_submit_approval(self):
        """Mở wizard trình duyệt 4 cấp tại TT03"""
        self.ensure_one()
        view_id = self.env.ref('th_lpm4.view_th_lpm4_payment_approval_wizard_form', raise_if_not_found=False)
        return {
            'name': _('Trình phê duyệt Đề xuất Thanh toán 4 cấp'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.payment.approval.wizard',
            'view_mode': 'form',
            'view_id': view_id.id if view_id else False,
            'views': [(view_id.id if view_id else False, 'form')],
            'target': 'new',
            'context': {
                'default_payment_id': self.id,
                'default_th_action_type': 'submit_approval',
                'default_action_type': 'submit_approval',
                'default_th_approver_1_id': self.th_approver_1_id.id if self.th_approver_1_id else False,
                'default_th_approver_2_id': self.th_approver_2_id.id if self.th_approver_2_id else False,
                'default_th_approver_3_id': self.th_approver_3_id.id if self.th_approver_3_id else False,
                'default_th_approver_4_id': self.th_approver_4_id.id if self.th_approver_4_id else False,
                'default_approver_1_id': self.th_approver_1_id.id if self.th_approver_1_id else False,
                'default_approver_2_id': self.th_approver_2_id.id if self.th_approver_2_id else False,
                'default_approver_3_id': self.th_approver_3_id.id if self.th_approver_3_id else False,
                'default_approver_4_id': self.th_approver_4_id.id if self.th_approver_4_id else False,
            }
        }

    def action_approve_level_1(self):
        """Phê duyệt Lần 1: Quản lý nhóm Học liệu"""
        self.ensure_one()
        if self.th_level_code != 'tt04':
            raise ValidationError(_('Phiếu thanh toán phải ở Level TT04 để phê duyệt.'))
        if self.th_approval_1_state == 'approved':
            raise ValidationError(_('Phiếu thanh toán đã được phê duyệt lần 1 trước đó.'))

        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_1_id and self.env.user != self.th_approver_1_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 1 được gán (%s).') % self.th_approver_1_id.name)

        self.write({
            'th_approval_1_state': 'approved',
            'th_approval_1_date': fields.Datetime.now(),
            'th_reject_reason': False,
        })
        self._set_state_by_name('Phê duyệt lần 1', _('Phê duyệt lần 1 thành công (QL Nhóm HL)'))

    def action_approve_level_2(self):
        """Phê duyệt Lần 2: Quản lý nhóm Kế toán (VR-01: Chặn nếu chưa có L1)"""
        self.ensure_one()
        if self.th_level_code != 'tt04':
            raise ValidationError(_('Phiếu thanh toán phải ở Level TT04 để phê duyệt.'))
        if self.th_approval_1_state != 'approved':
            raise ValidationError(_('Vui lòng duyệt đúng theo thứ tự (Cần phê duyệt lần 1 trước).'))
        if self.th_approval_2_state == 'approved':
            raise ValidationError(_('Phiếu thanh toán đã được phê duyệt lần 2 trước đó.'))

        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_2_id and self.env.user != self.th_approver_2_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 2 được gán (%s).') % self.th_approver_2_id.name)

        self.write({
            'th_approval_2_state': 'approved',
            'th_approval_2_date': fields.Datetime.now(),
            'th_reject_reason': False,
        })
        self._set_state_by_name('Phê duyệt lần 2', _('Phê duyệt lần 2 thành công (QL Nhóm KT)'))

    def action_approve_level_3(self):
        """Phê duyệt Lần 3: Quản lý trung tâm Học liệu (VR-01: Chặn nếu chưa có L2)"""
        self.ensure_one()
        if self.th_level_code != 'tt04':
            raise ValidationError(_('Phiếu thanh toán phải ở Level TT04 để phê duyệt.'))
        if self.th_approval_2_state != 'approved':
            raise ValidationError(_('Vui lòng duyệt đúng theo thứ tự (Cần hoàn tất phê duyệt lần 2 trước).'))
        if self.th_approval_3_state == 'approved':
            raise ValidationError(_('Phiếu thanh toán đã được phê duyệt lần 3 trước đó.'))

        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_3_id and self.env.user != self.th_approver_3_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 3 được gán (%s).') % self.th_approver_3_id.name)

        self.write({
            'th_approval_3_state': 'approved',
            'th_approval_3_date': fields.Datetime.now(),
            'th_reject_reason': False,
        })
        self._set_state_by_name('Phê duyệt lần 3', _('Phê duyệt lần 3 thành công (QL Trung tâm HL)'))

    def action_approve_level_4(self):
        """Phê duyệt Lần 4: Quản lý trung tâm Kế toán (VR-01: Chặn nếu chưa có L3) -> Hoàn tất & Chuyển TT05"""
        self.ensure_one()
        if self.th_level_code != 'tt04':
            raise ValidationError(_('Phiếu thanh toán phải ở Level TT04 để phê duyệt.'))
        if self.th_approval_3_state != 'approved':
            raise ValidationError(_('Vui lòng duyệt đúng theo thứ tự (Cần hoàn tất phê duyệt lần 3 trước).'))
        if self.th_approval_4_state == 'approved':
            raise ValidationError(_('Phiếu thanh toán đã được phê duyệt lần 4 trước đó.'))

        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_4_id and self.env.user != self.th_approver_4_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 4 được gán (%s).') % self.th_approver_4_id.name)

        self.write({
            'th_approval_4_state': 'approved',
            'th_approval_4_date': fields.Datetime.now(),
            'th_reject_reason': False,
        })
        self._set_state_by_name('Hoàn tất phê duyệt', _('Hoàn tất phê duyệt 4 cấp (QL Trung tâm KT)'))
        # Phòng hờ trường hợp trạng thái 'Hoàn tất phê duyệt' chưa cấu hình th_target_level_id
        if self.th_level_code != 'tt05':
            self._set_level_by_code('tt05', 'Đã liên hệ, GV chưa xác nhận', _('Hoàn tất phê duyệt 4 cấp -> Tự động chuyển sang Level TT05 (GV xác nhận dữ liệu TT)'))

    def action_reject_approval(self):
        """Mở wizard từ chối phê duyệt đề xuất thanh toán"""
        self.ensure_one()
        if self.th_level_code != 'tt04':
            raise ValidationError(_('Phiếu thanh toán phải ở Level TT04 để từ chối duyệt.'))
        view_id = self.env.ref('th_lpm4.view_th_lpm4_payment_approval_wizard_form', raise_if_not_found=False)
        return {
            'name': _('Từ chối phê duyệt đề xuất thanh toán'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.payment.approval.wizard',
            'view_mode': 'form',
            'view_id': view_id.id if view_id else False,
            'views': [(view_id.id if view_id else False, 'form')],
            'target': 'new',
            'context': {
                'default_payment_id': self.id,
                'default_th_action_type': 'reject_approval',
                'default_action_type': 'reject_approval',
            }
        }

    def action_tt05_confirm(self):
        """Tại TT05: Nhân sự HL xác nhận GV đã xác nhận thông tin TT -> Chuyển sang TT06 (Đang xử lý)"""
        self.ensure_one()
        if self.th_level_code != 'tt05':
            raise ValidationError(_('Thao tác này chỉ áp dụng tại Level TT05.'))
        res = self._set_state_by_name('Đã liên hệ, GV xác nhận', _('GV đã xác nhận thông tin TT'))
        if self.th_level_code != 'tt06':
            return self._set_level_by_code('tt06', 'Đang xử lý', _('GV đã xác nhận thông tin TT -> Chuyển Kế toán thực hiện chi tiền (TT06)'))
        return res

    def action_tt06_paid(self):
        """Tại TT06: Kế toán xác nhận đã chi tiền thanh toán -> Chuyển sang TT07 (Đã liên hệ, GV chưa xác nhận)"""
        self.ensure_one()
        if self.th_level_code != 'tt06':
            raise ValidationError(_('Thao tác này chỉ áp dụng tại Level TT06.'))
        res = self._set_state_by_name('Đã thanh toán', _('Kế toán đã thanh toán'))
        if self.th_level_code != 'tt07':
            return self._set_level_by_code('tt07', 'Đã liên hệ, GV chưa xác nhận', _('Kế toán đã đi lệnh thanh toán -> Chuyển sang TT07 (Chờ GV xác nhận nhận tiền)'))
        return res

    def action_tt07_confirm(self):
        """Tại TT07: Nhân sự HL xác nhận GV đã nhận được tiền -> Chuyển sang TT08 (Hoàn thành TT, chờ BBNTTL)"""
        self.ensure_one()
        if self.th_level_code != 'tt07':
            raise ValidationError(_('Thao tác này chỉ áp dụng tại Level TT07.'))
        res = self._set_state_by_name('Đã liên hệ, GV xác nhận', _('GV xác nhận đã nhận đủ tiền'))
        if self.th_level_code != 'tt08':
            return self._set_level_by_code('tt08', 'Hoàn thành TT, chờ BBNTTL', _('GV xác nhận đã nhận đủ tiền -> Hoàn tất thanh toán (TT08)'))
        return res

    def action_tt08_sync_contract(self):
        """Tại TT08: Kế toán chốt hoàn tất thanh toán và kích hoạt thủ tục thanh lý HĐ (HĐ09A)"""
        self.ensure_one()
        if self.th_level_code != 'tt08':
            raise ValidationError(_('Thao tác này chỉ áp dụng tại Level TT08.'))
        self._sync_to_contract_hd09a()
        if self.contract_id:
            return {
                'name': _('Hợp đồng liên kết'),
                'type': 'ir.actions.act_window',
                'res_model': 'th.lpm4.contract',
                'view_mode': 'form',
                'res_id': self.contract_id.id,
                'target': 'current',
            }
        return True


class ThLpm4PaymentLine(models.Model):
    _name = 'th.lpm4.payment.line'
    _description = 'Chi tiết Giảng viên thanh toán LPM4'
    _order = 'id'

    payment_id = fields.Many2one('th.lpm4.payment', string='Phiếu thanh toán', ondelete='cascade', index=True, required=True)
    th_contract_line_id = fields.Many2one('th.lpm4.contract.line', string='Dòng Giảng viên HĐ gốc', ondelete='set null')
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', default=lambda self: self.env.company.currency_id)

    # Thông tin Giảng viên từ Kho LPM3 (Đồng nhất 100% với ThLpm4ContractLine)
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True, index=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã khách hàng', readonly=True, store=True)
    th_lecturer_name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', readonly=True, store=True)
    th_birthday = fields.Date(related='th_lecturer_id.th_birthday', string='Ngày sinh', readonly=True)
    th_degree = fields.Char(related='th_lecturer_id.th_degree_1', string='Bằng cấp', readonly=True)
    th_title = fields.Char(related='th_lecturer_id.th_title', string='Chức danh', readonly=True)
    th_grade_code_id = fields.Many2one('th.lpm3.grade.code', related='th_lecturer_id.th_grade_code_id', string='Mã ngạch', readonly=True)
    th_grade_code = fields.Char(related='th_lecturer_id.th_grade_code_id.th_code', string='Mã ngạch', readonly=True)
    th_work_unit = fields.Char(related='th_lecturer_id.th_work_unit', string='Đơn vị công tác', readonly=True)
    th_phone = fields.Char(related='th_lecturer_id.th_phone_1', string='Số điện thoại', readonly=True)
    th_id_card = fields.Char(related='th_lecturer_id.th_number', string='Căn cước công dân', readonly=True)
    th_id_issue_date = fields.Date(related='th_lecturer_id.th_issue_date', string='Ngày cấp CCCD', readonly=True)
    th_id_issue_place = fields.Char(related='th_lecturer_id.th_issue_place', string='Nơi cấp CCCD', readonly=True)
    th_tax_code = fields.Char(related='th_lecturer_id.th_tax_code', string='Mã số thuế', readonly=True)
    th_email = fields.Char(related='th_lecturer_id.th_email', string='Email', readonly=True)
    th_country_id = fields.Many2one(related='th_lecturer_id.th_country_id', string='Quốc Gia', readonly=True)
    th_state_id = fields.Many2one(related='th_lecturer_id.th_state_id', string='Tỉnh/ Thành phố', readonly=True)
    th_district_id = fields.Many2one(related='th_lecturer_id.th_district_id', string='Quận/ Huyện', readonly=True)
    th_ward_id = fields.Many2one(related='th_lecturer_id.th_ward_id', string='Phường/ Xã', readonly=True)
    th_street = fields.Char(related='th_lecturer_id.th_street', string='Đường phố', readonly=True)
    th_new_country_id = fields.Many2one(related='th_lecturer_id.th_new_country_id', string='Quốc gia (Mới)', readonly=True)
    th_new_state_id = fields.Many2one(related='th_lecturer_id.th_new_state_id', string='Tỉnh/TP (Mới)', readonly=True)
    th_new_ward_id = fields.Many2one(related='th_lecturer_id.th_new_ward_id', string='Phường/Xã (Mới)', readonly=True)
    th_merge_address = fields.Char(related='th_lecturer_id.th_merge_address', string='Địa chỉ sau sáp nhập', readonly=True)
    th_contact_address = fields.Char(related='th_lecturer_id.th_contact_address', string='Địa chỉ liên lạc', readonly=True)
    th_country_tax_id = fields.Many2one(related='th_lecturer_id.th_country_tax_id', string='Quốc Gia (Xuất chứng từ thuế)', readonly=True)
    th_state_tax_id = fields.Many2one(related='th_lecturer_id.th_state_tax_id', string='Tỉnh/ Thành phố (Xuất chứng từ thuế)', readonly=True)
    th_district_tax_id = fields.Many2one(related='th_lecturer_id.th_district_tax_id', string='Quận/ Huyện (Xuất chứng từ thuế)', readonly=True)
    th_ward_tax_id = fields.Many2one(related='th_lecturer_id.th_ward_tax_id', string='Phường/ Xã (Xuất chứng từ thuế)', readonly=True)
    th_tax_address = fields.Char(related='th_lecturer_id.th_tax_address', string='Địa chỉ xuất chứng từ thuế', readonly=True)

    # Tài khoản ngân hàng (Liên kết với res.partner.bank của Giảng viên qua th_partner_id)
    th_partner_id = fields.Many2one('res.partner', related='th_lecturer_id.th_partner_id', string='Đối tác giảng viên', readonly=True, store=True)
    th_bank_id = fields.Many2one(
        'res.partner.bank',
        string='Tài khoản ngân hàng',
        domain="[('partner_id', '!=', False), ('partner_id', '=', th_partner_id)]",
        compute='_compute_th_bank_id',
        store=True,
        readonly=False,
        precompute=True
    )
    th_bank_account = fields.Char(related='th_bank_id.acc_number', string='Tài khoản ngân hàng', readonly=True)
    th_bank_name = fields.Char(related='th_bank_id.bank_id.name', string='Ngân hàng', readonly=True)
    th_bank_branch = fields.Char(related='th_bank_id.th_branch_name', string='Chi nhánh', readonly=True)
    th_profile_status = fields.Selection(related='th_lecturer_id.th_profile_status', string='Tình trạng hồ sơ', readonly=True)

    # Tài chính thanh toán (Chỉ xem - Đồng bộ 100% từ Hợp đồng)
    th_contract_value = fields.Monetary(string='Giá trị HĐ (Điền tay)', currency_field='currency_id', default=0.0)
    th_contract_limit = fields.Monetary(string='Hạn mức HĐ (Điền tay)', currency_field='currency_id', default=0.0)
    th_pit_deduction = fields.Monetary(
        string='Thuế TNCN khấu trừ (10%)',
        currency_field='currency_id',
        compute='_compute_financials',
        store=True,
        help='Tự động tính = 10% * Hạn mức HĐ'
    )
    th_total_payment = fields.Monetary(
        string='Tổng thanh toán',
        currency_field='currency_id',
        compute='_compute_financials',
        store=True,
        help='Tự động tính = Hạn mức HĐ - Thuế TNCN'
    )
    th_note = fields.Char(string='Ghi chú')

    # Methods
    def _check_readonly_from_contract(self):
        if (
            not self.env.context.get('th_initial_creation')
            and not self.env.context.get('th_sync_from_contract')
            and not self.env.context.get('install_mode')
        ):
            raise ValidationError(_(
                'Danh sách Giảng viên & Tài chính trên Phiếu thanh toán chỉ được phép xem (đồng bộ 100% từ Hợp đồng). '
                'Mọi chỉnh sửa thông tin giảng viên và số tiền vui lòng thực hiện bên Hợp đồng liên kết!'
            ))

    def _is_bank_valid_for_lecturer(self, bank, lecturer):
        if not bank or not lecturer:
            return False
        if bank in lecturer.th_bank_ids:
            return True
        if lecturer.th_partner_id and bank.partner_id == lecturer.th_partner_id:
            return True
        return False

    @api.depends('th_contract_line_id.th_bank_id', 'th_lecturer_id', 'th_lecturer_id.th_partner_id', 'th_lecturer_id.th_bank_ids')
    def _compute_th_bank_id(self):
        for record in self:
            if record.th_contract_line_id and record.th_contract_line_id.th_bank_id:
                record.th_bank_id = record.th_contract_line_id.th_bank_id
            elif record.th_lecturer_id and not self._is_bank_valid_for_lecturer(record.th_bank_id, record.th_lecturer_id):
                record.th_bank_id = record.th_lecturer_id.th_bank_ids[:1]
            elif not record.th_lecturer_id:
                record.th_bank_id = False

    @api.onchange('th_lecturer_id')
    def _onchange_th_lecturer_id_bank(self):
        if self.th_contract_line_id and self.th_contract_line_id.th_bank_id:
            self.th_bank_id = self.th_contract_line_id.th_bank_id
        elif self.th_lecturer_id:
            if not self._is_bank_valid_for_lecturer(self.th_bank_id, self.th_lecturer_id):
                self.th_bank_id = self.th_lecturer_id.th_bank_ids[:1]
        else:
            self.th_bank_id = False

    @api.depends('th_contract_limit')
    def _compute_financials(self):
        for record in self:
            limit = record.th_contract_limit or 0.0
            pit = limit * 0.10
            record.th_pit_deduction = pit
            record.th_total_payment = limit - pit

    @api.constrains('th_contract_value', 'th_contract_limit')
    def _check_financial_values(self):
        for rec in self:
            lec_name = rec.th_lecturer_id.name or rec.th_lecturer_name or _('Giảng viên')
            if (rec.th_contract_value or 0.0) < 0:
                raise ValidationError(_('Giá trị Hợp đồng của giảng viên [%s] không được phép là số âm!') % lec_name)
            if (rec.th_contract_limit or 0.0) < 0:
                raise ValidationError(_('Hạn mức Hợp đồng của giảng viên [%s] không được phép là số âm!') % lec_name)
            if (rec.th_contract_value or 0.0) > 0 and (rec.th_contract_limit or 0.0) > (rec.th_contract_value or 0.0):
                raise ValidationError(_(
                    'Hạn mức Hợp đồng (%s đ) của giảng viên [%s] không được lớn hơn Giá trị Hợp đồng (%s đ)!'
                ) % (f"{rec.th_contract_limit:,.0f}", lec_name, f"{rec.th_contract_value:,.0f}"))

    @api.model_create_multi
    def create(self, vals_list):
        self._check_readonly_from_contract()
        records = super(ThLpm4PaymentLine, self).create(vals_list)
        if not self.env.context.get('th_initial_creation') and not self.env.context.get('install_mode'):
            for line in records:
                if line.payment_id:
                    lec_name = line.th_lecturer_id.name if line.th_lecturer_id else (line.th_lecturer_name or 'Chưa rõ')
                    msg = _("<b>Đồng bộ thêm Giảng viên thanh toán từ HĐ:</b> %s | Giá trị HĐ: %s | Thực nhận: %s") % (
                        lec_name,
                        f"{line.th_contract_value:,.0f} đ",
                        f"{line.th_total_payment:,.0f} đ"
                    )
                    line.payment_id.message_post(body=msg, message_type='comment', subtype_xmlid='mail.mt_note')
        return records

    def write(self, vals):
        self._check_readonly_from_contract()
        tracked_changes = {}
        fields_to_track = {
            'th_lecturer_id': 'Giảng viên',
            'th_contract_value': 'Giá trị HĐ',
            'th_contract_limit': 'Hạn mức HĐ',
            'th_bank_id': 'Tài khoản ngân hàng',
            'th_note': 'Ghi chú',
        }
        relevant_fields = [f for f in fields_to_track if f in vals]
        if relevant_fields and not self.env.context.get('th_initial_creation'):
            for line in self:
                changes = []
                for fname in relevant_fields:
                    old_val = getattr(line, fname)
                    new_val = vals[fname]
                    if fname == 'th_lecturer_id':
                        old_str = old_val.name if old_val else 'Trống'
                        new_lec = self.env['th.lpm3.lecturer'].browse(new_val) if new_val else False
                        new_str = new_lec.name if new_lec else 'Trống'
                        if old_str != new_str:
                            changes.append(f"<b>Giảng viên:</b> {old_str} ➔ {new_str}")
                    elif fname == 'th_bank_id':
                        old_str = f"{old_val.acc_number} ({old_val.bank_id.name})" if old_val else 'Trống'
                        new_bank = self.env['res.partner.bank'].browse(new_val) if new_val else False
                        new_str = f"{new_bank.acc_number} ({new_bank.bank_id.name})" if new_bank else 'Trống'
                        if old_str != new_str:
                            changes.append(f"<b>Ngân hàng:</b> {old_str} ➔ {new_str}")
                    elif fname in ('th_contract_value', 'th_contract_limit'):
                        if old_val != new_val:
                            changes.append(f"<b>{fields_to_track[fname]}:</b> {old_val:,.0f} đ ➔ {new_val:,.0f} đ")
                    elif fname == 'th_note':
                        if (old_val or '') != (new_val or ''):
                            changes.append(f"<b>Ghi chú dòng:</b> {old_val or 'Trống'} ➔ {new_val or 'Trống'}")
                if changes:
                    tracked_changes[line.id] = (line.payment_id, line.th_lecturer_id.name or line.th_lecturer_name or 'Dòng GV', changes)

        res = super(ThLpm4PaymentLine, self).write(vals)

        for line_id, (payment, lec_name, changes) in tracked_changes.items():
            if payment:
                body = f"<b>Đồng bộ cập nhật dòng Giảng viên từ HĐ [{lec_name}]:</b><br/>" + "<br/>".join(f"• {c}" for c in changes)
                payment.message_post(body=body, message_type='comment', subtype_xmlid='mail.mt_note')
        return res

    def unlink(self):
        self._check_readonly_from_contract()
        lines_info = []
        for line in self:
            if line.payment_id:
                lec_name = line.th_lecturer_id.name if line.th_lecturer_id else (line.th_lecturer_name or 'Chưa rõ')
                lines_info.append((line.payment_id, lec_name, line.th_contract_value, line.th_total_payment))

        res = super(ThLpm4PaymentLine, self).unlink()

        for payment, lec_name, val, tot in lines_info:
            body = f"<b>Đồng bộ xóa Giảng viên khỏi Phiếu thanh toán (theo HĐ):</b> {lec_name} (Giá trị HĐ cũ: {val:,.0f} đ, Thực nhận cũ: {tot:,.0f} đ)"
            payment.message_post(body=body, message_type='comment', subtype_xmlid='mail.mt_note')
        return res
