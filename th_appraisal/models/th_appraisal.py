# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
import datetime
import json
import logging
import pytz

_logger = logging.getLogger(__name__)

class ThAppraisal(models.Model):
    """Bản đánh giá nhân viên"""
    _name = "th.appraisal.appraisal"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Employee Appraisal"
    _order = 'state desc, id desc'
    _rec_name = 'name'
    _mail_post_access = 'read'


    def _get_default_employee(self):
        if self.env.context.get('active_model') in ('hr.employee', 'hr.employee.public') and 'active_id' in self.env.context:
            return self.env.context.get('active_id')
        elif self.env.context.get('active_model') == 'res.users' and 'active_id' in self.env.context:
            return self.env['res.users'].browse(self.env.context['active_id']).employee_id
        if not self.env.user.has_group('hr_appraisal.group_hr_appraisal_user'):
            return self.env.user.employee_id

    active = fields.Boolean(default=True)
    name = fields.Char(compute='th_compute_name', store=True)
    state = fields.Selection([
        ('new', 'CHỜ XÁC NHẬN'),
        ('pending', 'ĐÃ ĐƯỢC XÁC NHẬN'),
        ('manager_approved', 'QLTT ĐÃ XÁC NHẬN'),
        ('done', 'HOÀN THÀNH'),
        ('cancel', 'ĐÃ HỦY')
    ], default='new', tracking=True)
    note = fields.Html(string="Ghi chú riêng")
    avatar = fields.Image(related='th_employee_id.avatar_128')
    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên", default=_get_default_employee)
    th_employee_user_id = fields.Many2one('res.users', string="Người dùng nhân viên", related='th_employee_id.user_id')
    th_company_id = fields.Many2one('res.company', string="Công ty", related='th_employee_id.company_id', store=True)
    th_department_id = fields.Many2one('hr.department', string="Phòng ban", related='th_employee_id.department_id', store=True)
    th_manager_ids = fields.Many2many('hr.employee', 'th_appraisal_manager_rel', 'th_appraisal_id', 'th_manager_id', string="Người quản lý")
    th_manager_user_ids = fields.Many2many('res.users', string="Người dùng quản lý", compute='th_compute_user_manager_rights')
    th_meeting_ids = fields.Many2many('calendar.event', string="Cuộc họp")
    th_meeting_count_display = fields.Char(string="Số cuộc họp", compute='th_compute_meeting_count')
    th_date_final_interview = fields.Date(string="Ngày phỏng vấn cuối", compute='th_compute_final_interview')
    th_is_implicit_manager = fields.Boolean(compute='th_compute_user_manager_rights')
    th_is_appraisal_manager = fields.Boolean(compute='th_compute_user_manager_rights')
    th_employee_autocomplete_ids = fields.Many2many('hr.employee', compute='th_compute_user_manager_rights')
    th_is_waiting_feedback = fields.Boolean(string="Đang chờ phản hồi", compute='th_compute_waiting_feedback')
    th_employee_feedback = fields.Html(string="Phản hồi nhân viên", compute='th_compute_employee_feedback', store=True, readonly=False)
    th_manager_feedback = fields.Html(string="Phản hồi quản lý", compute='th_compute_manager_feedback', store=True, readonly=False)
    th_is_employee_feedback_published = fields.Boolean(string="Phản hồi nhân viên đã xuất bản", tracking=True, default=True)
    th_is_manager_feedback_published = fields.Boolean(string="Phản hồi quản lý đã xuất bản", tracking=True, default=True)
    th_is_can_see_employee_publish = fields.Boolean(compute='th_compute_buttons_display')
    th_is_can_see_manager_publish = fields.Boolean(compute='th_compute_buttons_display')
    th_assessment_note_id = fields.Many2one('th.appraisal.note', string="Xếp hạng")
    th_appraisal_run_id = fields.Many2one('th.appraisal.run', string="Đợt đánh giá", ondelete='restrict')
    th_appraisal_type_id = fields.Many2one('th.appraisal.type', string="Loại đánh giá", ondelete='restrict')
    th_check_user = fields.Boolean(string="Kiểm tra là quản lý", compute='th_compute_check_user', default=False)
    th_readonly_domain = fields.Char(compute='th_compute_readonly_domain')
    th_date_close = fields.Date(string='Hạn chót ngày đánh giá', default=lambda self: datetime.date.today() + relativedelta(days=+7))
    th_employee_feedback_template = fields.Html(compute='th_compute_feedback_templates')
    th_manager_feedback_template = fields.Html(compute='th_compute_feedback_templates')
    th_uncomplete_goals_count = fields.Integer(string="Số mục tiêu chưa hoàn thành", compute='th_compute_uncomplete_goals_count')
    th_appraisal_count = fields.Integer(string="Số đánh giá", compute='th_compute_appraisal_count')

    @api.depends('th_employee_id')
    def th_compute_name(self):
        """Tính toán tên hiển thị của bản đánh giá."""
        for rec in self:
            if rec.th_employee_id:
                rec.name = _("Appraisal of %s") % rec.th_employee_id.name
            else:
                rec.name = _("New Appraisal")

    @api.depends_context('uid')
    @api.depends('th_employee_id', 'th_manager_ids')
    def th_compute_user_manager_rights(self):
        """Tính toán quyền hạn quản lý và danh sách nhân viên tự động gợi ý."""
        # Gọi sudo() riêng để đọc dữ liệu mà không ghi đè recordset self
        is_appraisal_manager = self.env.user.has_group('th_appraisal.group_th_appraisal_user')
        env_sudo = self.env(su=True)
        employee_user = env_sudo['hr.employee'].browse(self.env.user.employee_id.id)

        if is_appraisal_manager:
            all_employees = env_sudo['hr.employee'].search([('company_id', '=', self.env.company.id)])
            for rec in self:
                rec.th_is_appraisal_manager = True
                rec.th_is_implicit_manager = False
                rec.th_employee_autocomplete_ids = all_employees
                rec.th_manager_user_ids = rec.sudo().th_manager_ids.mapped('user_id')
        else:
            if not employee_user:
                for rec in self:
                    rec.th_is_appraisal_manager = False
                    rec.th_is_implicit_manager = False
                    rec.th_employee_autocomplete_ids = self.env['hr.employee']
                    rec.th_manager_user_ids = self.env['res.users']
            else:
                child_ids = employee_user.child_ids
                autocomplete = child_ids + employee_user
                is_implicit = len(autocomplete) > 1
                for rec in self:
                    rec.th_is_appraisal_manager = False
                    rec.th_is_implicit_manager = is_implicit
                    rec.th_employee_autocomplete_ids = autocomplete
                    rec.th_manager_user_ids = rec.sudo().th_manager_ids.mapped('user_id')


    @api.depends_context('uid')
    @api.depends('th_employee_id', 'th_manager_ids')
    def th_compute_buttons_display(self):
        """Tính toán quyền hiển thị và chỉnh sửa feedback."""
        new_appraisals = self.filtered(lambda a: a.state == 'new')
        new_appraisals.update({
            'th_is_can_see_employee_publish': False,
            'th_is_can_see_manager_publish': False,
        })
        user_employee = self.env.user.employee_id
        is_manager = self.env.user.user_has_groups('th_appraisal.group_th_appraisal_user')
        for appraisal in self:
            appraisal.th_is_can_see_employee_publish = (user_employee == appraisal.th_employee_id)
            appraisal.th_is_can_see_manager_publish = (user_employee.id in appraisal.th_manager_ids.ids)
        for appraisal in self - new_appraisals:
            if is_manager and not appraisal.th_is_can_see_employee_publish and not appraisal.th_is_can_see_manager_publish:
                appraisal.th_is_can_see_employee_publish = True
                appraisal.th_is_can_see_manager_publish = True

    @api.depends('th_department_id', 'th_appraisal_type_id')
    def th_compute_employee_feedback(self):
        """Tự động điền mẫu phản hồi nhân viên từ loại đánh giá hoặc phòng ban/công ty."""
        for appraisal in self.filtered(lambda a: a.state == 'new'):
            if appraisal.th_appraisal_type_id and appraisal.th_appraisal_type_id.th_appraisal_employee_feedback_template:
                appraisal.th_employee_feedback = appraisal.th_appraisal_type_id.th_appraisal_employee_feedback_template
                continue
            appraisal.th_employee_feedback = appraisal.th_department_id.th_employee_feedback_template if appraisal.th_department_id.th_is_custom_appraisal_templates \
                else appraisal.th_company_id.th_appraisal_employee_feedback_template

    @api.depends('th_department_id', 'th_appraisal_type_id')
    def th_compute_manager_feedback(self):
        """Tự động điền mẫu phản hồi quản lý từ loại đánh giá hoặc phòng ban/công ty."""
        for appraisal in self.filtered(lambda a: a.state == 'new'):
            if appraisal.th_appraisal_type_id and appraisal.th_appraisal_type_id.th_appraisal_manager_feedback_template:
                appraisal.th_manager_feedback = appraisal.th_appraisal_type_id.th_appraisal_manager_feedback_template
                continue
            appraisal.th_manager_feedback = appraisal.th_department_id.th_manager_feedback_template if appraisal.th_department_id.th_is_custom_appraisal_templates \
                else appraisal.th_company_id.th_appraisal_manager_feedback_template

    @api.depends('th_department_id', 'th_company_id', 'th_appraisal_type_id')
    def th_compute_feedback_templates(self):
        """Lấy template feedback gốc để hiển thị dạng blur."""
        for appraisal in self:
            if appraisal.th_appraisal_type_id:
                appraisal.th_employee_feedback_template = appraisal.th_appraisal_type_id.th_appraisal_employee_feedback_template
                appraisal.th_manager_feedback_template = appraisal.th_appraisal_type_id.th_appraisal_manager_feedback_template
            else:
                appraisal.th_employee_feedback_template = appraisal.th_department_id.th_employee_feedback_template if appraisal.th_department_id.th_is_custom_appraisal_templates \
                    else appraisal.th_company_id.th_appraisal_employee_feedback_template
                appraisal.th_manager_feedback_template = appraisal.th_department_id.th_manager_feedback_template if appraisal.th_department_id.th_is_custom_appraisal_templates \
                    else appraisal.th_company_id.th_appraisal_manager_feedback_template

    @api.depends('th_is_employee_feedback_published', 'th_is_manager_feedback_published')
    def th_compute_waiting_feedback(self):
        """Kiểm tra trạng thái đang chờ phản hồi."""
        for appraisal in self:
            appraisal.th_is_waiting_feedback = not appraisal.th_is_employee_feedback_published or not appraisal.th_is_manager_feedback_published

    @api.depends_context('uid')
    @api.depends('th_meeting_ids.start')
    def th_compute_final_interview(self):
        """Tính toán ngày họp phỏng vấn cuối cùng."""
        today = fields.Date.today()
        user_tz = self.env.user.tz or self.env.context.get('tz')
        user_pytz = pytz.timezone(user_tz) if user_tz else pytz.utc
        with_meeting = self.filtered('th_meeting_ids')
        (self - with_meeting).th_date_final_interview = False
        for appraisal in with_meeting:
            all_dates = appraisal.th_meeting_ids.mapped('start')
            min_date, max_date = min(all_dates), max(all_dates)
            if min_date.date() >= today:
                appraisal.th_date_final_interview = min_date.astimezone(user_pytz)
            else:
                appraisal.th_date_final_interview = max_date.astimezone(user_pytz)

    @api.depends_context('lang')
    @api.depends('th_meeting_ids')
    def th_compute_meeting_count(self):
        """Tính số cuộc họp liên quan để hiển thị nhãn."""
        today = fields.Date.today()
        for appraisal in self:
            count = len(appraisal.th_meeting_ids)
            if not count:
                appraisal.th_meeting_count_display = _('No Meeting')
            elif count == 1:
                appraisal.th_meeting_count_display = _('1 Meeting')
            elif appraisal.th_date_final_interview and appraisal.th_date_final_interview >= today:
                appraisal.th_meeting_count_display = _('Next Meeting')
            else:
                appraisal.th_meeting_count_display = _('Last Meeting')

    @api.depends('th_manager_ids')
    def th_compute_check_user(self):
        """Kiểm tra user hiện tại có phải quản lý trực tiếp hoặc officer hay không."""
        for rec in self:
            if rec.env.user.employee_id.id in rec.th_manager_ids.ids or rec.env.user.has_group('th_appraisal.group_th_appraisal_user'):
                rec.th_check_user = True
            else:
                rec.th_check_user = False

    def th_compute_readonly_domain(self):
        """Tính toán domain chỉ đọc cho view."""
        for rec in self:
            if (rec.state != 'new' and self.env.user.id == rec.th_employee_user_id.id) or rec.state in ('done', 'cancel'):
                rec.th_readonly_domain = json.dumps([])
            else:
                rec.th_readonly_domain = False

    @api.depends('th_employee_id')
    def th_compute_uncomplete_goals_count(self):
        """Tính số mục tiêu chưa hoàn thành của nhân viên được đánh giá."""
        for rec in self:
            if rec.th_employee_id:
                rec.th_uncomplete_goals_count = self.env['th.appraisal.goal'].search_count([
                    ('th_employee_id', '=', rec.th_employee_id.id),
                    ('th_progression', '!=', '100')
                ])
            else:
                rec.th_uncomplete_goals_count = 0

    @api.depends('th_employee_id')
    def th_compute_appraisal_count(self):
        """Tính tổng số bản đánh giá của nhân viên được đánh giá."""
        for rec in self:
            if rec.th_employee_id:
                rec.th_appraisal_count = self.env['th.appraisal.appraisal'].with_context(active_test=False).search_count([
                    ('th_employee_id', '=', rec.th_employee_id.id)
                ])
            else:
                rec.th_appraisal_count = 0

    @api.onchange('th_employee_id')
    def th_onchange_employee_id(self):
        """Tự động lấy quản lý trực tiếp và gián tiếp làm người đánh giá."""
        # Gọi sudo() vì quyền đọc thông tin phòng ban/quản lý có thể bị giới hạn đối với nhân viên thường
        self = self.sudo()
        if self.th_employee_id:
            manager_ids = []
            direct_manager = self.th_employee_id.parent_id.id
            indirect_manager = self.th_employee_id.parent_id.parent_id.id
            if direct_manager:
                manager_ids.append(direct_manager)
            if indirect_manager:
                manager_ids.append(indirect_manager)
            self.th_manager_ids = [(6, 0, manager_ids)]

    def th_action_confirm(self):
        """Chuyển trạng thái sang Chờ đánh giá."""
        self.ensure_one()
        self.state = 'pending'

    def th_action_manager_confirm(self):
        """Quản lý xác nhận hoàn tất đánh giá."""
        self.ensure_one()
        self.state = 'manager_approved'

    def th_action_done(self):
        """Hoàn thành bản đánh giá."""
        self.ensure_one()
        self.state = 'done'

    def th_action_cancel(self):
        """Hủy bản đánh giá."""
        self.ensure_one()
        self.state = 'cancel'

    def th_action_back(self):
        """Mở lại bản đánh giá."""
        self.ensure_one()
        self.th_action_confirm()

    def _check_access(self, fields):
        """Kiểm tra quyền cập nhật thông tin feedback."""
        if self.env.context.get("skip_appraisal_check_access"):
            return
        fields = set(fields)
        if {'th_manager_feedback', 'th_is_manager_feedback_published'} & fields:
            if not all(a.th_is_can_see_manager_publish for a in self):
                raise UserError(_('The manager feedback cannot be changed by an employee.'))
        if {'th_employee_feedback'} & fields:
            if not all(a.th_is_can_see_employee_publish for a in self):
                raise UserError(_('The employee feedback cannot be changed by managers.'))

    def write(self, vals):
        self._check_access(vals.keys())
        force_published = self.env['th.appraisal.appraisal']
        if vals.get('th_is_employee_feedback_published'):
            user_employees = self.env.user.employee_ids
            force_published = self.filtered(lambda a: (a.th_is_implicit_manager or a.th_is_appraisal_manager) and not (a.th_is_employee_feedback_published or a.th_employee_id in user_employees))
        
        current_date = datetime.date.today()
        if 'state' in vals and vals['state'] in ['pending', 'done']:
            for appraisal in self:
                appraisal.th_employee_id.sudo().write({
                    'th_last_appraisal_id': appraisal.id,
                    'th_last_appraisal_date': current_date})

        if 'state' in vals and vals['state'] == 'pending':
            for appraisal in self:
                if appraisal.state != 'done':
                    appraisal.activity_feedback(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])
                    appraisal.send_appraisal()

        if 'state' in vals and vals['state'] == 'done':
            vals['th_is_employee_feedback_published'] = True
            vals['th_is_manager_feedback_published'] = True
            self.activity_feedback(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])
            body = _("The appraisal's status has been set to Done by %s") % self.env.user.name
            self.env['mail.thread'].message_notify(
                subject=_("Your Appraisal has been completed"),
                body=body,
                partner_ids=self.message_partner_ids.ids)
            self.message_post(body=body)

        if 'state' in vals and vals['state'] == 'cancel':
            self.th_meeting_ids.unlink()
            self.activity_unlink(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])

        previous_managers = {}
        if 'th_manager_ids' in vals:
            previous_managers = {x: y for x, y in self.mapped(lambda a: (a.id, a.th_manager_ids))}

        result = super(ThAppraisal, self.with_context(skip_appraisal_check_access=True)).write(vals)

        if force_published:
            for appraisal in force_published:
                role = _('Manager') if self.env.user.employee_id in appraisal.th_manager_ids else _('Appraisal Officer')
                appraisal.message_post(body=_('%(user)s decided, as %(role)s, to publish the employee\'s feedback') % {'user': self.env.user.name, 'role': role})

        if 'th_manager_ids' in vals:
            self._sync_meeting_attendees(previous_managers)

        return result

    @api.model_create_multi
    def create(self, vals_list):
        appraisals = super().create(vals_list)
        appraisals_to_send = self.env['th.appraisal.appraisal']
        for appraisal, vals in zip(appraisals, vals_list):
            if vals.get('state') and vals['state'] == 'pending':
                appraisals_to_send |= appraisal
        if appraisals_to_send:
            appraisals_to_send.send_appraisal()
        appraisals.subscribe_employees()
        return appraisals

    def read(self, fields=None, load='_classic_read'):
        """Định nghĩa bảo mật ở tầng API: ẩn phản hồi chưa xuất bản hoặc ghi chú riêng tư đối với nhân viên."""
        check_feedback = set(fields) & {'th_manager_feedback', 'th_employee_feedback'}
        check_notes = set(fields) & {'note', 'th_assessment_note_id'}
        if check_feedback:
            fields = fields + ['th_is_can_see_employee_publish', 'th_is_can_see_manager_publish', 'th_is_employee_feedback_published', 'th_is_manager_feedback_published']
        if check_notes:
            fields = fields + ['th_employee_id']
        records = super().read(fields, load)
        if check_feedback:
            for appraisal in records:
                if not appraisal['th_is_can_see_employee_publish'] and not appraisal['th_is_employee_feedback_published']:
                    appraisal['th_employee_feedback'] = _('Unpublished')
                if not appraisal['th_is_can_see_manager_publish'] and not appraisal['th_is_manager_feedback_published']:
                    appraisal['th_manager_feedback'] = _('Unpublished')
        if check_notes:
            for appraisal in records:
                if appraisal['th_employee_id'] and appraisal['th_employee_id'][0] == self.env.user.employee_id.id:
                    appraisal['note'] = _('Note')
                    appraisal['th_assessment_note_id'] = (1, _('Assessment'))
        return records

    def send_appraisal(self):
        """Gửi email thông báo và lên lịch hoạt động cho nhân viên và quản lý."""
        # Gọi sudo() để tạo activity và gửi mail hệ thống không bị lỗi phân quyền
        self = self.sudo()
        for appraisal in self:
            confirmation_mail_template = appraisal.th_company_id.th_appraisal_confirm_mail_template_id
            mapped_data = {
                **{appraisal.th_employee_id: confirmation_mail_template},
                **{manager: confirmation_mail_template for manager in appraisal.th_manager_ids}
            }
            for employee, mail_template in mapped_data.items():
                if not employee.work_email or not self.env.user.email or not mail_template:
                    continue
                ctx = {
                    'employee_to_name': appraisal.th_employee_id.name,
                    'recipient_users': employee.user_id,
                    'url': '/mail/view?model=%s&res_id=%s' % ('th.appraisal.appraisal', appraisal.id),
                }
                mail_template = mail_template.with_context(**ctx)
                subject = mail_template._render_field('subject', appraisal.ids, post_process=False)[appraisal.id]
                body = mail_template._render_field('body_html', appraisal.ids, post_process=True)[appraisal.id]
                
                mail_values = {
                    'email_from': self.env.user.email_formatted,
                    'author_id': self.env.user.partner_id.id,
                    'model': None,
                    'res_id': None,
                    'subject': subject,
                    'body_html': body,
                    'auto_delete': True,
                    'email_to': employee.work_email
                }
                template_ctx = {
                    'model_description': self.env['ir.model']._get('th.appraisal.appraisal').display_name,
                    'message': self.env['mail.message'].sudo().new(dict(body=mail_values['body_html'], record_name=_("Appraisal Request"))),
                    'company': self.env.company,
                }
                body = self.env['ir.qweb']._render('mail.mail_notification_light', template_ctx, minimal_qcontext=True, raise_if_not_found=False)
                if body:
                    mail_values['body_html'] = self.env['mail.render.mixin']._replace_local_links(body)
                else:
                    _logger.warning('QWeb template mail.mail_notification_light not found when sending appraisal confirmed mails.')

                self.env['mail.mail'].sudo().create(mail_values)

                if employee.user_id:
                    appraisal.activity_schedule(
                        'mail.mail_activity_data_todo', appraisal.th_date_close,
                        summary=_('Appraisal Form to Fill'),
                        note=_('Fill appraisal for %s') % appraisal.th_employee_id.name,
                        user_id=employee.user_id.id)

    def _sync_meeting_attendees(self, manager_ids):
        """Đồng bộ khách mời cuộc họp."""
        for appraisal in self.filtered('th_meeting_ids'):
            previous_managers = manager_ids.get(appraisal.id, self.env['hr.employee'])
            to_add = appraisal.th_manager_ids - previous_managers
            to_del = previous_managers - appraisal.th_manager_ids
            if to_add or to_del:
                appraisal.th_meeting_ids.write({
                    'partner_ids': [
                        *[(3, x) for x in to_del.mapped('user_id.partner_id').ids],
                        *[(4, x) for x in to_add.mapped('user_id.partner_id').ids],
                    ]
                })

    def subscribe_employees(self):
        """Tự động đăng ký nhân viên và quản lý theo dõi trao đổi (Chatter)."""
        for appraisal in self:
            partners = appraisal.th_manager_ids.mapped('user_id.partner_id') | appraisal.th_employee_id.user_id.partner_id
            appraisal.message_subscribe(partner_ids=partners.ids)

    def th_action_calendar_event(self):
        """Tạo lịch họp phỏng vấn cuối cùng."""
        self.ensure_one()
        partners = self.th_manager_ids.mapped('user_id.partner_id') | self.th_employee_id.user_id.partner_id | self.env.user.partner_id
        action = self.env["ir.actions.actions"]._for_xml_id("calendar.action_calendar_event")
        action['context'] = {
            'default_partner_ids': partners.ids,
            'default_res_model': 'th.appraisal.appraisal',
            'default_res_id': self.id,
            'default_name': _('Appraisal of %s') % self.th_employee_id.name,
        }
        return action

    def th_action_open_employee_appraisals(self):
        """Xem lịch sử đánh giá của nhân viên."""
        self.ensure_one()
        return {
            'name': _('Previous Appraisals'),
            'res_model': 'th.appraisal.appraisal',
            'view_mode': 'tree,kanban,form,calendar,activity',
            'views': [(False, 'tree'), (False, 'kanban'), (False, 'form'), (False, 'calendar'), (False, 'activity')],
            'domain': [('th_employee_id', '=', self.th_employee_id.id)],
            'type': 'ir.actions.act_window',
            'target': 'current',
            'context': {
                'search_default_groupby_th_date_close': True,
            }
        }

    def th_action_open_goals(self):
        """Mở danh sách các mục tiêu công việc."""
        self.ensure_one()
        return {
            'name': _('%s Goals') % self.th_employee_id.name,
            'view_mode': 'kanban,tree,form,graph',
            'res_model': 'th.appraisal.goal',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('th_employee_id', '=', self.th_employee_id.id)],
            'context': {'default_th_employee_id': self.th_employee_id.id},
        }

    def th_action_send_appraisal_request(self):
        """Gửi yêu cầu đánh giá qua email."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'th.request.appraisal',
            'target': 'new',
            'name': _('Yêu cầu đánh giá'),
            'context': {'default_th_appraisal_id': self.id},
        }
