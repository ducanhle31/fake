# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class ApprovalCategory(models.Model):
    _inherit = 'approval.category'

    th_template = fields.Binary("Template")
    th_template_name = fields.Char("File name")
    th_sector_id = fields.Many2one('th.approval.sector', string='Lĩnh vực')
    approval_type = fields.Selection(selection_add=[('it_system', 'Hệ thống IT')])

    def create_new_request(self):
        self.ensure_one()
        # If category uses sequence, set next sequence as name
        # (if not, set category name as default name).
        return {
            "type": "ir.actions.act_window",
            "res_model": "approval.request",
            "views": [[False, "form"]],
            "context": {
                'form_view_initial_mode': 'edit',
                'default_name': _('New') if self.automated_sequence else self.name,
                'default_th_sector_id': self.th_sector_id.id,
                'default_category_id': self.id,
                'default_request_owner_id': self.env.user.id,
                'default_request_status': 'new'
            },
        }

    def write(self, vals):
        res = super(ApprovalCategory, self).write(vals)
        # Nếu cấu hình Những người phê duyệt thay đổi, đồng bộ các phiếu phê duyệt tương ứng
        if any(field in vals for field in ('approver_ids', 'manager_approval')):
            for category in self:
                # Danh sách user_id và trạng thái `required` từ loại phê duyệt
                approvers_config = {approver.user_id.id: approver.required for approver in category.approver_ids}

                # Tìm tất cả các phiếu phê duyệt thuộc loại phê duyệt tương ứng
                # Chỉ đồng bộ phiếu ở trạng thái "Chờ gửi" và "Đã gửi"
                # Xử lý theo batch để tránh load toàn bộ phiếu vào memory
                last_id = 0
                batch_size = 500

                while True:
                    requests = self.env['approval.request'].sudo().search([
                        ('category_id', '=', category.id),
                        ('request_status', 'in', ['new', 'pending']),
                        ('id', '>', last_id),
                    ], order='id', limit=batch_size)

                    if not requests:
                        break

                    for req in requests:
                        # Lấy trạng thái phiếu hiện tại để đảm bảo không bị thay đổi
                        original_status = req.request_status

                        # Quản lý của người yêu cầu (nếu yêu cầu `manager_approval`)
                        manager_user_id = False
                        if category.manager_approval == 'required' and req.request_owner_id:
                            employee = self.env['hr.employee'].sudo().search(
                                [('user_id', '=', req.request_owner_id.id)],
                                limit=1)
                            manager_user_id = employee.parent_id.user_id.id if employee and employee.parent_id and employee.parent_id.user_id else False

                        # Danh sách approvers hiện tại trên phiếu phê duyệt
                        approver_commands = []
                        existing_approvers = {approver.user_id.id: approver for approver in req.approver_ids}

                        # Thêm hoặc cập nhật những approvers từ loại phê duyệt
                        for user_id, required in approvers_config.items():
                            existing_approver = existing_approvers.get(user_id)

                            if existing_approver:
                                if existing_approver.required != required:
                                    # Nếu user_id đã tồn tại, chỉ cập nhật trường `required`
                                    approver_commands.append((1, existing_approvers[user_id].id, {'required': required}))
                            else:
                                # Nếu user_id mới, thêm vào danh sách với trạng thái mặc định
                                approver_commands.append(
                                    (0, 0, {'user_id': user_id, 'required': required, 'status': 'new'}))

                        # Thêm quản lý nếu cần thiết
                        if manager_user_id:
                            existing_manager = existing_approvers.get(manager_user_id)
                            if existing_manager:
                                if not existing_manager.required:
                                    # Cập nhật thông tin quản lý nếu đã tồn tại
                                    approver_commands.append(
                                        (1, existing_approvers[manager_user_id].id, {'required': True}))
                            else:
                                # Thêm quản lý nếu chưa có
                                approver_commands.append(
                                    (0, 0, {'user_id': manager_user_id, 'required': True, 'status': 'new'}))

                        # Xóa các approvers hiện tại không còn trong cấu hình hoặc không phải quản lý
                        for existing_user_id, approver in existing_approvers.items():
                            if existing_user_id not in approvers_config and existing_user_id != manager_user_id:
                                approver_commands.append((2, approver.id))

                        # Cập nhật lại danh sách approvers trên phiếu
                        req.write({'approver_ids': approver_commands})

                        # Đảm bảo trạng thái phiếu không bị thay đổi
                        if req.request_status != original_status:
                            req.write({'request_status': original_status})

                    last_id = requests[-1].id

                    # Xóa cache ORM sau mỗi batch để giảm memory khi xử lý nhiều phiếu
                    # self.env.invalidate_all()

        return res
