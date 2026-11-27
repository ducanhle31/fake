# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ThLpm4ReportWizard(models.TransientModel):
    _name = 'th.lpm4.report.wizard'
    _description = 'Wizard Xuất Báo cáo LPM4'

    th_report_type = fields.Selection([
        ('m01', 'Mẫu 01: Tổng quan HĐ Dài hạn theo Nhân sự phụ trách'),
        ('m02', 'Mẫu 02: Chi tiết trạng thái Level HĐ Dài hạn theo Trường'),
        ('m03', 'Mẫu 03: Tổng quan HĐ Ngắn hạn theo Nhân sự phụ trách'),
        ('m04', 'Mẫu 04: Chi tiết Level HĐ Ngắn hạn theo Dòng giải pháp'),
        ('m05', 'Mẫu 05: Chi tiết trạng thái Level Thanh toán Dài hạn theo Trường'),
    ], string='Mẫu báo cáo', default='m01', required=True)

    th_date_from = fields.Date(string='Từ ngày', help='Lọc dữ liệu phát sinh từ ngày')
    th_date_to = fields.Date(string='Đến ngày', help='Lọc dữ liệu phát sinh đến ngày')

    @api.model
    def _get_lpm4_available_origin_ids(self):
        """Lấy toàn bộ danh sách Trường (th.origin) hiện có trong LPM4 (Dài hạn),
        bao gồm cả các Vỏ dự án rỗng chưa có Hợp đồng / Phiếu thanh toán,
        không giới hạn theo phạm vi quản lý của người đăng nhập.
        """
        origin_ids = set()
        if 'th.lpm4.project' in self.env:
            projects = self.env['th.lpm4.project'].sudo().search([
                ('th_program_type', '=', 'long'),
                ('th_origin_id', '!=', False),
            ])
            origin_ids.update(projects.mapped('th_origin_id').ids)

        if 'th.lpm4.contract' in self.env:
            contracts = self.env['th.lpm4.contract'].sudo().search([
                ('th_contract_type', '=', 'long'),
                ('th_units_used_id', '!=', False),
            ])
            origin_ids.update(contracts.mapped('th_units_used_id').ids)

        if 'th.lpm4.payment' in self.env:
            payments = self.env['th.lpm4.payment'].sudo().search([
                ('th_units_used_id', '!=', False),
            ])
            origin_ids.update(payments.mapped('th_units_used_id').ids)

        return list(origin_ids)

    def _default_available_origin_ids(self):
        return self._get_lpm4_available_origin_ids()

    th_available_origin_ids = fields.Many2many(
        'th.origin',
        'th_lpm4_wizard_avail_origin_rel',
        'wizard_id',
        'origin_id',
        default=_default_available_origin_ids,
        string='Đơn vị sử dụng khả dụng trong LPM4'
    )
    th_origin_ids = fields.Many2many(
        'th.origin',
        'th_lpm4_wizard_selected_origin_rel',
        'wizard_id',
        'origin_id',
        string='Đơn vị sử dụng (Trường)',
        domain="[('id', 'in', th_available_origin_ids)]",
        help='Để trống nếu muốn xuất tất cả các trường hiện có trong LPM4'
    )

    @api.model
    def _get_allowed_user_ids(self):
        user = self.env.user
        is_admin = (
            user.id == 1
            or user.has_group('base.group_system')
            or user.has_group('th_lpm4.group_lpm4_admin')
            or user.has_group('th_lpm3.group_lpm3_admin')
        )
        is_center_mgr = (
            (user.has_group('th_lpm4.group_lpm4_manager') and user.has_group('th_lpm4.group_lpm4_view_all'))
            or user.has_group('th_lpm3.group_lpm3_center_manager')
        )
        is_team_mgr = (
            user.has_group('th_lpm4.group_lpm4_manager')
            or user.has_group('th_lpm3.group_lpm3_team_manager')
        )

        if 'th.lpm3.team' not in self.env:
            return []

        team_model = self.env['th.lpm3.team'].sudo()

        if is_admin or is_center_mgr:
            teams = team_model.search([])
        elif is_team_mgr or team_model.search_count([('th_manager_id', '=', user.id)]) > 0:
            teams = team_model.search([('th_manager_id', '=', user.id)])
        else:
            teams = team_model.browse()

        if not teams:
            return []

        team_model.flush_model(['th_member_ids'])
        self.env.cr.execute(
            "SELECT DISTINCT user_id FROM th_lpm3_team_users_rel WHERE team_id IN %s",
            (tuple(teams.ids),)
        )
        raw_member_ids = [r[0] for r in self.env.cr.fetchall()]
        if not raw_member_ids:
            return []

        # Lọc bỏ các tài khoản Admin, Quản lý trung tâm, Quản lý nhóm
        # Chỉ giữ lại nhân viên (chuyên viên) được cấu hình tại LPM3
        g_admin_l4 = self.env.ref('th_lpm4.group_lpm4_admin', raise_if_not_found=False)
        g_admin_l3 = self.env.ref('th_lpm3.group_lpm3_admin', raise_if_not_found=False)
        g_mgr_l4 = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        g_view_all_l4 = self.env.ref('th_lpm4.group_lpm4_view_all', raise_if_not_found=False)
        g_center_l3 = self.env.ref('th_lpm3.group_lpm3_center_manager', raise_if_not_found=False)
        g_team_l3 = self.env.ref('th_lpm3.group_lpm3_team_manager', raise_if_not_found=False)
        g_sys = self.env.ref('base.group_system', raise_if_not_found=False)

        excluded_group_ids = set()
        for g in [g_admin_l4, g_admin_l3, g_mgr_l4, g_view_all_l4, g_center_l3, g_team_l3, g_sys]:
            if g:
                excluded_group_ids.add(g.id)

        all_manager_ids = set(team_model.search([('th_manager_id', '!=', False)]).mapped('th_manager_id').ids)
        all_manager_ids.add(1)
        admin_user = self.env.ref('base.user_admin', raise_if_not_found=False)
        if admin_user:
            all_manager_ids.add(admin_user.id)
        root_user = self.env.ref('base.user_root', raise_if_not_found=False)
        if root_user:
            all_manager_ids.add(root_user.id)

        allowed_ids = []
        members = self.env['res.users'].sudo().browse(raw_member_ids)
        for m in members:
            if m.id in all_manager_ids:
                continue
            if set(m.groups_id.ids) & excluded_group_ids:
                continue
            allowed_ids.append(m.id)

        return allowed_ids

    def _default_allowed_user_ids(self):
        return self._get_allowed_user_ids()

    @api.model
    def default_get(self, fields_list):
        res = super(ThLpm4ReportWizard, self).default_get(fields_list)
        if 'th_available_origin_ids' in fields_list:
            res['th_available_origin_ids'] = [(6, 0, self._get_lpm4_available_origin_ids())]
        if 'th_allowed_user_ids' in fields_list:
            res['th_allowed_user_ids'] = [(6, 0, self._get_allowed_user_ids())]
        return res

    th_allowed_user_ids = fields.Many2many(
        'res.users',
        'th_lpm4_wizard_allowed_users_rel',
        'wizard_id',
        'user_id',
        default=_default_allowed_user_ids,
        string='Nhân sự được phép chọn'
    )
    th_user_ids = fields.Many2many(
        'res.users',
        'th_lpm4_wizard_selected_users_rel',
        'wizard_id',
        'user_id',
        string='Nhân sự phụ trách',
        domain="[('id', 'in', th_allowed_user_ids)]",
        help='Để trống nếu muốn xuất tất cả nhân sự phụ trách được phân quyền'
    )

    @api.onchange('th_report_type')
    def _onchange_report_type(self):
        if self.th_report_type in ('m03', 'm04'):
            self.th_origin_ids = [(5, 0, 0)]

    @api.onchange('th_date_from', 'th_date_to')
    def _onchange_date_range(self):
        if self.th_date_from and self.th_date_to and self.th_date_from > self.th_date_to:
            return {
                'warning': {
                    'title': _('Khoảng thời gian không hợp lệ'),
                    'message': _('Khoảng thời gian không hợp lệ: Ngày bắt đầu không thể sau ngày kết thúc. Vui lòng kiểm tra lại.'),
                }
            }

    @api.constrains('th_date_from', 'th_date_to')
    def _check_date_range(self):
        for rec in self:
            if rec.th_date_from and rec.th_date_to and rec.th_date_from > rec.th_date_to:
                raise UserError(_('Khoảng thời gian không hợp lệ: Ngày bắt đầu không thể sau ngày kết thúc. Vui lòng kiểm tra lại.'))

    def action_print_xlsx_report(self):
        """Gọi action in báo cáo XLSX tương ứng"""
        self.ensure_one()
        if self.th_date_from and self.th_date_to and self.th_date_from > self.th_date_to:
            raise UserError(_('Khoảng thời gian không hợp lệ: Ngày bắt đầu không thể sau ngày kết thúc. Vui lòng kiểm tra lại.'))
        return self.env.ref('th_lpm4.action_report_lpm4_xlsx').report_action(self)

