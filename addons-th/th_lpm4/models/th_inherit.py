# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


def _get_user_lpm_effective_role(user, module_key):
    """Xác định cấp quyền cao nhất (Effective Role) của user tại LPM3 hoặc LPM4.
    Trả về tuple: (role_code, role_label)
    """
    if not user:
        return False, _('Chưa gán nhân sự')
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


def _build_error_notification(message):
    return {
        'type': 'ir.actions.client',
        'tag': 'display_notification',
        'params': {
            'title': _('Đề xuất thất bại'),
            'message': message,
            'type': 'danger',
            'sticky': True,
        }
    }


def _validate_lpm3_to_lpm4_personnel(opp, contract=False):
    """Kiểm tra chặt chẽ điều kiện nhân sự & phân quyền đồng nhất giữa LPM3 và LPM4 (Phương án A):
    1. Không được để trống Người phụ trách 01 và Người quản lý.
    2. Người thao tác và tất cả nhân sự được gán phải có quyền tại LPM4.
    3. Quyền tại LPM3 và LPM4 của nhân sự phải thống nhất 1-1.
    4. Đúng vai trò từng vị trí:
       - Người phụ trách 01: Bắt buộc là 'Nhân viên 01' (Quản lý không được tự gán vào Người phụ trách 01).
       - Người quản lý: Bắt buộc thuộc cấp Quản lý ('Quản lý nhóm', 'Quản lý trung tâm', 'Admin').
       - Người phụ trách 02 (nếu có): Bắt buộc là 'Nhân viên 02 (Chỉ xem)'.
    """
    # 0. Kiểm tra tài khoản đang bấm nút thao tác
    if not opp.env.is_superuser():
        curr_user = opp.env.user
        curr_r3, curr_l3 = _get_user_lpm_effective_role(curr_user, 'lpm3')
        curr_r4, curr_l4 = _get_user_lpm_effective_role(curr_user, 'lpm4')
        if not curr_r4:
            return _build_error_notification(
                _('Tài khoản thực hiện thao tác (%s) chưa được phân quyền tại phân hệ LPM4. Vui lòng cấp quyền trước khi chuyển dữ liệu.') % (curr_user.name or '')
            )
        if curr_r3 and curr_r3 != curr_r4:
            return _build_error_notification(
                _('Không đồng nhất phân quyền: Tài khoản thao tác (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4. Hai phân hệ bắt buộc phải thống nhất về quyền.') % (curr_user.name or '', curr_l3, curr_l4)
            )

    resp_01 = contract.th_primary_assignee_id if (contract and contract.th_primary_assignee_id) else opp.th_responsible_01_id
    manager = contract.th_manager_id if (contract and contract.th_manager_id) else opp.th_manager_id
    resp_02 = contract.th_assignee_2_id if (contract and contract.th_assignee_2_id) else opp.th_responsible_02_id

    # 1. Kiểm tra bắt buộc không được để trống Người phụ trách 01 và Người quản lý
    if not resp_01 and not manager:
        return _build_error_notification(
            _('Cơ hội chưa có thông tin "Người phụ trách 01" và "Người quản lý" tại LPM3. Vui lòng gán đầy đủ trước khi chuyển sang LPM4.')
        )
    if not resp_01:
        return _build_error_notification(
            _('Cơ hội chưa được gán "Người phụ trách 01" tại LPM3. Vui lòng gán Người phụ trách 01 trước khi chuyển sang LPM4.')
        )
    if not manager:
        return _build_error_notification(
            _('Cơ hội chưa có thông tin "Người quản lý" tại LPM3. Vui lòng gán Người quản lý trước khi chuyển sang LPM4.')
        )

    # 2. Kiểm tra Người phụ trách 01 (Phương án A: Bắt buộc đúng role Nhân viên 01 & đồng nhất LPM3 - LPM4)
    r1_lpm3_code, r1_lpm3_label = _get_user_lpm_effective_role(resp_01, 'lpm3')
    r1_lpm4_code, r1_lpm4_label = _get_user_lpm_effective_role(resp_01, 'lpm4')
    if not r1_lpm4_code:
        return _build_error_notification(
            _('Người phụ trách 01 (%s) chưa được phân quyền tại phân hệ LPM4. Vui lòng cấp quyền trước khi chuyển sang LPM4.') % (resp_01.name or '')
        )
    if r1_lpm3_code != r1_lpm4_code:
        return _build_error_notification(
            _('Không đồng nhất phân quyền: Người phụ trách 01 (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4. Hai phân hệ bắt buộc phải thống nhất về quyền.') % (resp_01.name or '', r1_lpm3_label, r1_lpm4_label)
        )
    if r1_lpm4_code != 'employee_01':
        return _build_error_notification(
            _('Sai vai trò phân công: Người phụ trách 01 (%s) đang có quyền "%s". Vị trí Người phụ trách 01 bắt buộc phải là "Nhân viên 01" (Quản lý hoặc Nhân viên 02 không được gán làm Người phụ trách 01).') % (resp_01.name or '', r1_lpm4_label)
        )

    # Nếu chuyển sang Phiếu thanh toán và trên Hợp đồng có nhiều Người phụ trách 01 trong th_assignee_1_ids
    if contract and contract.th_assignee_1_ids:
        for assignee in contract.th_assignee_1_ids:
            a3_code, a3_label = _get_user_lpm_effective_role(assignee, 'lpm3')
            a4_code, a4_label = _get_user_lpm_effective_role(assignee, 'lpm4')
            if not a4_code:
                return _build_error_notification(
                    _('Người phụ trách 01 (%s) chưa được phân quyền tại phân hệ LPM4. Vui lòng cấp quyền trước khi chuyển sang LPM4.') % (assignee.name or '')
                )
            if a3_code != a4_code:
                return _build_error_notification(
                    _('Không đồng nhất phân quyền: Người phụ trách 01 (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4. Hai phân hệ bắt buộc phải thống nhất về quyền.') % (assignee.name or '', a3_label, a4_label)
                )
            if a4_code != 'employee_01':
                return _build_error_notification(
                    _('Sai vai trò phân công: Người phụ trách 01 (%s) đang có quyền "%s". Vị trí Người phụ trách 01 bắt buộc phải là "Nhân viên 01".') % (assignee.name or '', a4_label)
                )

    # 3. Kiểm tra Người quản lý (Bắt buộc thuộc nhóm Quản lý & đồng nhất LPM3 - LPM4)
    mgr_lpm3_code, mgr_lpm3_label = _get_user_lpm_effective_role(manager, 'lpm3')
    mgr_lpm4_code, mgr_lpm4_label = _get_user_lpm_effective_role(manager, 'lpm4')
    if not mgr_lpm4_code:
        return _build_error_notification(
            _('Người quản lý (%s) chưa được phân quyền tại phân hệ LPM4. Vui lòng cấp quyền trước khi chuyển sang LPM4.') % (manager.name or '')
        )
    if mgr_lpm3_code != mgr_lpm4_code:
        return _build_error_notification(
            _('Không đồng nhất phân quyền: Người quản lý (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4. Hai phân hệ bắt buộc phải thống nhất về quyền.') % (manager.name or '', mgr_lpm3_label, mgr_lpm4_label)
        )
    if mgr_lpm4_code not in ('manager', 'team_manager', 'center_manager', 'admin'):
        return _build_error_notification(
            _('Sai vai trò phân công: Người quản lý (%s) đang có quyền "%s", không có quyền Quản lý tại LPM4.') % (manager.name or '', mgr_lpm4_label)
        )

    # 4. Kiểm tra Người phụ trách 02 (Nếu có gán: bắt buộc có quyền LPM4, đồng nhất LPM3 - LPM4 và đúng role Nhân viên 02)
    if resp_02:
        r2_lpm3_code, r2_lpm3_label = _get_user_lpm_effective_role(resp_02, 'lpm3')
        r2_lpm4_code, r2_lpm4_label = _get_user_lpm_effective_role(resp_02, 'lpm4')
        if not r2_lpm4_code:
            return _build_error_notification(
                _('Người phụ trách 02 (%s) chưa được phân quyền tại phân hệ LPM4. Vui lòng cấp quyền trước khi chuyển sang LPM4.') % (resp_02.name or '')
            )
        if r2_lpm3_code != r2_lpm4_code:
            return _build_error_notification(
                _('Không đồng nhất phân quyền: Người phụ trách 02 (%s) đang có quyền "%s" tại LPM3 nhưng lại có quyền "%s" tại LPM4. Hai phân hệ bắt buộc phải thống nhất về quyền.') % (resp_02.name or '', r2_lpm3_label, r2_lpm4_label)
            )
        if r2_lpm4_code != 'employee_02':
            return _build_error_notification(
                _('Sai vai trò phân công: Người phụ trách 02 (%s) đang có quyền "%s". Vị trí Người phụ trách 02 bắt buộc phải là "Nhân viên 02 (Chỉ xem)".') % (resp_02.name or '', r2_lpm4_label)
            )

    return None


class ThLpm3LongOpportunityInherit(models.Model):
    _inherit = 'th.lpm3.long.opportunity'

    th_contract_id = fields.Many2one('th.lpm4.contract', string='Hợp đồng LPM4', readonly=True)
    th_payment_id = fields.Many2one('th.lpm4.payment', string='Phiếu thanh toán LPM4', readonly=True)

    def action_create_contract_proposal(self):
        """Tạo Đề xuất soạn HĐ LPM4 cho Cơ hội dài hạn khi đạt Thẩm định - Chỉ thông báo, không chuyển view"""
        self.ensure_one()
        contract_model = self.env['th.lpm4.contract']

        # 1. Kiểm tra Hợp đồng đã tồn tại hay chưa
        existing_contract = self.th_contract_id or contract_model.search([('opportunity_id', '=', self.id)], limit=1)
        if existing_contract:
            self.th_contract_id = existing_contract.id
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đã tồn tại HĐ'),
                    'message': _('Cơ hội này đã được đề xuất HĐ trước đó. Mã HĐ: %s.') % (existing_contract.name or existing_contract.th_contract_code or ''),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # 2. Kiểm tra điều kiện Giảng viên
        if not self.th_lecturer_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội chưa có thông tin Giảng viên.'),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 3. Kiểm tra điều kiện Level (phải đạt GV3)
        if self.th_level_code != 'gv3':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội chưa đạt trạng thái Đồng ý HĐ / Đạt thẩm định (Level GV3). Trạng thái hiện tại: %s.') % (self.th_level_id.display_name if self.th_level_id else (self.th_level_code or '')),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 4. Kiểm tra chặt chẽ Người phụ trách 01, Người quản lý, Người phụ trách 02 và đồng nhất quyền LPM3 - LPM4
        personnel_error = _validate_lpm3_to_lpm4_personnel(self)
        if personnel_error:
            return personnel_error

        try:
            # Thu thập danh sách giảng viên chính (chỉ GV chính mới ký HĐ và tính tiền)
            lines_data = [(0, 0, {
                'th_lecturer_id': self.th_lecturer_id.id,
            })]
            # Thu thập danh sách GV phụ từ thẩm định (chỉ hiển thị tham khảo, không tính tiền/không ký HĐ)
            sub_lecturer_ids = []
            latest_assessment = self.th_assessment_id[:1]
            if latest_assessment and latest_assessment.th_sub_lecturer_ids:
                for sub in latest_assessment.th_sub_lecturer_ids:
                    if sub.th_lecturer_id and sub.th_lecturer_id.id != self.th_lecturer_id.id:
                        sub_lecturer_ids.append(sub.th_lecturer_id.id)

            source_course = getattr(self.th_course_id, 'th_source_course_id', getattr(self.th_course_id, 'source_course_id', False))
            project = getattr(self.th_course_id, 'th_project_id', getattr(self.th_course_id, 'project_id', False))
            source_project = getattr(project, 'th_source_project_id', getattr(project, 'source_project_id', False))
            lpm4_proj = False
            if source_project:
                lpm4_proj = self.env['th.lpm4.project'].sudo().search([('th_source_project_id', '=', source_project.id)], limit=1)
                if not lpm4_proj:
                    lpm4_proj = self.env['th.lpm4.project'].sudo().create({'th_source_project_id': source_project.id})

            vals = {
                'th_contract_type': 'long',
                'th_level_id': 'hd01',
                'opportunity_id': self.id,
                'project_id': lpm4_proj.id if lpm4_proj else False,
                'th_source_project_id': source_project.id if source_project else False,
                'th_source_course_id': source_course.id if source_course else False,
                'th_template_code': 'HD-MAU-DH',
                'th_aum_code': self.th_aum_code,
                'th_units_used_id': self.th_origin_id.id if self.th_origin_id else False,
                'th_major_ids': [(6, 0, self.th_major_ids.ids)],
                'th_subject_code': getattr(source_course, 'th_default_code', getattr(source_course, 'th_course_code', getattr(source_course, 'th_term_code', ''))) if source_course else '',
                'th_subject_name': self.th_subject_name,
                'th_number_of_credits': self.th_credit,
                'th_category': getattr(source_course, 'th_type', False) if source_course else False,
                'th_production_standard_id': getattr(getattr(source_course, 'th_production_standard_id', False), 'id', False) if source_course else False,
                'th_proposed_cost': getattr(source_course, 'th_object_costs', 0.0) if source_course else 0.0,
                'th_primary_assignee_id': self.th_responsible_01_id.id,
                'th_assignee_1_ids': [(4, self.th_responsible_01_id.id)],
                'th_manager_id': self.th_manager_id.id if self.th_manager_id else False,
                'th_assignee_2_id': self.th_responsible_02_id.id if self.th_responsible_02_id else False,
                'th_contract_line_ids': lines_data,
                'th_sub_lecturer_ids': [(6, 0, sub_lecturer_ids)] if sub_lecturer_ids else False,
            }

            contract = contract_model.create(vals)
            self.th_contract_id = contract.id

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thành công'),
                    'message': _('Đề xuất soạn HĐ thành công! Mã HĐ: %s.') % (contract.name or contract.th_contract_code or ''),
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Lỗi khi tạo đề xuất HĐ: %s') % str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_open_lpm4_contract(self):
        """Mở Hợp đồng LPM4 từ Smart button"""
        self.ensure_one()
        if not self.th_contract_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Thông báo'),
                    'message': _('Chưa có hợp đồng LPM4 nào cho cơ hội này.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'name': _('Hợp đồng Giảng viên LPM4'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract',
            'res_id': self.th_contract_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_create_payment_proposal(self):
        """Tạo Phiếu đề xuất thanh toán LPM4 (TT01) từ Cơ hội Dài hạn khi đạt GV6 - Chỉ thông báo, không chuyển view"""
        self.ensure_one()
        payment_model = self.env['th.lpm4.payment']
        contract_model = self.env['th.lpm4.contract']

        # 1. Kiểm tra đã có phiếu thanh toán chưa
        existing_payment = self.th_payment_id
        if not existing_payment and self.th_contract_id:
            existing_payment = payment_model.search([('contract_id', '=', self.th_contract_id.id)], limit=1)
        if not existing_payment:
            existing_payment = payment_model.search([('opportunity_id', '=', self.id)], limit=1)

        if existing_payment:
            self.th_payment_id = existing_payment.id
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đã tồn tại phiếu TT'),
                    'message': _('Cơ hội này đã được đề xuất thanh toán trước đó. Mã phiếu TT: %s.') % (existing_payment.name or ''),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # 2. Kiểm tra điều kiện Level (phải đạt GV6)
        if self.th_level_code != 'gv6':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội chưa đạt trạng thái Đã sản xuất (Level GV6). Trạng thái hiện tại: %s.') % (self.th_level_id.display_name if self.th_level_id else (self.th_level_code or '')),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 3. Kiểm tra Hợp đồng liên kết
        contract = self.th_contract_id or contract_model.search([('opportunity_id', '=', self.id)], limit=1)
        if not contract:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội này chưa có Hợp đồng LPM4 liên kết để thực hiện thanh toán. Vui lòng tạo Hợp đồng trước.'),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 4. Kiểm tra chặt chẽ Người phụ trách 01, Người quản lý, Người phụ trách 02 và đồng nhất quyền LPM3 - LPM4
        personnel_error = _validate_lpm3_to_lpm4_personnel(self, contract=contract)
        if personnel_error:
            return personnel_error

        try:
            # Khởi tạo Phiếu đề xuất thanh toán TT01
            payment_vals = {
                'contract_id': contract.id,
                'th_primary_assignee_id': contract.th_primary_assignee_id.id if contract.th_primary_assignee_id else (self.th_responsible_01_id.id if self.th_responsible_01_id else False),
                'th_assignee_1_ids': [(6, 0, contract.th_assignee_1_ids.ids)] if contract.th_assignee_1_ids else ([(4, self.th_responsible_01_id.id)] if self.th_responsible_01_id else False),
                'th_assignee_2_id': contract.th_assignee_2_id.id if contract.th_assignee_2_id else (self.th_responsible_02_id.id if self.th_responsible_02_id else False),
                'th_manager_id': contract.th_manager_id.id if contract.th_manager_id else (self.th_manager_id.id if self.th_manager_id else False),
                'th_payment_method': 'bank',
            }

            # Sao chép các dòng giảng viên từ Hợp đồng sang Phiếu thanh toán
            lines_data = []
            if contract.th_contract_line_ids:
                for line in contract.th_contract_line_ids:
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
            else:
                lines_data.append((0, 0, {
                    'th_lecturer_id': self.th_lecturer_id.id,
                }))
            payment_vals['th_payment_line_ids'] = lines_data

            payment = payment_model.create(payment_vals)
            self.th_payment_id = payment.id

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thành công'),
                    'message': _('Đề xuất thanh toán thành công! Mã phiếu TT: %s.') % (payment.name or ''),
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Lỗi khi tạo đề xuất thanh toán: %s') % str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_open_lpm4_payment(self):
        """Mở Phiếu thanh toán LPM4 từ Smart button"""
        self.ensure_one()
        if not self.th_payment_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Thông báo'),
                    'message': _('Chưa có phiếu thanh toán LPM4 nào cho cơ hội này.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'name': _('Phiếu thanh toán Giảng viên LPM4'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.payment',
            'res_id': self.th_payment_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


class ThLpm3ShortOpportunityInherit(models.Model):
    _inherit = 'th.lpm3.short.opportunity'

    th_contract_id = fields.Many2one('th.lpm4.contract', string='Hợp đồng LPM4', readonly=True)

    def action_create_contract_proposal(self):
        """Tạo Đề xuất soạn HĐ LPM4 cho Cơ hội ngắn hạn khi đạt Thẩm định - Chỉ thông báo, không chuyển view"""
        self.ensure_one()
        contract_model = self.env['th.lpm4.contract']

        # 1. Kiểm tra Hợp đồng đã tồn tại hay chưa
        existing_contract = self.th_contract_id or contract_model.search([('short_opportunity_id', '=', self.id)], limit=1)
        if existing_contract:
            self.th_contract_id = existing_contract.id
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đã tồn tại HĐ'),
                    'message': _('Cơ hội này đã được đề xuất HĐ trước đó. Mã HĐ: %s.') % (existing_contract.name or existing_contract.th_contract_code or ''),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # 2. Kiểm tra điều kiện Giảng viên
        if not self.th_lecturer_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội chưa có thông tin Giảng viên.'),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 3. Kiểm tra điều kiện Level (phải đạt GV3)
        if self.th_level_code != 'gv3':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Cơ hội chưa đạt trạng thái Đồng ý HĐ / Đạt thẩm định (Level GV3). Trạng thái hiện tại: %s.') % (self.th_level_id.display_name if self.th_level_id else (self.th_level_code or '')),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 4. Kiểm tra thông tin bắt buộc Dòng giải pháp / Bộ môn
        if not self.th_solution_line_id or not self.th_subject_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Vui lòng chọn đầy đủ thông tin Dòng giải pháp và Bộ môn trước khi đề xuất soạn HĐ.'),
                    'type': 'danger',
                    'sticky': True,
                }
            }

        # 5. Kiểm tra chặt chẽ Người phụ trách 01, Người quản lý, Người phụ trách 02 và đồng nhất quyền LPM3 - LPM4
        personnel_error = _validate_lpm3_to_lpm4_personnel(self)
        if personnel_error:
            return personnel_error

        try:
            short_course = False
            if self.th_subject_id and self.th_solution_line_id:
                short_course = self.env['th.lpm3.short.course'].search([
                    ('th_subject_id', '=', self.th_subject_id.id),
                    ('th_solution_line_id', '=', self.th_solution_line_id.id)
                ], limit=1)
            if not short_course and self.th_subject_id:
                short_course = self.env['th.lpm3.short.course'].search([
                    ('th_subject_id', '=', self.th_subject_id.id)
                ], limit=1)

            source_course = getattr(short_course, 'th_source_course_id', getattr(short_course, 'source_course_id', False)) if short_course else False
            short_proj = getattr(short_course, 'th_project_id', getattr(short_course, 'project_id', False)) if short_course else False
            source_project = getattr(short_proj, 'th_source_project_id', getattr(short_proj, 'source_project_id', False)) if short_proj else False
            lpm4_proj = False
            if source_project:
                lpm4_proj = self.env['th.lpm4.project'].sudo().search([('th_source_project_id', '=', source_project.id)], limit=1)
                if not lpm4_proj:
                    lpm4_proj = self.env['th.lpm4.project'].sudo().create({'th_source_project_id': source_project.id})

            # Thu thập danh sách GV phụ từ thẩm định ngắn hạn nếu có
            sub_lecturer_ids = []
            latest_assessment = self.th_assessment_ids[:1]
            if latest_assessment and latest_assessment.th_sub_lecturer_ids:
                for sub in latest_assessment.th_sub_lecturer_ids:
                    if sub.th_lecturer_id and sub.th_lecturer_id.id != self.th_lecturer_id.id:
                        sub_lecturer_ids.append(sub.th_lecturer_id.id)

            vals = {
                'th_contract_type': 'short',
                'th_level_id': 'hd01',
                'short_opportunity_id': self.id,
                'project_id': lpm4_proj.id if lpm4_proj else False,
                'th_source_project_id': source_project.id if source_project else False,
                'th_source_course_id': source_course.id if source_course else False,
                'th_template_code': 'HD-MAU-NH',
                'th_program_name': 'Ngắn hạn',
                'th_units_used_id': source_project.th_university_id.id if source_project and getattr(source_project, 'th_university_id', False) else False,
                'th_solution_line': self.th_solution_line_id.name if self.th_solution_line_id else '',
                'th_subject': self.th_subject_id.name if self.th_subject_id else '',
                'th_primary_assignee_id': self.th_responsible_01_id.id,
                'th_assignee_1_ids': [(4, self.th_responsible_01_id.id)],
                'th_manager_id': self.th_manager_id.id if self.th_manager_id else False,
                'th_assignee_2_id': self.th_responsible_02_id.id if self.th_responsible_02_id else False,
                'th_contract_line_ids': [(0, 0, {
                    'th_lecturer_id': self.th_lecturer_id.id,
                })],
                'th_sub_lecturer_ids': [(6, 0, sub_lecturer_ids)] if sub_lecturer_ids else False,
            }

            contract = contract_model.create(vals)
            self.th_contract_id = contract.id

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thành công'),
                    'message': _('Đề xuất soạn HĐ thành công! Mã HĐ: %s.') % (contract.name or contract.th_contract_code or ''),
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Đề xuất thất bại'),
                    'message': _('Lỗi khi tạo đề xuất HĐ: %s') % str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def action_open_lpm4_contract(self):
        """Mở Hợp đồng LPM4 từ Smart button"""
        self.ensure_one()
        if not self.th_contract_id:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Thông báo'),
                    'message': _('Chưa có hợp đồng LPM4 nào cho cơ hội này.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }
        return {
            'name': _('Hợp đồng Giảng viên LPM4'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm4.contract',
            'res_id': self.th_contract_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


class ResPartnerBankInherit(models.Model):
    _inherit = 'res.partner.bank'

    def name_get(self):
        return [(acc.id, acc.acc_number or '') for acc in self]

