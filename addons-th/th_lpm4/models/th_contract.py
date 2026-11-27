# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class ThLpm4Contract(models.Model):
    _name = 'th.lpm4.contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Hợp đồng Giảng viên LPM4'
    _order = 'th_level_date desc, id desc'
    _rec_name = 'display_name'

    # Phân loại và Định danh
    name = fields.Char(string='Số phiếu/HĐ', required=True, copy=False, readonly=True, default='Mới')
    th_contract_code = fields.Char(string='Mã hợp đồng', tracking=True, copy=False, help='Điền tay (Dài hạn) hoặc sinh tại HĐ03A (Ngắn hạn)')
    th_template_code = fields.Char(string='Mã mẫu hợp đồng', required=True, tracking=True, help='Đồng bộ từ Phôi mẫu HĐ LPM3 hoặc điền tay tại HĐ01')
    th_contract_type = fields.Selection([
        ('long', 'Dài hạn'),
        ('short', 'Ngắn hạn'),
    ], string='Phân loại hợp đồng', default='long', required=True, tracking=True)
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', default=lambda self: self.env.company.currency_id)

    # Người phụ trách
    th_primary_assignee_id = fields.Many2one(
        'res.users', string='Người phụ trách 01 gốc (LPM3)', readonly=True, copy=False, index=True,
        help='Lưu nhân sự phụ trách 01 gốc được chuyển từ Cơ hội LPM3 sang.'
    )
    th_assignee_1_ids = fields.Many2many(
        'res.users', 'th_lpm4_contract_assignee_1_rel', 'contract_id', 'user_id',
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
        help='Quản lý nhóm phụ trách (đồng bộ từ LPM3, chỉ xem)'
    )

    # Liên kết nguồn
    project_id = fields.Many2one('th.lpm4.project', string='Dự án', ondelete='restrict', index=True, tracking=True)
    th_source_project_id = fields.Many2one('th.project.lpm', string='Dự án nguồn', related='project_id.th_source_project_id', store=True, readonly=True)
    th_source_course_id = fields.Many2one('th.product.manufacturing', string='Học phần/Khóa học nguồn (LPM1)', readonly=True)
    opportunity_id = fields.Many2one('th.lpm3.long.opportunity', string='Cơ hội dài hạn (LPM3)', readonly=True)
    short_opportunity_id = fields.Many2one('th.lpm3.short.opportunity', string='Cơ hội ngắn hạn (LPM3)', readonly=True)

    # Thông tin môn học (Chương trình Dài hạn)
    th_aum_code = fields.Char(string='Mã HL AUM', readonly=True, tracking=True)
    th_units_used_id = fields.Many2one('th.origin', string='Đơn vị sử dụng (Trường)', readonly=True, tracking=True)
    th_category = fields.Selection([('theory', 'Lý thuyết'), ('practice', 'Thực hành'), ('project', 'Đồ án')], string='Loại', readonly=True, tracking=True)
    th_subject_group = fields.Char(string='Nhóm môn', readonly=True, tracking=True)
    th_major_ids = fields.Many2many('th.major', string='Ngành học', readonly=True)
    th_subject_code = fields.Char(string='Mã học phần', readonly=True, tracking=True)
    th_subject_name = fields.Char(string='Tên học phần', readonly=True, tracking=True)
    th_subject_full_name = fields.Char(string='Tên học phần đầy đủ', help='Tự điền nếu cần bổ sung', tracking=True)
    th_number_of_credits = fields.Integer(string='Số tín chỉ', readonly=True, tracking=True)
    th_production_standard_id = fields.Many2one('th.production.standard', string='Tiêu chuẩn sản xuất', readonly=True, tracking=True)
    th_professional_standard = fields.Char(string='Tiêu chuẩn chuyên môn', tracking=True)
    th_opening_date = fields.Date(string='Ngày lên môn', readonly=True, help='Đồng bộ từ LPM2', tracking=True)
    th_proposed_cost = fields.Monetary(string='Chi phí đề xuất theo môn', currency_field='currency_id', readonly=True, tracking=True)

    # Thông tin chương trình (Chương trình Ngắn hạn)
    th_program_name = fields.Char(string='Chương trình', tracking=True)
    th_solution_line = fields.Char(string='Dòng giải pháp (C1)', tracking=True)
    th_subject = fields.Char(string='Bộ môn (C2)', tracking=True)

    # Thông tin hiệu lực hợp đồng
    th_contract_start_date = fields.Date(string='Ngày bắt đầu HĐ', tracking=True)
    th_contract_end_date = fields.Date(string='Ngày kết thúc HĐ', tracking=True)
    th_handover_sign_date = fields.Date(string='Ngày ký BB bàn giao HL', tracking=True)
    th_liquidation_sign_date = fields.Date(string='Ngày ký Thanh lý HĐ', tracking=True)
    th_production_status = fields.Selection([
        ('not_started', 'Chưa sản xuất'),
        ('in_progress', 'Đang sản xuất'),
        ('done', 'Đã sản xuất'),
        ('cancel', 'Không sản xuất')
    ], string='Tình trạng sản xuất', default='not_started', tracking=True)

    # Bảng chi tiết Giảng viên & Tài chính
    th_contract_line_ids = fields.One2many('th.lpm4.contract.line', 'contract_id', string='Danh sách Giảng viên')
    th_is_lines_readonly = fields.Boolean(
        string='Khóa chỉnh sửa danh sách Giảng viên & Tài chính',
        compute='_compute_is_lines_readonly'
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
    th_total_net_payment = fields.Monetary(
        string='Tổng thanh toán thực nhận', currency_field='currency_id',
        compute='_compute_totals', store=True, tracking=True
    )
    th_note = fields.Text(string='Ghi chú', tracking=True)

    # Giảng viên phụ (Đồng bộ từ Phiếu thẩm định LPM3, chỉ hiển thị tham khảo, không tính tiền, không có HĐ)
    th_sub_lecturer_ids = fields.Many2many(
        'th.lpm3.lecturer',
        'th_lpm4_contract_sub_lecturer_rel',
        'contract_id',
        'lecturer_id',
        string='Giảng viên phụ',
        compute='_compute_sub_lecturer_ids',
        store=True,
        readonly=False,
        help='Danh sách Giảng viên phụ được đồng bộ từ Phiếu thẩm định LPM3, chỉ hiển thị tham khảo, không tính tiền và không lập hợp đồng.'
    )

    # Liên kết Phiếu thanh toán LPM4 (LPM4-05 & LPM4-06)
    th_payment_ids = fields.One2many('th.lpm4.payment', 'contract_id', string='Phiếu đề xuất thanh toán')
    th_payment_count = fields.Integer(compute='_compute_payment_count', string='Số phiếu thanh toán')

    # Quản lý Level & Trạng thái (Đồng bộ mô hình th.lpm4.level & th.lpm4.level.state)
    th_level_id = fields.Many2one(
        'th.lpm4.level', string='Level Hợp đồng',
        domain="[('th_program_type', '=', th_contract_type)]",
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
    th_history_ids = fields.One2many('th.lpm4.level.history', 'th_contract_id', string='Lịch sử Level', readonly=True)

    # Phê duyệt 2 cấp tuần tự (HĐ03B)
    th_approver_1_id = fields.Many2one(
        'res.users',
        string='Người duyệt lần 1 (QL Nhóm HL)',
        tracking=True,
        domain=lambda self: self._get_approver_1_domain()
    )
    th_approval_1_date = fields.Datetime(string='Ngày duyệt lần 1', readonly=True)
    th_approval_1_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L1', default='pending', tracking=True)

    th_approver_2_id = fields.Many2one(
        'res.users',
        string='Người duyệt lần 2 (QL Trung tâm HL)',
        tracking=True,
        domain=lambda self: self._get_approver_2_domain()
    )
    th_approval_2_date = fields.Datetime(string='Ngày duyệt lần 2', readonly=True)
    th_approval_2_state = fields.Selection([
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái duyệt L2', default='pending', tracking=True)

    th_reject_reason = fields.Text(string='Lý do từ chối / Hủy đề xuất', tracking=True)

    th_allow_approve_level_1 = fields.Boolean(
        string='Có thể duyệt Lần 1',
        compute='_compute_approval_permissions'
    )
    th_allow_approve_level_2 = fields.Boolean(
        string='Có thể duyệt Lần 2',
        compute='_compute_approval_permissions'
    )
    th_allow_reject_approval = fields.Boolean(
        string='Có thể từ chối duyệt',
        compute='_compute_approval_permissions'
    )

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

    def _get_approver_1_domain(self):
        group = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        if group:
            return [('groups_id', 'in', [group.id]), ('share', '=', False)]
        return [('share', '=', False)]

    def _get_approver_2_domain(self):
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

    # Compute & Group methods
    def _compute_payment_count(self):
        for record in self:
            record.th_payment_count = len(record.th_payment_ids)

    @api.depends('name', 'th_contract_code', 'th_subject_name', 'th_subject')
    def _compute_display_name(self):
        for record in self:
            code = record.th_contract_code or record.name
            subject = record.th_subject_name or record.th_subject or ''
            record.display_name = f"[{code}] {subject}" if subject else f"[{code}]"

    @api.depends('th_contract_line_ids.th_contract_value', 'th_contract_line_ids.th_contract_limit',
                 'th_contract_line_ids.th_pit_deduction', 'th_contract_line_ids.th_total_payment')
    def _compute_totals(self):
        for record in self:
            lines = record.th_contract_line_ids
            record.th_total_contract_value = sum(lines.mapped('th_contract_value'))
            record.th_total_contract_limit = sum(lines.mapped('th_contract_limit'))
            record.th_total_pit_deduction = sum(lines.mapped('th_pit_deduction'))
            record.th_total_net_payment = sum(lines.mapped('th_total_payment'))

    @api.depends(
        'th_level_code',
        'th_approval_2_state',
        'th_payment_ids.th_level_code',
        'th_payment_ids.th_approval_4_state',
    )
    def _compute_is_lines_readonly(self):
        editable_contract_levels = (False, 'hd00', 'hd01', 'hd02a', 'hd03a', 'hd03b')
        locked_payment_levels = ('tt02b', 'tt05', 'tt06', 'tt07', 'tt08')
        for rec in self:
            contract_locked = (
                rec.th_approval_2_state == 'approved'
                or rec.th_level_code not in editable_contract_levels
            )
            payment_locked = any(
                p.th_approval_4_state == 'approved' or p.th_level_code in locked_payment_levels
                for p in rec.th_payment_ids
            )
            rec.th_is_lines_readonly = bool(contract_locked or payment_locked)

    def _sync_lines_to_payments(self):
        """Tự động đồng bộ 1 chiều danh sách Giảng viên & Tài chính từ Hợp đồng sang các Phiếu thanh toán liên kết"""
        PaymentLine = self.env['th.lpm4.payment.line'].with_context(th_sync_from_contract=True)
        locked_payment_levels = ('tt02b', 'tt05', 'tt06', 'tt07', 'tt08')
        for contract in self:
            if not contract.th_payment_ids:
                continue
            for payment in contract.th_payment_ids:
                if payment.th_approval_4_state == 'approved' or payment.th_level_code in locked_payment_levels:
                    continue
                existing_by_cline = {
                    pline.th_contract_line_id.id: pline
                    for pline in payment.th_payment_line_ids
                    if pline.th_contract_line_id
                }
                existing_unlinked_by_lecturer = {
                    pline.th_lecturer_id.id: pline
                    for pline in payment.th_payment_line_ids
                    if not pline.th_contract_line_id and pline.th_lecturer_id
                }
                kept_pline_ids = set()
                for cline in contract.th_contract_line_ids:
                    line_vals = {
                        'th_contract_line_id': cline.id,
                        'th_lecturer_id': cline.th_lecturer_id.id,
                        'th_bank_id': cline.th_bank_id.id if cline.th_bank_id else False,
                        'th_contract_value': cline.th_contract_value,
                        'th_contract_limit': cline.th_contract_limit,
                        'th_pit_deduction': cline.th_pit_deduction,
                        'th_total_payment': cline.th_total_payment,
                        'th_note': cline.th_note,
                    }
                    pline = existing_by_cline.get(cline.id)
                    if not pline and cline.th_lecturer_id.id in existing_unlinked_by_lecturer:
                        pline = existing_unlinked_by_lecturer.pop(cline.th_lecturer_id.id)
                    if pline:
                        pline.with_context(th_sync_from_contract=True).write(line_vals)
                        kept_pline_ids.add(pline.id)
                    else:
                        line_vals['payment_id'] = payment.id
                        new_pline = PaymentLine.create(line_vals)
                        kept_pline_ids.add(new_pline.id)
                to_unlink = payment.th_payment_line_ids.filtered(lambda l: l.id not in kept_pline_ids)
                if to_unlink:
                    to_unlink.with_context(th_sync_from_contract=True).unlink()

    @api.depends('opportunity_id', 'opportunity_id.th_assessment_id.th_sub_lecturer_ids.th_lecturer_id',
                 'short_opportunity_id', 'short_opportunity_id.th_assessment_ids.th_sub_lecturer_ids.th_lecturer_id',
                 'th_contract_line_ids.th_lecturer_id')
    def _compute_sub_lecturer_ids(self):
        for record in self:
            lecturers = self.env['th.lpm3.lecturer']
            if record.opportunity_id:
                for assess in record.opportunity_id.th_assessment_id:
                    if assess.th_sub_lecturer_ids:
                        lecturers |= assess.th_sub_lecturer_ids.mapped('th_lecturer_id')
            elif record.short_opportunity_id:
                for assess in record.short_opportunity_id.th_assessment_ids:
                    if assess.th_sub_lecturer_ids:
                        lecturers |= assess.th_sub_lecturer_ids.mapped('th_lecturer_id')
            main_lecturers = record.th_contract_line_ids.mapped('th_lecturer_id')
            record.th_sub_lecturer_ids = lecturers - main_lecturers

    @api.constrains('th_assignee_1_ids', 'th_primary_assignee_id')
    def _check_primary_assignee_in_assignees(self):
        for rec in self:
            if rec.th_primary_assignee_id and rec.th_primary_assignee_id not in rec.th_assignee_1_ids:
                raise ValidationError(_(
                    'Không được phép xóa Người phụ trách 01 gốc (%s) được chuyển từ LPM3 sang khỏi danh sách Người phụ trách!'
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

    @api.constrains('th_contract_start_date', 'th_contract_end_date')
    def _check_contract_dates(self):
        for rec in self:
            if rec.th_contract_start_date and rec.th_contract_end_date and rec.th_contract_start_date > rec.th_contract_end_date:
                raise ValidationError(_(
                    'Khoảng thời gian hiệu lực Hợp đồng không hợp lệ: Ngày bắt đầu HĐ (%s) không được lớn hơn Ngày kết thúc HĐ (%s)!'
                ) % (rec.th_contract_start_date.strftime('%d/%m/%Y'), rec.th_contract_end_date.strftime('%d/%m/%Y')))

    @api.depends('th_level_code', 'th_approval_1_state', 'th_approval_2_state', 'th_approver_1_id', 'th_approver_2_id')
    def _compute_approval_permissions(self):
        current_user = self.env.user
        is_admin = self.env.is_admin() or current_user.has_group('th_lpm4.group_lpm4_admin')
        for rec in self:
            is_hd03b = (rec.th_level_code == 'hd03b')
            l1_pending = (rec.th_approval_1_state != 'approved')
            l2_pending = (rec.th_approval_2_state != 'approved')

            # 1. Duyệt Lần 1: Chỉ hiện khi ở HĐ03B, lần 1 CHƯA duyệt, và user là người duyệt 1 (hoặc admin)
            rec.th_allow_approve_level_1 = bool(
                is_hd03b and l1_pending and (rec.th_approver_1_id == current_user or is_admin)
            )

            # 2. Duyệt Lần 2: TUẦN TỰ! Chỉ hiện khi ở HĐ03B, lần 1 ĐÃ duyệt, lần 2 CHƯA duyệt, và user là người duyệt 2 (hoặc admin)
            rec.th_allow_approve_level_2 = bool(
                is_hd03b and (not l1_pending) and l2_pending and (rec.th_approver_2_id == current_user or is_admin)
            )

            # 3. Không duyệt: Chỉ hiện khi ở HĐ03B cho người có quyền duyệt ở lượt hiện tại (hoặc admin)
            can_reject = False
            if is_hd03b:
                if l1_pending:
                    can_reject = (rec.th_approver_1_id == current_user or is_admin)
                elif l2_pending:
                    can_reject = (rec.th_approver_2_id == current_user or is_admin)
            rec.th_allow_reject_approval = bool(can_reject)

    @api.model
    def _read_group_th_level(self, levels, domain, order):
        ctype = self.env.context.get('default_th_contract_type')
        if ctype:
            return levels.search([('th_program_type', '=', ctype)], order=order)
        return levels.search([('th_program_type', 'in', ['long', 'short'])], order=order)

    # Onchange & Level resolution helpers
    @api.onchange('th_contract_start_date', 'th_contract_end_date')
    def _onchange_contract_dates(self):
        if self.th_contract_start_date and self.th_contract_end_date and self.th_contract_start_date > self.th_contract_end_date:
            return {
                'warning': {
                    'title': _('Thời hạn Hợp đồng không hợp lệ'),
                    'message': _(
                        'Ngày bắt đầu HĐ (%s) không được lớn hơn Ngày kết thúc HĐ (%s). Vui lòng kiểm tra lại!'
                    ) % (self.th_contract_start_date.strftime('%d/%m/%Y'), self.th_contract_end_date.strftime('%d/%m/%Y')),
                }
            }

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
            if self.th_level_id.th_code in ('hd00', 'hd01', 'hd02a', 'hd03a', 'hd03b'):
                self.th_reject_reason = False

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

    def _resolve_level_and_state(self, vals, current_contract_type=None, current_level=None):
        ctype = vals.get('th_contract_type', current_contract_type or 'long')
        lvl_key = 'th_level_id' if 'th_level_id' in vals else ('th_level' if 'th_level' in vals else None)
        if lvl_key and isinstance(vals[lvl_key], str):
            code = vals[lvl_key]
            lvl = self.env['th.lpm4.level'].search([
                ('th_code', '=', code),
                ('th_program_type', '=', ctype)
            ], limit=1)
            if not lvl:
                lvl = self.env['th.lpm4.level'].search([('th_code', '=', code)], limit=1)
            vals['th_level_id'] = lvl.id if lvl else False

        resolved_level_id = vals.get('th_level_id', vals.get('th_level', current_level.id if current_level else False))
        st_key = 'th_level_state_id' if 'th_level_state_id' in vals else ('th_level_state' if 'th_level_state' in vals else None)
        if st_key and isinstance(vals[st_key], str) and resolved_level_id:
            state_name = vals[st_key]
            st = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', resolved_level_id),
                ('name', '=ilike', state_name)
            ], limit=1)
            vals['th_level_state_id'] = st.id if st else False
        elif 'th_level_sub_state' in vals and isinstance(vals['th_level_sub_state'], str) and resolved_level_id and not vals.get('th_level_state_id') and not vals.get('th_level_state'):
            sub_val = vals['th_level_sub_state']
            st = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', resolved_level_id),
                ('name', '=ilike', sub_val)
            ], limit=1)
            if st:
                vals['th_level_state_id'] = st.id

    def _log_level_change(self, note='', old_level=None, old_state=None, new_level=None, new_state=None):
        self.ensure_one()
        cur_lvl_name = new_level if new_level is not None else (self.th_level_id.th_name if self.th_level_id else '')
        cur_st_name = new_state if new_state is not None else (self.th_level_state_id.name if self.th_level_state_id else (self.th_level_sub_state or ''))
        self.env['th.lpm4.level.history'].sudo().create({
            'th_contract_id': self.id,
            'th_user_id': self.env.user.id,
            'th_date': fields.Datetime.now(),
            'th_old_level': old_level if old_level is not None else cur_lvl_name,
            'th_new_level': cur_lvl_name,
            'th_old_state': old_state if old_state is not None else cur_st_name,
            'th_new_state': cur_st_name,
            'th_note': note,
        })

    def _set_level_by_code(self, level_code, state_name=None, note=''):
        for rec in self:
            lvl = self.env['th.lpm4.level'].search([
                ('th_code', '=', level_code),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1)
            if not lvl:
                lvl = self.env['th.lpm4.level'].search([('th_code', '=', level_code)], limit=1)
            vals = {'th_level_id': lvl.id if lvl else False}
            if lvl and state_name:
                st = self.env['th.lpm4.level.state'].search([
                    ('th_level_id', '=', lvl.id),
                    ('name', '=ilike', state_name)
                ], limit=1)
                if st:
                    vals['th_level_state_id'] = st.id
            elif lvl:
                st = self.env['th.lpm4.level.state'].search([
                    ('th_level_id', '=', lvl.id)
                ], order='sequence, id', limit=1)
                if st:
                    vals['th_level_state_id'] = st.id
            rec.with_context(force_level_change=True, level_change_note=note).write(vals)

    def _set_state_by_name(self, state_name, note=''):
        for rec in self:
            if rec.th_level_id:
                st = self.env['th.lpm4.level.state'].search([
                    ('th_level_id', '=', rec.th_level_id.id),
                    ('name', '=ilike', state_name)
                ], limit=1)
                if st:
                    rec.with_context(level_change_note=note).write({'th_level_state_id': st.id})

    def _sync_close_to_lpm3(self, reason=''):
        """Đồng bộ trạng thái đóng cơ hội về LPM3 theo BR-06 và BR-07"""
        for contract in self:
            if contract.opportunity_id:
                contract.opportunity_id.message_post(body=_(
                    "<b>[LPM4 Đồng bộ]:</b> Hợp đồng %s đã bị dừng/hủy. Lý do: %s"
                ) % (contract.display_name, reason))
            if contract.short_opportunity_id:
                contract.short_opportunity_id.message_post(body=_(
                    "<b>[LPM4 Đồng bộ]:</b> Hợp đồng %s đã bị dừng/hủy. Lý do: %s"
                ) % (contract.display_name, reason))

    # CRUD Overrides
    @api.model
    def create(self, vals):
        ctype = vals.get('th_contract_type', 'long')
        if vals.get('name', 'Mới') == 'Mới':
            seq_code = 'th.lpm4.contract.long'
            if ctype == 'short':
                seq_code = 'th.lpm4.contract.short'
            vals['name'] = self.env['ir.sequence'].next_by_code(seq_code) or '/'

        if not vals.get('th_level_id') and not vals.get('th_level'):
            default_lvl = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd01'),
                ('th_program_type', '=', ctype)
            ], limit=1)
            if default_lvl:
                vals['th_level_id'] = default_lvl.id

        self._resolve_level_and_state(vals, ctype)

        target_lvl_id = vals.get('th_level_id') or vals.get('th_level')
        if not vals.get('th_level_state_id') and not vals.get('th_level_state') and target_lvl_id:
            default_state = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', target_lvl_id)
            ], order='sequence, id', limit=1)
            if default_state:
                vals['th_level_state_id'] = default_state.id

        src_project = vals.get('th_source_project_id') or vals.get('source_project_id')
        if not vals.get('project_id') and src_project:
            lpm4_proj = self.env['th.lpm4.project'].search([('th_source_project_id', '=', src_project)], limit=1)
            if not lpm4_proj:
                lpm4_proj = self.env['th.lpm4.project'].create({'th_source_project_id': src_project})
            vals['project_id'] = lpm4_proj.id

        # Đảm bảo Người phụ trách 01 gốc (từ LPM3) luôn có mặt trong danh sách Người phụ trách 01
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

        record = super(ThLpm4Contract, self.with_context(th_initial_creation=True)).create(vals)
        record._log_level_change('Khởi tạo hợp đồng ở Level HĐ01')
        return record

    def write(self, vals):
        for rec in self:
            vals_copy = dict(vals)
            if 'th_manager_id' in vals_copy and not self.env.context.get('th_initial_creation'):
                new_mgr_id = vals_copy.get('th_manager_id') or False
                if new_mgr_id != rec.th_manager_id.id:
                    raise ValidationError(_('Trường "Người quản lý" chỉ được phép xem, không được phép sửa hoặc thay đổi tại LPM4!'))
            src_project = vals.get('th_source_project_id') or vals.get('source_project_id')
            if src_project and not vals.get('project_id'):
                lpm4_proj = self.env['th.lpm4.project'].search([('th_source_project_id', '=', src_project)], limit=1)
                if not lpm4_proj:
                    lpm4_proj = self.env['th.lpm4.project'].create({'th_source_project_id': src_project})
                vals_copy['project_id'] = lpm4_proj.id
            rec._resolve_level_and_state(vals_copy, rec.th_contract_type, rec.th_level_id)

            # Xử lý đồng bộ chuyển Level & Người phê duyệt
            appr1_id = vals_copy.get('th_approver_1_id', rec.th_approver_1_id.id)
            appr2_id = vals_copy.get('th_approver_2_id', rec.th_approver_2_id.id)
            approvers_changed = ('th_approver_1_id' in vals_copy or 'th_approver_2_id' in vals_copy)

            lvl_hd03b = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd03b'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd03b')], limit=1)

            lvl_hd03a = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd03a'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd03a')], limit=1)

            lvl_hd02b = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd02b'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd02b')], limit=1)

            lvl_hd02a = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd02a'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd02a')], limit=1)

            lvl_hd04 = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd04'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd04')], limit=1)

            lvl_hd05 = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd05'),
                ('th_program_type', '=', rec.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd05')], limit=1)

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

                    # Đồng bộ lý do nếu chuyển sang Level hủy/dừng (HĐ02B)
                    if st_obj.th_target_level_id.th_code == 'hd02b':
                        reason = vals_copy.get('th_reject_reason') or rec.th_reject_reason or _('Đối soát dữ liệu không đạt')
                        vals_copy['th_reject_reason'] = reason
                        rec._sync_close_to_lpm3(reason)

            # Ghi nhận lý do khi dừng/từ chối HĐ tại HĐ06, HĐ07, hoặc HĐ09A
            if 'th_level_state_id' in vals_copy and vals_copy['th_level_state_id']:
                st_chk = self.env['th.lpm4.level.state'].browse(vals_copy['th_level_state_id'])
                st_name_lower = (st_chk.name or '').lower()
                if 'không đạt yêu cầu' in st_name_lower and not (vals_copy.get('th_reject_reason') or rec.th_reject_reason):
                    vals_copy['th_reject_reason'] = _('Kế toán từ chối tiếp nhận hồ sơ tại HĐ06')
                elif 'không ký' in st_name_lower and not (vals_copy.get('th_reject_reason') or rec.th_reject_reason):
                    vals_copy['th_reject_reason'] = _('Ban Lãnh đạo từ chối ký hợp đồng tại HĐ07')
                elif 'dừng soạn' in st_name_lower and not (vals_copy.get('th_reject_reason') or rec.th_reject_reason):
                    vals_copy['th_reject_reason'] = _('Dừng soạn Biên bản thanh lý hợp đồng tại HĐ09A')

            # 1. Tại HĐ03A: Khi chọn đủ cả 2 người duyệt -> Tự động chuyển lên HĐ03B (Chưa xử lý)
            if rec.th_level_code == 'hd03a' and approvers_changed and not self.env.context.get('skip_auto_hd03b') and 'th_level_id' not in vals_copy:
                if appr1_id and appr2_id:
                    if appr1_id == appr2_id:
                        raise ValidationError(_('Người phê duyệt lần 1 và lần 2 phải là 2 người khác nhau.'))
                    vals_copy['th_level_id'] = lvl_hd03b.id
                    st_chua_xu_ly = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', lvl_hd03b.id),
                        ('name', '=ilike', 'Chưa xử lý')
                    ], limit=1)
                    vals_copy['th_level_state_id'] = st_chua_xu_ly.id if st_chua_xu_ly else False
                    vals_copy['th_approval_1_state'] = 'pending'
                    vals_copy['th_approval_2_state'] = 'pending'
                    vals_copy['th_approval_1_date'] = False
                    vals_copy['th_approval_2_date'] = False

            # 2. Tại HĐ03B: Sửa người duyệt trực tiếp trên form
            elif rec.th_level_code == 'hd03b' and approvers_changed and 'th_level_id' not in vals_copy:
                if appr1_id and appr2_id and appr1_id == appr2_id:
                    raise ValidationError(_('Người phê duyệt lần 1 và lần 2 phải là 2 người khác nhau.'))
                st_chua_xu_ly = self.env['th.lpm4.level.state'].search([
                    ('th_level_id', '=', rec.th_level_id.id),
                    ('name', '=ilike', 'Chưa xử lý')
                ], limit=1)
                if st_chua_xu_ly:
                    vals_copy['th_level_state_id'] = st_chua_xu_ly.id
                vals_copy['th_approval_1_state'] = 'pending'
                vals_copy['th_approval_2_state'] = 'pending'
                vals_copy['th_approval_1_date'] = False
                vals_copy['th_approval_2_date'] = False

            # 3. Kéo thả Kanban hoặc set th_level_id tường minh (chọn trực tiếp trên thanh statusbar)
            if 'th_level_id' in vals_copy:
                target_level_id = vals_copy['th_level_id']
                # Chuyển vào HĐ02B
                if lvl_hd02b and target_level_id == lvl_hd02b.id:
                    st_huy = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', lvl_hd02b.id),
                        ('name', '=ilike', 'Hủy đề xuất')
                    ], limit=1)
                    if st_huy and not vals_copy.get('th_level_state_id'):
                        vals_copy['th_level_state_id'] = st_huy.id
                    reason = vals_copy.get('th_reject_reason') or rec.th_reject_reason or _('Hủy đề xuất soạn HĐ (HĐ02B)')
                    vals_copy['th_reject_reason'] = reason
                    rec._sync_close_to_lpm3(reason)

                # Kéo vào HĐ03B
                elif lvl_hd03b and target_level_id == lvl_hd03b.id:
                    if not appr1_id or not appr2_id:
                        raise ValidationError(_('Vui lòng chọn đầy đủ Người phê duyệt lần 1 và lần 2 trước khi chuyển sang Level HĐ03B.'))
                    if appr1_id == appr2_id:
                        raise ValidationError(_('Người phê duyệt lần 1 và lần 2 phải là 2 người khác nhau.'))
                    st_chua_xu_ly = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', lvl_hd03b.id),
                        ('name', '=ilike', 'Chưa xử lý')
                    ], limit=1)
                    if st_chua_xu_ly and not vals_copy.get('th_level_state_id'):
                        vals_copy['th_level_state_id'] = st_chua_xu_ly.id
                    vals_copy['th_approval_1_state'] = 'pending'
                    vals_copy['th_approval_2_state'] = 'pending'
                    vals_copy['th_approval_1_date'] = False
                    vals_copy['th_approval_2_date'] = False

                # Kéo về / chọn HĐ03A trên thanh level
                elif lvl_hd03a and target_level_id == lvl_hd03a.id:
                    template_code = vals_copy.get('th_template_code', rec.th_template_code)
                    if not template_code:
                        raise ValidationError(_('Vui lòng điền thông tin Mã mẫu Hợp đồng trước khi chuyển sang HĐ03A.'))
                    lines = vals_copy.get('th_contract_line_ids', rec.th_contract_line_ids)
                    if not lines:
                        raise ValidationError(_('Hợp đồng phải có ít nhất 1 Giảng viên được gán trước khi chuyển sang HĐ03A.'))

                    st_cho_duyet = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', lvl_hd03a.id),
                        ('name', '=ilike', 'Chờ duyệt')
                    ], limit=1)
                    if st_cho_duyet and not vals_copy.get('th_level_state_id'):
                        vals_copy['th_level_state_id'] = st_cho_duyet.id
                    vals_copy['th_approval_1_state'] = 'pending'
                    vals_copy['th_approval_2_state'] = 'pending'

                # Kéo về / chọn HĐ02A trên thanh level
                elif lvl_hd02a and target_level_id == lvl_hd02a.id:
                    st_chua_chuan = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', lvl_hd02a.id),
                        ('name', '=ilike', 'Chưa chuẩn dữ liệu')
                    ], limit=1)
                    if st_chua_chuan and not vals_copy.get('th_level_state_id'):
                        vals_copy['th_level_state_id'] = st_chua_chuan.id
                    vals_copy['th_reject_reason'] = False

                # Chuyển vào HĐ04 hoặc HĐ05 -> Kiểm tra điều kiện BR-01: Phải hoàn tất phê duyệt tại HĐ03B
                elif rec.th_level_code in ['hd00', 'hd01', 'hd02a', 'hd02b', 'hd03a', 'hd03b'] and ((lvl_hd04 and target_level_id == lvl_hd04.id) or (lvl_hd05 and target_level_id == lvl_hd05.id)):
                    is_approved = (rec.th_approval_2_state == 'approved' or vals_copy.get('th_approval_2_state') == 'approved')
                    if not is_approved:
                        raise ValidationError(_('Hợp đồng phải đạt "Hoàn tất phê duyệt" tại Level HĐ03B trước khi chuyển sang giai đoạn Soạn / Ký HĐ (HĐ04/HĐ05).'))

                # Chuẩn hóa chung: Nếu đổi sang level mới mà th_level_state_id không thuộc level mới -> tự động gán state mặc định
                level_changed = (target_level_id != rec.th_level_id.id)
                if level_changed:
                    st_id = vals_copy.get('th_level_state_id')
                    st_obj = self.env['th.lpm4.level.state'].browse(st_id) if st_id else False
                    transition_states = self.env['th.lpm4.level.state'].search([
                        ('th_level_id', '=', rec.th_level_id.id),
                        ('th_target_level_id', '=', target_level_id)
                    ]) if rec.th_level_id else self.env['th.lpm4.level.state']

                    if rec.th_level_id and not rec.th_level_id.th_is_clickable and not self.env.context.get('force_level_change'):
                        is_dynamic_transition = bool(
                            (st_obj and st_obj.th_level_id.id == rec.th_level_id.id and st_obj.th_target_level_id.id == target_level_id)
                            or
                            (transition_states and st_obj and st_obj.th_level_id.id == target_level_id)
                        )
                        if not is_dynamic_transition:
                            raise ValidationError(_(
                                'Level hiện tại (%s) được cấu hình không cho phép chuyển tay trực tiếp trên thanh Level. '
                                'Việc chuyển Level phải dựa hoàn toàn vào việc cập nhật Trạng thái Level.'
                            ) % (rec.th_level_id.th_name or ''))

                    if not qualifying_state and transition_states and not self.env.context.get('force_level_change'):
                        if st_obj and st_obj.th_level_id.id == rec.th_level_id.id and st_obj.th_target_level_id.id == target_level_id:
                            qualifying_state = st_obj
                        elif st_obj and st_obj.th_level_id.id == target_level_id:
                            matched_tr = transition_states.filtered(lambda s: s.th_target_state_id.id == st_obj.id)
                            qualifying_state = matched_tr[0] if matched_tr else (transition_states[0] if not rec.th_level_id.th_is_clickable else False)

                    st_id = vals_copy.get('th_level_state_id', rec.th_level_state_id.id if rec.th_level_state_id else False)
                    st_obj = self.env['th.lpm4.level.state'].browse(st_id) if st_id else False
                    if not st_obj or st_obj.th_level_id.id != target_level_id:
                        vals_copy['th_level_state_id'] = rec._get_default_state_for_level(target_level_id)

                    target_lvl_obj = self.env['th.lpm4.level'].browse(target_level_id)
                    if target_lvl_obj and target_lvl_obj.th_code in ('hd00', 'hd01', 'hd02a', 'hd03a', 'hd03b') and 'th_reject_reason' not in vals:
                        vals_copy['th_reject_reason'] = False

            old_lvl_name = rec.th_level_id.th_name if rec.th_level_id else ''
            old_st_name = rec.th_level_state_id.name if rec.th_level_state_id else (rec.th_level_sub_state or '')
            old_lvl_id = rec.th_level_id.id if rec.th_level_id else False
            old_st_id = rec.th_level_state_id.id if rec.th_level_state_id else False

            level_changed = bool('th_level_id' in vals_copy and vals_copy['th_level_id'] != old_lvl_id)
            state_changed = bool('th_level_state_id' in vals_copy and vals_copy['th_level_state_id'] != old_st_id)

            if level_changed:
                vals_copy['th_level_date'] = fields.Datetime.now()

            super(ThLpm4Contract, rec).write(vals_copy)

            # Ghi log lịch sử sau khi chuyển
            appr1_user = self.env['res.users'].browse(appr1_id) if appr1_id else False
            appr2_user = self.env['res.users'].browse(appr2_id) if appr2_id else False
            appr1_name = appr1_user.name if appr1_user else ''
            appr2_name = appr2_user.name if appr2_user else ''

            if level_changed:
                new_lvl = self.env['th.lpm4.level'].browse(vals_copy['th_level_id'])
                st_id = vals_copy.get('th_level_state_id', rec.th_level_state_id.id if rec.th_level_state_id else False)
                new_st = self.env['th.lpm4.level.state'].browse(st_id) if st_id else False
                if qualifying_state:
                    # Bước 1: Ghi nhận từ (Level cũ - Trạng thái cũ) -> (Level cũ - Trạng thái đạt điều kiện lên Level)
                    if old_st_id != qualifying_state.id:
                        step1_note = self.env.context.get('level_change_note') or (
                            _('Cập nhật trạng thái: %s (Đạt điều kiện chuyển sang Level %s)') % (qualifying_state.name, new_lvl.th_name or '')
                        )
                        rec._log_level_change(
                            step1_note,
                            old_level=old_lvl_name,
                            old_state=old_st_name,
                            new_level=old_lvl_name,
                            new_state=qualifying_state.name,
                        )
                    # Bước 2: Ghi nhận tự động chuyển từ (Level cũ - Trạng thái đạt điều kiện) -> (Level mới - Trạng thái mới)
                    step2_note = _('Tự động chuyển sang Level %s: %s') % (new_lvl.th_name or '', new_lvl.th_description or '')
                    if new_st:
                        step2_note += _(' (Trạng thái: %s)') % new_st.name
                    if new_lvl.th_code == 'hd02b':
                        step2_note += _(' - Lý do: %s') % (vals_copy.get('th_reject_reason') or rec.th_reject_reason or '')
                    rec._log_level_change(step2_note, old_level=old_lvl_name, old_state=qualifying_state.name)
                else:
                    log_note = self.env.context.get('level_change_note')
                    if not log_note:
                        log_note = _('Chuyển sang Level %s: %s') % (new_lvl.th_name or '', new_lvl.th_description or '')
                        if new_st:
                            log_note += _(' (Trạng thái: %s)') % new_st.name
                        if new_lvl.th_code == 'hd02b':
                            log_note += _(' - Lý do: %s') % (vals_copy.get('th_reject_reason') or rec.th_reject_reason or '')
                    rec._log_level_change(log_note, old_level=old_lvl_name, old_state=old_st_name)
            elif state_changed:
                new_st = self.env['th.lpm4.level.state'].browse(vals_copy['th_level_state_id'])
                log_note = self.env.context.get('level_change_note') or (_('Cập nhật trạng thái: %s') % (new_st.name if new_st else ''))
                rec._log_level_change(log_note, old_level=old_lvl_name, old_state=old_st_name)
            elif rec.th_level_code == 'hd03b' and approvers_changed:
                rec._log_level_change(_('Cập nhật người phê duyệt tại HĐ03B: Lần 1 (%s), Lần 2 (%s)') % (appr1_name, appr2_name), old_level=old_lvl_name, old_state=old_st_name)

        return True

    # Business Actions (LPM4-01, LPM4-04, LPM4-05)
    def action_to_hd02a(self):
        """Chuyển sang Level HĐ02A: Đối soát dữ liệu"""
        for rec in self:
            rec._set_level_by_code('hd02a', 'Chưa chuẩn dữ liệu', 'Chuyển sang HĐ02A: Bắt đầu đối soát dữ liệu')

    def action_hd02a_set_adjusted(self):
        """HĐ02A: Đã điều chỉnh dữ liệu"""
        for rec in self:
            rec._set_state_by_name('Đã điều chỉnh', 'HĐ02A: Đã điều chỉnh dữ liệu')

    def action_hd02a_set_not_adjusted(self):
        """HĐ02A: Không điều chỉnh dữ liệu"""
        for rec in self:
            rec._set_state_by_name('Không điều chỉnh', 'HĐ02A: Không điều chỉnh dữ liệu')

    def action_hd02a_set_failed(self):
        """HĐ02A: Dữ liệu không đạt đối soát"""
        for rec in self:
            rec._set_state_by_name('Không đạt', 'HĐ02A: Đối soát không đạt')

    def action_cancel_proposal(self):
        """HĐ02B: Hủy đề xuất soạn HĐ khi đối soát không đạt -> Mở wizard nhập lý do"""
        self.ensure_one()
        view_id = self.env.ref('th_lpm4.view_th_lpm4_contract_approval_wizard_form', raise_if_not_found=False)
        return {
            'name': _('Hủy đề xuất soạn Hợp đồng (HĐ02B)'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract.approval.wizard',
            'view_mode': 'form',
            'view_id': view_id.id if view_id else False,
            'views': [(view_id.id if view_id else False, 'form')],
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'default_action_type': 'cancel_proposal'
            }
        }

    def action_to_hd03a(self):
        """Chuyển sang Level HĐ03A: Đồng ý dữ liệu đề xuất soạn HĐ"""
        for rec in self:
            # BR-03: Validation thông tin bắt buộc
            if not rec.th_template_code:
                raise ValidationError(_('Vui lòng điền thông tin Mã mẫu Hợp đồng trước khi đồng ý dữ liệu.'))
            if not rec.th_contract_line_ids:
                raise ValidationError(_('Hợp đồng phải có ít nhất 1 Giảng viên được gán.'))
            rec._set_level_by_code('hd03a', 'Chờ duyệt', 'Chuyển sang HĐ03A: Đồng ý dữ liệu đề xuất soạn HĐ, chờ duyệt')

    def action_open_approval_wizard(self):
        """Mở popup chọn người phê duyệt 2 cấp để chuyển sang HĐ03B"""
        self.ensure_one()
        appr1_default = False
        if self.th_approver_1_id and self.th_approver_1_id.active:
            appr1_default = self.th_approver_1_id.id
        elif self.th_manager_id and self.th_manager_id.active:
            group_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
            if group_mgr and (self.th_manager_id.has_group('th_lpm4.group_lpm4_manager') or self.th_manager_id.has_group('th_lpm4.group_lpm4_admin')):
                appr1_default = self.th_manager_id.id

        appr2_default = self.th_approver_2_id.id if (self.th_approver_2_id and self.th_approver_2_id.active) else False
        view_id = self.env.ref('th_lpm4.view_th_lpm4_contract_approval_wizard_form', raise_if_not_found=False)

        return {
            'name': _('Chọn Người Phê Duyệt Đề Xuất Soạn HĐ'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract.approval.wizard',
            'view_mode': 'form',
            'view_id': view_id.id if view_id else False,
            'views': [(view_id.id if view_id else False, 'form')],
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'default_action_type': 'submit_approval',
                'default_approver_1_id': appr1_default,
                'default_approver_2_id': appr2_default,
            }
        }

    def action_approve_level_1(self):
        """Phê duyệt lần 1: Quản lý nhóm HL"""
        self.ensure_one()
        if self.th_level_code != 'hd03b':
            raise ValidationError(_('Hợp đồng phải ở trạng thái HĐ03B để duyệt.'))
        if self.th_approval_1_state == 'approved':
            raise ValidationError(_('Hợp đồng đã được phê duyệt lần 1.'))
        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_1_id and self.env.user != self.th_approver_1_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 1 được gán (%s).') % self.th_approver_1_id.name)

        self.write({
            'th_approval_1_state': 'approved',
            'th_approval_1_date': fields.Datetime.now(),
        })
        self._set_state_by_name('Phê duyệt lần 1', 'Phê duyệt lần 1 thành công (Quản lý nhóm HL)')

    def action_approve_level_2(self):
        """Phê duyệt lần 2: Quản lý trung tâm HL - CÓ VALIDATION VR-01 TUẦN TỰ"""
        self.ensure_one()
        if self.th_level_code != 'hd03b':
            raise ValidationError(_('Hợp đồng phải ở trạng thái HĐ03B để duyệt.'))

        # VR-01: Chặn phê duyệt lần 2 khi chưa có phê duyệt lần 1!
        if self.th_approval_1_state != 'approved':
            raise ValidationError(_('Hãy thực hiện phê duyệt lần 1 trước.'))
        if self.th_approval_2_state == 'approved':
            raise ValidationError(_('Hợp đồng đã hoàn tất phê duyệt lần 2.'))

        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        if self.th_approver_2_id and self.env.user != self.th_approver_2_id and not is_admin:
            raise UserError(_('Bạn không phải là Người phê duyệt lần 2 được gán (%s).') % self.th_approver_2_id.name)

        self.write({
            'th_approval_2_state': 'approved',
            'th_approval_2_date': fields.Datetime.now(),
        })
        self._set_state_by_name('Hoàn tất phê duyệt', _('Phê duyệt lần 2 thành công (Quản lý TT HL) -> Hoàn tất phê duyệt'))
        self._set_level_by_code('hd04', 'Đang soạn', _('Phê duyệt lần 2 thành công (Quản lý TT HL) -> Tự động chuyển sang Level HĐ04: Soạn Hợp đồng'))

    def action_reject_approval(self):
        """Từ chối duyệt HĐ03B -> Mở wizard nhập lý do từ chối"""
        self.ensure_one()
        if self.th_level_code != 'hd03b':
            raise ValidationError(_('Hợp đồng phải ở trạng thái HĐ03B để từ chối duyệt.'))
        is_admin = self.env.is_admin() or self.env.user.has_group('th_lpm4.group_lpm4_admin')
        is_appr1 = (self.th_approval_1_state != 'approved' and self.th_approver_1_id == self.env.user)
        is_appr2 = (self.th_approval_1_state == 'approved' and self.th_approval_2_state != 'approved' and self.th_approver_2_id == self.env.user)
        if not (is_appr1 or is_appr2 or is_admin):
            raise UserError(_('Bạn không có quyền từ chối phê duyệt ở bước hiện tại.'))

        view_id = self.env.ref('th_lpm4.view_th_lpm4_contract_approval_wizard_form', raise_if_not_found=False)
        return {
            'name': _('Từ chối phê duyệt đề xuất soạn HĐ'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract.approval.wizard',
            'view_mode': 'form',
            'view_id': view_id.id if view_id else False,
            'views': [(view_id.id if view_id else False, 'form')],
            'target': 'new',
            'context': {
                'default_contract_id': self.id,
                'default_action_type': 'reject_approval'
            }
        }

    def action_start_liquidation(self):
        """Khởi động quy trình Thanh lý HĐ (HĐ09A)
        - Dài hạn: Sang HĐ09A với trạng thái 'Hoàn thành TT, chờ BBNTTL'
        - Ngắn hạn: Sang HĐ09A với trạng thái 'Đang soạn'
        """
        for rec in self:
            if rec.th_level_code != 'hd08':
                raise ValidationError(_('Chỉ có thể tiến hành thanh lý khi hợp đồng đang ở Level HĐ08 (Lưu hợp đồng).'))
            
            default_state_name = 'Hoàn thành TT, chờ BBNTTL' if rec.th_contract_type == 'long' else 'Đang soạn'
            rec._set_level_by_code(
                'hd09a', 
                state_name=default_state_name, 
                note=_('Khởi động quy trình Thanh lý hợp đồng (HĐ09A)')
            )
        return True

    def action_create_payment_proposal(self):
        """Tạo phiếu đề xuất thanh toán cho HĐ Dài hạn (TT01)"""
        self.ensure_one()
        if self.th_contract_type != 'long':
            raise UserError(_('Chức năng đề xuất thanh toán này chỉ áp dụng cho Hợp đồng Dài hạn.'))

        payment_vals = {
            'contract_id': self.id,
            'th_primary_assignee_id': self.th_primary_assignee_id.id if self.th_primary_assignee_id else False,
            'th_assignee_1_ids': [(6, 0, self.th_assignee_1_ids.ids)],
            'th_assignee_2_id': self.th_assignee_2_id.id if self.th_assignee_2_id else False,
            'th_manager_id': self.th_manager_id.id if self.th_manager_id else False,
            'th_payment_method': 'bank',
        }
        
        lines_data = []
        for line in self.th_contract_line_ids:
            lines_data.append((0, 0, {
                'th_contract_line_id': line.id,
                'th_lecturer_id': line.th_lecturer_id.id,
                'th_bank_id': line.th_bank_id.id if line.th_bank_id else False,
                'th_contract_value': line.th_contract_value,
                'th_contract_limit': line.th_contract_limit,
                'th_pit_deduction': line.th_pit_deduction,
                'th_total_payment': line.th_total_payment,
                'th_note': line.th_note,
            }))
        payment_vals['th_payment_line_ids'] = lines_data

        payment = self.env['th.lpm4.payment'].create(payment_vals)

        return {
            'name': _('Phiếu đề xuất thanh toán'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.payment',
            'view_mode': 'form',
            'res_id': payment.id,
            'views': [(False, 'form')],
            'target': 'current',
        }

    def action_view_payments(self):
        """Mở trực tiếp màn hình chi tiết Phiếu thanh toán của Hợp đồng"""
        self.ensure_one()
        payment = self.th_payment_ids[:1]
        if payment:
            return {
                'name': _('Phiếu thanh toán: %s') % (payment.display_name or payment.name),
                'type': 'ir.actions.act_window',
                'res_model': 'th.lpm4.payment',
                'view_mode': 'form',
                'res_id': payment.id,
                'target': 'current',
            }
        action = self.env['ir.actions.act_window'].with_context(active_id=self.id)._for_xml_id('th_lpm4.action_th_lpm4_contract_payments')
        action['name'] = _('Phiếu thanh toán thuộc HĐ: %s') % (self.display_name or self.name)
        action['context'] = {
            'active_id': self.id,
            'default_contract_id': self.id,
            'default_project_id': self.project_id.id if self.project_id else False,
        }
        return action

