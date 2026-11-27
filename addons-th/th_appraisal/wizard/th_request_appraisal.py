# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools, _
from odoo.exceptions import UserError
from odoo.tools import html_sanitize, is_html_empty
import logging

_logger = logging.getLogger(__name__)

class ThRequestAppraisal(models.TransientModel):
    """Wizard gửi yêu cầu đánh giá"""
    _name = 'th.request.appraisal'
    _inherit = 'mail.composer.mixin'
    _description = "Yêu cầu đánh giá"

    th_appraisal_id = fields.Many2one('th.appraisal.appraisal')
    user_body = fields.Html('User Contents')
    email_from = fields.Char(
        'From',
        default=lambda self: self.env.user.email_formatted,
    )
    author_id = fields.Many2one(
        'res.partner', 'Author',
        default=lambda self: self.env.user.partner_id.id,
    )
    th_employee_id = fields.Many2one('hr.employee', 'Appraisal Employee')
    recipient_ids = fields.Many2many('res.partner', string='Người nhận')

    @api.model
    def default_get(self, fields):
        """Khởi tạo giá trị mặc định cho wizard."""
        if not self.env.user.email:
            raise UserError(_("Unable to post message, please configure the sender's email address."))
        result = super(ThRequestAppraisal, self).default_get(fields)
        if not set(fields) & set(['th_employee_id', 'template_id', 'recipient_ids']):
            return result
        if self.env.context.get('default_th_appraisal_id'):
            appraisal = self.env['th.appraisal.appraisal'].browse(self.env.context['default_th_appraisal_id'])
            employee = appraisal.th_employee_id
            managers = appraisal.th_manager_ids
            if self.env.user.employee_id in managers:
                template = self.env.ref('th_appraisal.mail_template_appraisal_request', raise_if_not_found=False)
                recipients = self._get_recipients(employee)
            elif employee.user_id == self.env.user:
                template = self.env.ref('th_appraisal.mail_template_appraisal_request_from_employee', raise_if_not_found=False)
                recipients = self._get_recipients(managers)
            else:
                template = self.env.ref('th_appraisal.mail_template_appraisal_request', raise_if_not_found=False)
                recipients = self._get_recipients(employee | managers)

            result.update({
                'template_id': template.id if template else False,
                'recipient_ids': recipients.ids,
                'th_employee_id': employee.id,
                'th_appraisal_id': appraisal.id,
            })
        return result

    @api.model
    def _get_recipients(self, employees):
        """Lấy danh sách các đối tác để gửi email."""
        partners = self.env['res.partner']
        employees_with_user = employees.filtered('user_id')

        for employee in employees_with_user:
            partners |= employee.user_id.partner_id

        for employee in employees - employees_with_user:
            if employee.work_email:
                name_email = tools.formataddr((employee.name, employee.work_email))
                # Gọi sudo() để tìm hoặc tạo đối tác từ địa chỉ mail ngoài
                partners |= self.env['res.partner'].sudo().find_or_create(name_email)
        return partners

    @api.depends('th_employee_id')
    def _compute_subject(self):
        """Tính toán tiêu đề thư dựa trên template mẫu."""
        for wizard in self.filtered('th_employee_id'):
            if wizard.template_id:
                # Gọi sudo() để render thông tin người gửi
                wizard.subject = self.sudo()._render_template(wizard.template_id.subject, 'res.users', self.env.user.ids, post_process=True)[self.env.user.id]

    @api.depends('template_id', 'recipient_ids')
    def _compute_body(self):
        """Tính toán nội dung thư dựa trên template mẫu."""
        for wizard in self:
            user_body = wizard.user_body
            user_body = user_body if not is_html_empty(html_sanitize(user_body, strip_style=True, strip_classes=True)) else False
            if wizard.template_id:
                ctx = {
                    'employee_to_name': ', '.join(wizard.recipient_ids.sorted('name').mapped('name')),
                    'author_name': wizard.author_id.name,
                    'author_mail': wizard.author_id.email,
                    'recipient_users': wizard.recipient_ids.mapped('user_ids'),
                    'url': "ctx['url']",
                    'user_body': user_body
                }
                # Gọi sudo() để kết xuất template mẫu
                wizard.body = self.with_context(ctx).sudo()._render_template(wizard.template_id.body_html, 'res.users', self.env.user.ids, post_process=False, engine='qweb')[self.env.user.id]
            elif not wizard.body:
                wizard.body = ''

    def _compute_can_edit_body(self):
        """Bật cờ cho phép soạn thảo nội dung thư."""
        for record in self:
            record.can_edit_body = True

    @api.depends('subject')
    def _compute_render_model(self):
        """Chỉ định đối tượng kết xuất thư."""
        self.render_model = 'th.appraisal.appraisal'

    def action_invite(self):
        """Gửi email lời mời thực hiện đánh giá."""
        self.ensure_one()
        appraisal = self.th_appraisal_id
        appraisal.message_subscribe(partner_ids=self.recipient_ids.ids)

        ctx = {
            'url': '/mail/view?model=%s&res_id=%s' % ('th.appraisal.appraisal', appraisal.id),
        }
        context_self = self.with_context(ctx)
        subject = context_self._render_field('subject', appraisal.ids, post_process=False)[appraisal.id]
        body = context_self._render_field('body', appraisal.ids, engine='qweb', post_process=True)[appraisal.id]

        appraisal.message_post(
            subject=subject,
            body=body,
            message_type='comment',
            email_from=self.author_id.email,
            email_layout_xmlid='mail.mail_notification_light',
            partner_ids=self.recipient_ids.ids)

        return {
            'view_mode': 'form',
            'res_model': 'th.appraisal.appraisal',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'res_id': appraisal.id,
        }
