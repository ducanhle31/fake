# -*- coding: utf-8 -*-
import logging
from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'
    _order = 'id desc'

    th_template_name = fields.Char(related='category_id.th_template_name')
    th_sector_id = fields.Many2one(string='Lĩnh vực', comodel_name='th.approval.sector', tracking=True)
    request_status = fields.Selection([
        ('new', 'To Submit'),
        ('pending', 'Submitted'),
        ('approved', 'Approved'),
        ('completed', 'Hoàn thành'),
        ('refused', 'Từ chối'),
        ('cancel', 'Huỷ'),
    ], default="new", compute="_compute_request_status",
        store=True, tracking=True,
        group_expand='_read_group_request_status')
    request_owner_id = fields.Many2one(tracking=True)
    category_id = fields.Many2one(tracking=True)
    date = fields.Datetime(tracking=True)
    date_start = fields.Datetime(tracking=True)
    date_end = fields.Datetime(tracking=True)
    date_confirmed = fields.Datetime(tracking=True)
    location = fields.Char(tracking=True)
    partner_id = fields.Many2one(tracking=True)
    amount = fields.Float(tracking=True)
    reference = fields.Char(tracking=True)
    # Trường hỗ trợ hiển thị/phân quyền trên form view
    th_is_it_system = fields.Boolean(
        string='Là hệ thống IT',
        compute='_compute_th_is_it_system',
    )
    th_is_approval_manager = fields.Boolean(
        string='Là quản lý phê duyệt',
        compute='_compute_th_is_approval_manager',
    )

    # 6 trường phục vụ quy trình phê duyệt hệ thống IT
    th_it_request_type = fields.Selection([
        ('a', 'A – Sự cố/Lỗi hệ thống'),
        ('b', 'B – Hỗ trợ vận hành/Hướng dẫn sử dụng'),
        ('c', 'C – Yêu cầu phát triển/Thay đổi hệ thống'),
    ], string='Loại yêu cầu', tracking=True)

    th_it_complexity = fields.Selection([
        ('s', 'S'),
        ('m', 'M'),
        ('l', 'L'),
    ], string='Độ phức tạp/Cấp độ', tracking=True)

    th_it_related_system = fields.Char(string='Hệ thống liên quan', tracking=True)
    th_it_assignee_id = fields.Many2one('res.users', string='Người phụ trách', tracking=True)
    th_it_proposed_deadline = fields.Date(string='Hạn đề xuất xử lý', tracking=True)
    th_it_acceptance_deadline = fields.Date(string='Hạn chốt tiếp nhận', tracking=True)
    th_it_reminder_sent = fields.Boolean(
        string='Đã gửi nhắc nhở hạn chốt',
        default=False,
        copy=False,
    )

    @api.depends('approval_type')
    def _compute_th_is_it_system(self):
        for rec in self:
            rec.th_is_it_system = rec.approval_type == 'it_system'

    def _compute_th_is_approval_manager(self):
        # Kiểm tra quyền Quản lý phê duyệt (bao gồm cả Officer và Administrator vì implied_ids)
        is_manager = self.env.user.has_group('th_approvals.th_group_approval_manager_user')
        for rec in self:
            rec.th_is_approval_manager = is_manager

    @api.onchange('th_sector_id')
    def _onchange_th_sector_id(self):
        if self.th_sector_id and self.category_id.th_sector_id != self.th_sector_id:
            self.category_id = False

    def action_download_template(self):
        if not (self.category_id.id and self.category_id.th_template_name):
            raise ValidationError(_("Template for this category is not set, please contact administrator!"))
        url = f"""web/content/?model=approval.category&id={self.category_id.id}&filename_field=th_template_name&field=th_template&download=true&filename={self.category_id.th_template_name}"""
        return {
            'name': 'Download',
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'self',
        }

    # Đánh dấu bản ghi hoàn thành
    def th_action_mark_completed(self):
        for rec in self:
            rec.write({
                'request_status': 'completed'
            })

    def action_confirm(self):
        self.ensure_one()


        # Bỏ qua kiểm tra quản lý và tài liệu bắt buộc đối với phiếu Hệ thống IT
        if self.approval_type != 'it_system':
            if self.category_id.manager_approval == 'required' and not self.env.user.has_group(
                    'th_approvals.th_approvals_external_user'):
                employee = self.env['hr.employee'].search([('user_id', '=', self.request_owner_id.id)], limit=1)
                if not employee.parent_id:
                    raise UserError(
                        'Yêu cầu này cần phải được quản lý phê duyệt. Không có quản lý nào liên kết với hồ sơ nhân viên của bạn.')
                if not employee.parent_id.user_id:
                    raise UserError(
                        'Yêu cầu này cần phải được quản lý phê duyệt. Không có người dùng nào liên kết với quản lý của bạn.')
                if not self.approver_ids.filtered(lambda a: a.user_id.id == employee.parent_id.user_id.id):
                    raise UserError(
                        'Yêu cầu này cần phải được quản lý phê duyệt. Quản lý của bạn không nằm trong danh sách người duyệt.')
            if len(self.approver_ids) < self.approval_minimum:
                raise UserError("Bạn phải thêm ít nhất %s người phê duyệt để xác nhận yêu cầu của bạn.",
                                self.approval_minimum)
            if self.requirer_document == 'required' and not self.attachment_number:
                raise UserError("Bạn phải đính kèm ít nhất một tài liệu.")
        else:
            # Đối với hệ thống IT, chỉ cần kiểm tra xem đã chọn Người phụ trách hay chưa
            if not self.th_it_assignee_id:
                raise UserError("Vui lòng chọn Người phụ trách trước khi gửi yêu cầu.")

        approvers = self.approver_ids
        if self.approver_sequence:
            approvers = approvers.filtered(lambda a: a.status in ['new', 'pending', 'waiting'])

            approvers[1:].status = 'waiting'
            approvers = approvers[0] if approvers and approvers[0].status != 'pending' else self.env[
                'approval.approver']
        else:
            approvers = approvers.filtered(lambda a: a.status == 'new')

        approvers._create_activity()
        approvers.write({'status': 'pending'})
        self.write({'date_confirmed': fields.Datetime.now()})

    def write(self, vals):
        if 'reason' in vals:
            log_note = _("Mô tả thay đổi: %(old_value)s --> %(new_value)s", old_value=self.reason,
                         new_value=vals.get('reason'))
            self.message_post(body=log_note)

        # Nếu thay đổi người phụ trách hoặc hạn chốt tiếp nhận, tự động reset trạng thái để hệ thống gửi nhắc nhở lại
        if 'th_it_assignee_id' in vals or 'th_it_acceptance_deadline' in vals:
            vals['th_it_reminder_sent'] = False

        result = super(ApprovalRequest, self).write(vals)
        return result

    def _cron_check_overdue_approval(self):
        """Cron chạy hàng ngày: gửi hoạt động nhắc nhở đến Người phụ trách
        khi phiếu phê duyệt sắp đến Hạn chốt tiếp nhận."""
        # Đọc cấu hình số ngày nhắc nhở (mặc định 3 ngày)
        ICP = self.env['ir.config_parameter'].sudo()
        reminder_days = int(ICP.get_param('th_approvals.reminder_days', '3'))

        # Tính ngày giới hạn: hôm nay + số ngày nhắc nhở
        today = fields.Date.context_today(self)
        deadline_threshold = today + timedelta(days=reminder_days)

        # Tìm các phiếu thỏa điều kiện
        requests = self.sudo().search([
            ('request_status', 'in', ['pending', 'approved']),
            ('th_it_assignee_id', '!=', False),
            ('th_it_acceptance_deadline', '!=', False),
            ('th_it_acceptance_deadline', '<=', deadline_threshold),
            ('th_it_reminder_sent', '=', False),
        ])

        if not requests:
            _logger.info('Phê duyệt nhắc nhở: Không có phiếu nào cần nhắc nhở.')
            return

        # Lấy loại hoạt động "To Do"
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if not activity_type:
            _logger.warning('Phê duyệt nhắc nhở: Không tìm thấy loại hoạt động To Do.')
            return

        for req in requests:
            try:
                # Tạo hoạt động cho Người phụ trách
                self.env['mail.activity'].sudo().create({
                    'activity_type_id': activity_type.id,
                    'res_model_id': self.env['ir.model']._get_id('approval.request'),
                    'res_id': req.id,
                    'user_id': req.th_it_assignee_id.id,
                    'date_deadline': req.th_it_acceptance_deadline,
                    'summary': 'Nhắc nhở: Phiếu phê duyệt sắp đến Hạn chốt tiếp nhận',
                    'note': f'Phiếu phê duyệt <b>{req.name}</b> có Hạn chốt tiếp nhận là '
                            f'<b>{req.th_it_acceptance_deadline}</b>. '
                            f'Vui lòng kiểm tra và xử lý.',
                })
                # Đánh dấu đã gửi nhắc nhở
                req.sudo().write({'th_it_reminder_sent': True})
                _logger.info(
                    'Phê duyệt nhắc nhở: Đã gửi hoạt động cho phiếu %s đến người dùng %s.',
                    req.name, req.th_it_assignee_id.name,
                )
            except Exception as e:
                _logger.error(
                    'Phê duyệt nhắc nhở: Lỗi khi gửi hoạt động cho phiếu %s: %s',
                    req.name, str(e),
                )



