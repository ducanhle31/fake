# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ThLpm4PaymentApprovalWizard(models.TransientModel):
    _name = 'th.lpm4.payment.approval.wizard'
    _description = 'Wizard Trình duyệt 4 cấp / Từ chối duyệt Đề xuất Thanh toán'

    @api.model
    def _default_payment_id(self):
        return self.env.context.get('default_payment_id') or self.env.context.get('active_id')

    @api.model
    def default_get(self, fields_list):
        res = super(ThLpm4PaymentApprovalWizard, self).default_get(fields_list)
        if 'th_action_type' in fields_list:
            ctx_action = self.env.context.get('default_th_action_type') or self.env.context.get('default_action_type')
            if ctx_action:
                res['th_action_type'] = ctx_action
            elif not res.get('th_action_type'):
                res['th_action_type'] = 'submit_approval'
        for i in range(1, 5):
            fname = f'th_approver_{i}_id'
            old_fname = f'approver_{i}_id'
            if fname in fields_list and not res.get(fname):
                res[fname] = self.env.context.get(f'default_{fname}') or self.env.context.get(f'default_{old_fname}')
        return res

    payment_id = fields.Many2one(
        'th.lpm4.payment',
        string='Phiếu thanh toán',
        required=True,
        readonly=True,
        default=_default_payment_id
    )
    th_action_type = fields.Selection([
        ('submit_approval', 'Trình phê duyệt'),
        ('reject_approval', 'Từ chối phê duyệt'),
    ], string='Hành động', required=True, default='submit_approval')

    def _get_team_manager_domain(self):
        g_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
        g_admin = self.env.ref('th_lpm4.group_lpm4_admin', raise_if_not_found=False)
        groups = [g for g in [g_mgr, g_admin] if g]
        if groups:
            return [('groups_id', 'in', [g.id for g in groups]), ('share', '=', False)]
        return [('share', '=', False)]

    def _get_center_manager_domain(self):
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

    # 4 cấp duyệt
    th_approver_1_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt Lần 1 (Nhóm HL)',
        domain=lambda self: self._get_team_manager_domain()
    )
    th_approver_2_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt Lần 2 (Nhóm KT)',
        domain=lambda self: self._get_team_manager_domain()
    )
    th_approver_3_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt Lần 3 (Xác nhận HL)',
        domain=lambda self: self._get_center_manager_domain()
    )
    th_approver_4_id = fields.Many2one(
        'res.users',
        string='Người phê duyệt Lần 4 (Xác nhận KT)',
        domain=lambda self: self._get_center_manager_domain()
    )

    th_reason = fields.Text(string='Lý do từ chối', help='Bắt buộc khi từ chối duyệt')

    def action_confirm(self):
        self.ensure_one()
        payment = self.payment_id or (self.env['th.lpm4.payment'].browse(self.env.context.get('active_id')) if self.env.context.get('active_id') else False)
        if not payment:
            raise ValidationError(_('Không tìm thấy Phiếu thanh toán tương ứng.'))

        if self.th_action_type == 'submit_approval':
            if not (self.th_approver_1_id and self.th_approver_2_id and self.th_approver_3_id and self.th_approver_4_id):
                raise ValidationError(_('Vui lòng chọn đầy đủ cả 4 người phê duyệt trước khi trình duyệt.'))

            g_mgr = self.env.ref('th_lpm4.group_lpm4_manager', raise_if_not_found=False)
            if g_mgr:
                for idx, appr in [(1, self.th_approver_1_id), (2, self.th_approver_2_id)]:
                    if not (appr.has_group('th_lpm4.group_lpm4_manager') or appr.has_group('th_lpm4.group_lpm4_admin')):
                        raise ValidationError(_('Người phê duyệt Lần %s (%s) phải có quyền Quản lý (LPM4).') % (idx, appr.name))
                for idx, appr in [(3, self.th_approver_3_id), (4, self.th_approver_4_id)]:
                    is_valid = appr.has_group('th_lpm4.group_lpm4_admin') or (
                        appr.has_group('th_lpm4.group_lpm4_manager') and appr.has_group('th_lpm4.group_lpm4_view_all')
                    )
                    if not is_valid:
                        raise ValidationError(_('Người phê duyệt Lần %s (%s) phải có quyền Quản lý + tích "LPM4 - Xem tất cả" (hoặc Admin).') % (idx, appr.name))

            # Tìm Level TT04
            tt04_lvl = self.env['th.lpm4.level'].search([
                ('th_code', '=', 'tt04'),
                ('th_program_type', '=', 'payment_long')
            ], limit=1)
            tt04_st = self.env['th.lpm4.level.state'].search([
                ('th_level_id', '=', tt04_lvl.id if tt04_lvl else False),
                ('name', '=ilike', 'Chưa xử lý')
            ], limit=1)

            payment.with_context(force_level_change=True).write({
                'th_approver_1_id': self.th_approver_1_id.id,
                'th_approver_2_id': self.th_approver_2_id.id,
                'th_approver_3_id': self.th_approver_3_id.id,
                'th_approver_4_id': self.th_approver_4_id.id,
                'th_approval_1_state': 'pending',
                'th_approval_2_state': 'pending',
                'th_approval_3_state': 'pending',
                'th_approval_4_state': 'pending',
                'th_approval_1_date': False,
                'th_approval_2_date': False,
                'th_approval_3_date': False,
                'th_approval_4_date': False,
                'th_level_id': tt04_lvl.id if tt04_lvl else payment.th_level_id.id,
                'th_level_state_id': tt04_st.id if tt04_st else payment.th_level_state_id.id,
                'th_level_date': fields.Datetime.now(),
                'th_reject_reason': False,
            })

            self.env['th.lpm4.level.history'].sudo().create({
                'th_payment_id': payment.id,
                'th_old_level': 'TT03',
                'th_new_level': 'TT04',
                'th_old_state': 'Chờ duyệt',
                'th_new_state': 'Chưa xử lý',
                'th_note': _('Trình phê duyệt 4 cấp: L1 (%s), L2 (%s), L3 (%s), L4 (%s)') % (
                    self.th_approver_1_id.name, self.th_approver_2_id.name,
                    self.th_approver_3_id.name, self.th_approver_4_id.name
                ),
            })

        elif self.th_action_type == 'reject_approval':
            if not self.th_reason or not self.th_reason.strip():
                raise ValidationError(_('Vui lòng nhập lý do từ chối phê duyệt.'))

            now = fields.Datetime.now()
            vals = {'th_reject_reason': self.th_reason}
            if payment.th_approval_1_state != 'approved':
                vals['th_approval_1_state'] = 'rejected'
                vals['th_approval_1_date'] = now
            elif payment.th_approval_2_state != 'approved':
                vals['th_approval_2_state'] = 'rejected'
                vals['th_approval_2_date'] = now
            elif payment.th_approval_3_state != 'approved':
                vals['th_approval_3_state'] = 'rejected'
                vals['th_approval_3_date'] = now
            elif payment.th_approval_4_state != 'approved':
                vals['th_approval_4_state'] = 'rejected'
                vals['th_approval_4_date'] = now

            payment.write(vals)
            payment._set_state_by_name('Không duyệt', _('Từ chối duyệt: %s') % self.th_reason)

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
