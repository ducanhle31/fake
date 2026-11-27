# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ThLpm4ContractApprovalWizard(models.TransientModel):
    _name = 'th.lpm4.contract.approval.wizard'
    _description = 'Wizard Thao tác Phê duyệt / Hủy Đề xuất HĐ'

    @api.model
    def _default_contract_id(self):
        return self.env.context.get('default_contract_id') or self.env.context.get('active_id')

    @api.model
    def default_get(self, fields_list):
        res = super(ThLpm4ContractApprovalWizard, self).default_get(fields_list)
        if 'th_action_type' in fields_list and not res.get('th_action_type'):
            res['th_action_type'] = self.env.context.get('default_th_action_type') or self.env.context.get('default_action_type')
        if 'th_approver_1_id' in fields_list and not res.get('th_approver_1_id'):
            res['th_approver_1_id'] = self.env.context.get('default_th_approver_1_id') or self.env.context.get('default_approver_1_id')
        if 'th_approver_2_id' in fields_list and not res.get('th_approver_2_id'):
            res['th_approver_2_id'] = self.env.context.get('default_th_approver_2_id') or self.env.context.get('default_approver_2_id')
        return res

    contract_id = fields.Many2one(
        'th.lpm4.contract',
        string='Hợp đồng',
        required=True,
        readonly=True,
        default=_default_contract_id
    )
    th_action_type = fields.Selection([
        ('submit_approval', 'Trình phê duyệt'),
        ('reject_approval', 'Từ chối phê duyệt'),
        ('cancel_proposal', 'Hủy đề xuất')
    ], string='Hành động', required=True)

    def _get_approver_1_domain(self):
        g_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        g_admin = self.env.ref('th_lpm4.group_lpm4_admin', raise_if_not_found=False)
        groups = [g for g in [g_mgr, g_admin] if g]
        if groups:
            return [('groups_id', 'in', [g.id for g in groups]), ('share', '=', False)]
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

    # Chọn người duyệt khi trình duyệt: chỉ lọc những người dùng có quyền tương ứng
    th_approver_1_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt lần 1 (QL Nhóm HL)',
        domain=lambda self: self._get_approver_1_domain()
    )
    th_approver_2_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt lần 2 (QL Trung tâm HL)',
        domain=lambda self: self._get_approver_2_domain()
    )

    # Lý do khi từ chối hoặc hủy
    th_reason = fields.Text(string='Lý do', help='Bắt buộc khi hủy hoặc từ chối duyệt')

    def action_confirm(self):
        self.ensure_one()
        contract = self.contract_id or (self.env['th.lpm4.contract'].browse(self.env.context.get('active_id')) if self.env.context.get('active_id') else False)
        if not contract:
            raise ValidationError(_('Không tìm thấy thông tin Hợp đồng cần thao tác.'))

        if self.th_action_type == 'submit_approval':
            if not self.th_approver_1_id or not self.th_approver_2_id:
                raise ValidationError(_('Vui lòng chọn đầy đủ người phê duyệt lần 1 và lần 2.'))
            if self.th_approver_1_id == self.th_approver_2_id:
                raise ValidationError(_('Người phê duyệt lần 1 và lần 2 phải là 2 người khác nhau.'))

            # Kiểm tra phân quyền hợp lệ của người duyệt
            g_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
            if g_mgr and not (self.th_approver_1_id.has_group('th_lpm4.group_lpm4_manager') or self.th_approver_1_id.has_group('th_lpm4.group_lpm4_admin')):
                raise ValidationError(_('Người phê duyệt lần 1 (%s) phải có quyền Quản lý (LPM4).') % self.th_approver_1_id.name)

            is_appr2_valid = (
                self.th_approver_2_id.has_group('th_lpm4.group_lpm4_admin')
                or (self.th_approver_2_id.has_group('th_lpm4.group_lpm4_manager') and self.th_approver_2_id.has_group('th_lpm4.group_lpm4_view_all'))
            )
            if g_mgr and not is_appr2_valid:
                raise ValidationError(_('Người phê duyệt lần 2 (%s) phải có quyền Quản lý + tích "LPM4 - Xem tất cả" (hoặc Admin).') % self.th_approver_2_id.name)

            lvl_hd03b = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'hd03b'),
                ('th_program_type', '=', contract.th_contract_type)
            ], limit=1) or self.env['th.lpm4.level'].search([('th_code', '=', 'hd03b')], limit=1)

            st_chua_xu_ly = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', lvl_hd03b.id),
                ('name', '=ilike', 'Chưa xử lý')
            ], limit=1)

            contract.with_context(skip_auto_hd03b=True).write({
                'th_approver_1_id': self.th_approver_1_id.id,
                'th_approver_2_id': self.th_approver_2_id.id,
                'th_level_id': lvl_hd03b.id if lvl_hd03b else False,
                'th_level_state_id': st_chua_xu_ly.id if st_chua_xu_ly else False,
                'th_approval_1_state': 'pending',
                'th_approval_2_state': 'pending',
                'th_approval_1_date': False,
                'th_approval_2_date': False,
                'th_reject_reason': False,
            })
            contract._log_level_change(
                _('Trình duyệt 2 cấp thành công: Lần 1 (%s), Lần 2 (%s) -> Chuyển sang Level HĐ03B') % (self.th_approver_1_id.name, self.th_approver_2_id.name)
            )

        elif self.th_action_type == 'reject_approval':
            if not self.th_reason:
                raise ValidationError(_('Vui lòng nhập lý do từ chối phê duyệt.'))
            contract.write({
                'th_reject_reason': self.th_reason,
            })
            contract._set_state_by_name('Không duyệt')
            if contract.th_approval_1_state == 'pending':
                contract.th_approval_1_state = 'rejected'
                contract.th_approval_1_date = fields.Datetime.now()
            elif contract.th_approval_2_state == 'pending':
                contract.th_approval_2_state = 'rejected'
                contract.th_approval_2_date = fields.Datetime.now()

            contract._log_level_change(_('Không duyệt đề xuất soạn HĐ. Lý do: %s') % self.th_reason)

            # BR-06: Dữ liệu được đồng bộ về LPM3 với trạng thái "Đóng"
            self._sync_close_to_lpm3(contract, _('Từ chối duyệt HĐ: %s') % self.th_reason)

        elif self.th_action_type == 'cancel_proposal':
            if not self.th_reason:
                raise ValidationError(_('Vui lòng nhập lý do hủy đề xuất.'))
            contract.write({
                'th_reject_reason': self.th_reason,
            })
            contract._set_level_by_code('hd02b', 'Hủy đề xuất', _('Hủy đề xuất soạn HĐ (HĐ02B). Lý do: %s') % self.th_reason)

            # BR-07: Dữ liệu được đồng bộ ngược về GV3 - LPM3 với trạng thái "Đóng"
            self._sync_close_to_lpm3(contract, _('Hủy đề xuất soạn HĐ: %s') % self.th_reason)

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def _sync_close_to_lpm3(self, contract, reason):
        """Đồng bộ trạng thái đóng cơ hội về LPM3 theo BR-06 và BR-07"""
        contract._sync_close_to_lpm3(reason)
