# -*- coding: utf-8 -*-
from odoo import api, Command, fields, models, _
from odoo.exceptions import UserError, ValidationError
from collections import defaultdict


class ThCustomApprovalRequest(models.Model):
    _name = 'th.custom.approval.request'
    _description = 'Yêu cầu phê duyệt'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'
    _mail_post_access = 'read'

    _check_company_auto = True

    @api.model
    def _read_group_request_status(self, stages, domain, order):
        request_status_list = dict(self._fields['th_request_status'].selection).keys()
        return request_status_list

    name = fields.Char(string="Chủ đề phê duyệt", tracking=True)
    th_category_id = fields.Many2one('th.custom.approval.category', string="Loại", required=True)
    th_category_image = fields.Binary(related='th_category_id.th_image')
    
    th_approver_ids = fields.One2many(
        'th.custom.approval.approver', 'th_request_id', string="Người duyệt", check_company=True,
        compute='_compute_approver_ids', store=True, readonly=False)
    
    company_id = fields.Many2one(
        string='Công ty', related='th_category_id.company_id',
        store=True, readonly=True, index=True)
    
    th_date = fields.Datetime(string="Ngày")
    th_date_start = fields.Datetime(string="Ngày bắt đầu")
    th_date_end = fields.Datetime(string="Ngày kết thúc")
    th_quantity = fields.Float(string="Số lượng")
    th_location = fields.Char(string="Địa điểm")
    th_date_confirmed = fields.Datetime(string="Ngày xác nhận")
    th_partner_id = fields.Many2one('res.partner', string="Liên hệ", check_company=True)
    th_reference = fields.Char(string="Tham chiếu")
    th_amount = fields.Float(string="Số tiền")
    th_reason = fields.Html(string="Mô tả")
    
    th_template_name = fields.Char(related='th_category_id.th_template_name')
    th_sector_id = fields.Many2one(string='Lĩnh vực', comodel_name='th.approval.sector.ce', tracking=True)
    
    th_is_it_system = fields.Boolean(
        string='Là hệ thống IT',
        compute='_compute_th_is_it_system',
    )
    th_is_approval_manager = fields.Boolean(
        string='Là quản lý phê duyệt',
        compute='_compute_th_is_approval_manager',
    )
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
    
    th_request_status = fields.Selection([
        ('new', 'Chờ gửi'),
        ('pending', 'Đã gửi'),
        ('approved', 'Đã phê duyệt'),
        ('completed', 'Hoàn thành'),
        ('refused', 'Từ chối'),
        ('cancel', 'Hủy'),
    ], default="new", compute="_compute_request_status",
        store=True, tracking=True,
        group_expand='_read_group_request_status',string="Trạng thái")
    
    th_request_owner_id = fields.Many2one(
        'res.users', string="Người tạo yêu cầu",
        default=lambda self: self.env.user,
        check_company=True, domain="[('company_ids', 'in', company_id)]")
    
    th_user_status = fields.Selection([
        ('new', 'Mới'),
        ('pending', 'Cần duyệt'),
        ('waiting', 'Chờ'),
        ('approved', 'Đã duyệt'),
        ('refused', 'Từ chối'),
        ('cancel', 'Hủy')], compute="_compute_user_status", string="Trạng thái phê duyệt")
    
    th_has_access_to_request = fields.Boolean(
        string="Có quyền truy cập yêu cầu", compute="_compute_has_access_to_request")
    th_change_request_owner = fields.Boolean(
        string='Có thể thay đổi người tạo yêu cầu', compute='_compute_has_access_to_request')
    th_attachment_number = fields.Integer('Số tệp đính kèm', compute='_compute_attachment_number')
    th_product_line_ids = fields.One2many(
        'th.custom.approval.product.line', 'th_approval_request_id', check_company=True)
    # Related fields from category
    th_has_date = fields.Selection(related="th_category_id.th_has_date")
    th_has_period = fields.Selection(related="th_category_id.th_has_period")
    th_has_quantity = fields.Selection(related="th_category_id.th_has_quantity")
    th_has_amount = fields.Selection(related="th_category_id.th_has_amount")
    th_has_reference = fields.Selection(related="th_category_id.th_has_reference")
    th_has_partner = fields.Selection(related="th_category_id.th_has_partner")
    th_has_payment_method = fields.Selection(related="th_category_id.th_has_payment_method")
    th_has_location = fields.Selection(related="th_category_id.th_has_location")
    th_has_product = fields.Selection(related="th_category_id.th_has_product")
    th_requirer_document = fields.Selection(related="th_category_id.th_requirer_document")
    th_approval_minimum = fields.Integer(related="th_category_id.th_approval_minimum")
    th_approval_type = fields.Selection(related="th_category_id.th_approval_type")
    th_approver_sequence = fields.Boolean(related="th_category_id.th_approver_sequence")
    th_automated_sequence = fields.Boolean(related="th_category_id.th_automated_sequence")

    @api.depends('th_request_owner_id')
    @api.depends_context('uid')
    def _compute_has_access_to_request(self):
        is_approval_user = self.env.user.has_group('base.group_user')
        self.th_change_request_owner = is_approval_user
        for request in self:
            request.th_has_access_to_request = request.th_request_owner_id == self.env.user and is_approval_user

    def _compute_attachment_number(self):
        domain = [('res_model', '=', 'th.custom.approval.request'), ('res_id', 'in', self.ids)]
        attachment_data = self.env['ir.attachment']._read_group(domain, ['res_id'], ['res_id'])
        attachment = dict((data['res_id'], data['res_id_count']) for data in attachment_data)
        for request in self:
            request.th_attachment_number = attachment.get(request.id, 0)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals.setdefault('th_request_owner_id', self.env.user.id)
            category = 'th_category_id' in vals and self.env['th.custom.approval.category'].browse(vals['th_category_id'])
            if category and category.th_automated_sequence:
                vals['name'] = category.th_sequence_id.next_by_id()
        return super().create(vals_list)

    @api.constrains('name')
    def _check_name_required(self):
        for request in self:
            if not request.name:
                raise ValidationError(_("Vui lòng nhập Chủ đề phê duyệt."))

    def action_get_attachment_view(self):
        self.ensure_one()
        res = self.env['ir.actions.act_window']._for_xml_id('base.action_attachment')
        res['domain'] = [('res_model', '=', 'th.custom.approval.request'), ('res_id', 'in', self.ids)]
        res['context'] = {'default_res_model': 'th.custom.approval.request', 'default_res_id': self.id}
        return res

    def action_confirm(self):
        self.ensure_one()
        if not self.name:
            raise UserError(_("Vui lòng nhập Chủ đề phê duyệt trước khi gửi yêu cầu."))
        if self.th_approval_type != 'it_system':
            if self.th_category_id.th_manager_approval == 'required':
                employee = self.env['hr.employee'].search([('user_id', '=', self.th_request_owner_id.id)], limit=1)
                if not employee.parent_id:
                    raise UserError(_('Yêu cầu này cần được người quản lý duyệt. Hiện không có quản lý liên kết với hồ sơ nhân viên của bạn.'))
                if not employee.parent_id.user_id:
                    raise UserError(_('Yêu cầu này cần được người quản lý duyệt. Hiện không có người dùng liên kết với quản lý của bạn.'))
                if not self.th_approver_ids.filtered(lambda a: a.th_user_id.id == employee.parent_id.user_id.id):
                    raise UserError(_('Yêu cầu này cần được người quản lý duyệt. Người quản lý của bạn không có trong danh sách người duyệt.'))
            
            if len(self.th_approver_ids) < self.th_approval_minimum:
                raise UserError(_("Bạn phải thêm ít nhất %s người duyệt để xác nhận yêu cầu.", self.th_approval_minimum))
            
            if self.th_requirer_document == 'required' and not self.th_attachment_number:
                raise UserError(_("Bạn phải đính kèm ít nhất một tài liệu."))
        else:
            if not self.th_it_assignee_id:
                raise UserError(_("Vui lòng chọn Người phụ trách trước khi gửi yêu cầu."))

        approvers = self.th_approver_ids
        if self.th_approver_sequence:
            approvers = approvers.filtered(lambda a: a.th_status in ['new', 'pending', 'waiting'])
            approvers[1:].th_status = 'waiting'
            approvers = approvers[0] if approvers and approvers[0].th_status != 'pending' else self.env['th.custom.approval.approver']
        else:
            approvers = approvers.filtered(lambda a: a.th_status == 'new')

        approvers._create_activity()
        approvers.write({'th_status': 'pending'})
        self.write({'th_date_confirmed': fields.Datetime.now()})

    @api.depends('th_approval_type')
    def _compute_th_is_it_system(self):
        for rec in self:
            rec.th_is_it_system = rec.th_approval_type == 'it_system'

    def _compute_th_is_approval_manager(self):
        is_manager = self.env.user.has_group('th_custom_approvals.th_group_approval_manager_user')
        for rec in self:
            rec.th_is_approval_manager = is_manager

    @api.onchange('th_sector_id')
    def _onchange_th_sector_id(self):
        if self.th_sector_id and self.th_category_id.th_sector_id != self.th_sector_id:
            self.th_category_id = False

    @api.onchange('th_category_id', 'th_request_owner_id')
    def _onchange_th_category_id_approvers(self):
        if self.th_request_status in (False, 'new'):
            self.th_approver_ids = [Command.clear()]
        self._compute_approver_ids()

    def action_download_template(self):
        if not (self.th_category_id.id and self.th_category_id.th_template_name):
            raise ValidationError(_("Mẫu cho loại phê duyệt này chưa được cấu hình, vui lòng liên hệ quản trị viên!"))
        url = f"web/content/?model=th.custom.approval.category&id={self.th_category_id.id}&filename_field=th_template_name&field=th_template&download=true&filename={self.th_category_id.th_template_name}"
        return {
            'name': 'Tải xuống',
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'self',
        }

    def th_action_mark_completed(self):
        for rec in self:
            rec.write({
                'th_request_status': 'completed'
            })

    def _cron_check_overdue_approval(self):
        """Cron chạy nhắc nhở phê duyệt quá hạn"""
        ICP = self.env['ir.config_parameter'].sudo()
        reminder_days = int(ICP.get_param('th_custom_approvals.reminder_days', '3'))

        from datetime import timedelta
        today = fields.Date.context_today(self)
        deadline_threshold = today + timedelta(days=reminder_days)

        requests = self.sudo().search([
            ('th_request_status', 'in', ['pending', 'approved']),
            ('th_it_assignee_id', '!=', False),
            ('th_it_acceptance_deadline', '!=', False),
            ('th_it_acceptance_deadline', '<=', deadline_threshold),
            ('th_it_reminder_sent', '=', False),
        ])

        if not requests:
            return

        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if not activity_type:
            return

        for req in requests:
            try:
                self.env['mail.activity'].sudo().create({
                    'activity_type_id': activity_type.id,
                    'res_model_id': self.env['ir.model']._get_id('th.custom.approval.request'),
                    'res_id': req.id,
                    'user_id': req.th_it_assignee_id.id,
                    'date_deadline': req.th_it_acceptance_deadline,
                    'summary': 'Nhắc nhở: Phiếu phê duyệt sắp đến Hạn chốt tiếp nhận',
                    'note': f'Phiếu phê duyệt <b>{req.name}</b> có Hạn chốt tiếp nhận là '
                            f'<b>{req.th_it_acceptance_deadline}</b>. '
                            f'Vui lòng kiểm tra và xử lý.',
                })
                req.sudo().write({'th_it_reminder_sent': True})
            except Exception:
                pass

    def _get_user_approval_activities(self, user):
        domain = [
            ('res_model', '=', 'th.custom.approval.request'),
            ('res_id', 'in', self.ids),
            ('activity_type_id', '=', self.env.ref('th_custom_approvals.mail_activity_data_approval').id),
            ('user_id', '=', user.id)
        ]
        activities = self.env['mail.activity'].search(domain)
        return activities

    def _ensure_can_approve(self):
        if any(approval.th_approver_sequence and approval.th_user_status == 'waiting' for approval in self):
            raise ValidationError(_('Bạn không thể duyệt trước khi người duyệt trước đó hoàn tất.'))

    def _update_next_approvers(self, new_status, approver, only_next_approver, cancel_activities=False):
        approvers_updated = self.env['th.custom.approval.approver']
        for approval in self.filtered('th_approver_sequence'):
            current_approver = approval.th_approver_ids & approver
            approvers_to_update = approval.th_approver_ids.filtered(
                lambda a: a.th_status not in ['approved', 'refused'] and (
                    a.th_sequence > current_approver.th_sequence or (
                        a.th_sequence == current_approver.th_sequence and a.id > current_approver.id)))

            if only_next_approver and approvers_to_update:
                approvers_to_update = approvers_to_update[0]
            approvers_updated |= approvers_to_update

        approvers_updated.sudo().th_status = new_status
        if new_status == 'pending':
            approvers_updated._create_activity()
        if cancel_activities:
            approvers_updated.th_request_id._cancel_activities()

    def _cancel_activities(self):
        approval_activity = self.env.ref('th_custom_approvals.mail_activity_data_approval')
        activities = self.activity_ids.filtered(lambda a: a.activity_type_id == approval_activity)
        activities.unlink()

    def action_approve(self, approver=None):
        self._ensure_can_approve()

        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('th_approver_ids').filtered(
                lambda approver: approver.th_user_id == self.env.user
            )
        approver.write({'th_status': 'approved'})
        self.sudo()._update_next_approvers('pending', approver, only_next_approver=True)
        self.sudo()._get_user_approval_activities(user=self.env.user).action_feedback()

    def action_refuse(self, approver=None):
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('th_approver_ids').filtered(
                lambda approver: approver.th_user_id == self.env.user
            )
        approver.write({'th_status': 'refused'})
        self.sudo()._update_next_approvers('refused', approver, only_next_approver=False, cancel_activities=True)
        self.sudo()._get_user_approval_activities(user=self.env.user).action_feedback()

    def action_withdraw(self, approver=None):
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('th_approver_ids').filtered(
                lambda approver: approver.th_user_id == self.env.user
            )
        self.sudo()._update_next_approvers('waiting', approver, only_next_approver=False, cancel_activities=True)
        approver.write({'th_status': 'pending'})

    def action_draft(self):
        self.mapped('th_approver_ids').write({'th_status': 'new'})

    def action_cancel(self):
        self.sudo()._get_user_approval_activities(user=self.env.user).unlink()
        self.mapped('th_approver_ids').write({'th_status': 'cancel'})

    @api.depends_context('uid')
    @api.depends('th_approver_ids.th_status')
    def _compute_user_status(self):
        for approval in self:
            approval.th_user_status = approval.th_approver_ids.filtered(
                lambda approver: approver.th_user_id == self.env.user).th_status

    @api.depends('th_approver_ids.th_status', 'th_approver_ids.th_required')
    def _compute_request_status(self):
        for request in self:
            status_lst = request.mapped('th_approver_ids.th_status')
            required_approved = all(a.th_status == 'approved' for a in request.th_approver_ids.filtered('th_required'))
            minimal_approver = request.th_approval_minimum if len(status_lst) >= request.th_approval_minimum else len(status_lst)
            
            if status_lst:
                if status_lst.count('cancel'):
                    status = 'cancel'
                elif status_lst.count('refused'):
                    status = 'refused'
                elif status_lst.count('new'):
                    status = 'new'
                elif status_lst.count('approved') >= minimal_approver and required_approved:
                    status = 'approved'
                else:
                    status = 'pending'
            else:
                status = 'new'
            request.th_request_status = status

        self.filtered_domain([('th_request_status', 'in', ['approved', 'refused', 'cancel'])])._cancel_activities()

    @api.depends('th_category_id', 'th_request_owner_id')
    def _compute_approver_ids(self):
        skip_auto_create = self.env['ir.config_parameter'].sudo().get_param(
            'th_custom_approvals.skip_auto_approver_create'
        )
        if skip_auto_create == 'True':
            for request in self:
                request.th_approver_ids = request.th_approver_ids
            return
        for request in self:
            users_to_approver = defaultdict(lambda: self.env['th.custom.approval.approver'])
            for approver in request.th_approver_ids:
                users_to_approver[approver.th_user_id.id] |= approver
            
            users_to_category_approver = defaultdict(lambda: self.env['th.custom.approval.category.approver'])
            for approver in request.th_category_id.th_approver_ids:
                users_to_category_approver[approver.th_user_id.id] |= approver
            
            new_users = request.th_category_id.th_user_ids
            manager_user = 0
            
            if request.th_category_id.th_manager_approval:
                employee = self.env['hr.employee'].search([('user_id', '=', request.th_request_owner_id.id)], limit=1)
                if employee.parent_id.user_id:
                    new_users |= employee.parent_id.user_id
                    manager_user = employee.parent_id.user_id.id
            
            approver_id_vals = []
            for user in new_users:
                required = users_to_category_approver[user.id].th_required or (
                    request.th_category_id.th_manager_approval == 'required' if manager_user == user.id else False)
                current_approver = users_to_approver[user.id]
                
                if current_approver and current_approver.th_required != required:
                    approver_id_vals.append(Command.update(current_approver.id, {'th_required': required}))
                elif not current_approver:
                    sequence = (users_to_category_approver[user.id].th_sequence or 1000) if request.th_approver_sequence else 10
                    approver_id_vals.append(Command.create({
                        'th_user_id': user.id,
                        'th_status': 'new',
                        'th_required': required,
                        'th_sequence': sequence,
                    }))
            request.update({'th_approver_ids': approver_id_vals})

    def write(self, vals):
        if 'th_reason' in vals:
            log_note = _("Mô tả thay đổi: %(old_value)s --> %(new_value)s", old_value=self.th_reason,
                         new_value=vals.get('th_reason'))
            self.message_post(body=log_note)

        if 'th_it_assignee_id' in vals or 'th_it_acceptance_deadline' in vals:
            vals['th_it_reminder_sent'] = False

        res = super().write(vals)

        if 'th_approver_ids' in vals:
            to_resequence = self.filtered_domain([('th_approver_sequence', '=', True), ('th_request_status', '=', 'pending')])
            for approval in to_resequence:
                if not approval.th_approver_ids.filtered(lambda a: a.th_status == 'pending'):
                    approver = approval.th_approver_ids.filtered(lambda a: a.th_status == 'waiting')
                    if approver:
                        approver[0].th_status = 'pending'
                        approver[0]._create_activity()

        return res


class ThCustomApprovalApprover(models.Model):
    _name = 'th.custom.approval.approver'
    _description = 'Người duyệt yêu cầu phê duyệt'
    _order = 'th_sequence, id'

    _check_company_auto = True

    th_sequence = fields.Integer('Thứ tự', default=10)
    th_user_id = fields.Many2one(
        'res.users', string="Người phê duyệt", required=True, check_company=True,
        domain="[('id', 'not in', th_existing_request_user_ids)]")
    th_existing_request_user_ids = fields.Many2many('res.users', compute='_compute_existing_request_user_ids')
    
    th_status = fields.Selection([
        ('new', 'Mới'),
        ('pending', 'Chờ phê duyệt'),
        ('waiting', 'Chờ'),
        ('approved', 'Đã phê duyệt'),
        ('refused', 'Bị từ chối'),
        ('cancel', 'Hủy')], string="Trạng thái", default="new", readonly=True)
    
    th_request_id = fields.Many2one(
        'th.custom.approval.request', string="Yêu cầu",
        ondelete='cascade', check_company=True)
    
    company_id = fields.Many2one(
        string='Công ty', related='th_request_id.company_id',
        store=True, readonly=True, index=True)
    
    th_required = fields.Boolean( string="Bắt buộc")
    th_category_approver = fields.Boolean(compute='_compute_category_approver')
    th_can_edit = fields.Boolean(compute='_compute_can_edit')

    def action_approve(self):
        self.th_request_id.action_approve(self)

    def action_refuse(self):
        self.th_request_id.action_refuse(self)

    def _create_activity(self):
        for approver in self:
            approver.th_request_id.activity_schedule(
                'th_custom_approvals.mail_activity_data_approval',
                user_id=approver.th_user_id.id)

    @api.depends('th_request_id.th_request_owner_id', 'th_request_id.th_approver_ids.th_user_id')
    def _compute_existing_request_user_ids(self):
        for approver in self:
            approver.th_existing_request_user_ids = \
                self.mapped('th_request_id.th_approver_ids.th_user_id')._origin \
              | approver.th_request_id.th_request_owner_id._origin

    @api.depends('th_category_approver', 'th_user_id')
    def _compute_category_approver(self):
        for approval in self:
            approval.th_category_approver = approval.th_user_id in approval.th_request_id.th_category_id.th_approver_ids.th_user_id

    @api.depends_context('uid')
    @api.depends('th_user_id', 'th_category_approver')
    def _compute_can_edit(self):
        is_user = self.env.user.has_group('base.group_user')
        for approval in self:
            approval.th_can_edit = not approval.th_user_id or not approval.th_category_approver or is_user
