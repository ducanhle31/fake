# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import date
from odoo.http import request


class OverTimeRequest(models.Model):
    _name = 'th.overtime.request'
    _description = 'Overtime request'
    _inherit = ['mail.thread']

    def _get_current_employee(self):
        return self.env.user.employee_id.id

    _sql_constraints = [
        ('unique_overtime_request_name', 'unique (name)', _('Duplicated Code!')),
        ('check_overtime_working_hours', 'CHECK(overtime_from < overtime_to)', _('Invalid overtime working hours!'))
    ]

    name = fields.Char('Request no', copy=False)
    requested_by = fields.Many2one('hr.employee', string='Requested by', default=_get_current_employee)
    department_id = fields.Many2one('hr.department', string='Department', related='requested_by.department_id')
    overtime_from = fields.Datetime('From', default=date.today())
    overtime_to = fields.Datetime('To', default=date.today())
    duration = fields.Float('Duration', compute='_compute_duration', store=True)
    reject_reason = fields.Text('Reject Reason')
    description = fields.Text('Description')
    state = fields.Selection([('draft', 'Draft'),
                              ('wait_supervisor_approve', 'Waiting for supervisor Approve'),
                              ('wait_finance_approve', 'Waiting for Finance Dept Approve'),
                              ('done', 'Done'),
                              ('rejected', 'Rejected'), ],
                             default='draft', copy=False, tracking=True)
    is_invisilbe_wait_supervisor = fields.Boolean(default=True, compute='_compute_is_invisilbe_wait_supervisor')
    is_invisilbe_wait_fiance_dept = fields.Boolean(default=True, compute='_compute_is_invisilbe_wait_fiance_dept')
    is_invisible_request_approval = fields.Boolean(default=True, compute='_compute_is_invisible_request_approval')

    def _compute_is_invisilbe_wait_supervisor(self):
        for rec in self:
            if rec.state == 'wait_supervisor_approve' and rec.department_id.manager_id.user_id.id == rec.env.user.id:
                rec.is_invisilbe_wait_supervisor = False
            else:
                rec.is_invisilbe_wait_supervisor = True

    def _compute_is_invisilbe_wait_fiance_dept(self):
        user_in_charge_id = self.env['ir.config_parameter'].sudo().get_param('th_responsible_fiance_dept_approve', default=False)
        for rec in self:
            if rec.state == 'wait_finance_approve' and int(user_in_charge_id) == rec.env.user.id:
                rec.is_invisilbe_wait_fiance_dept = False
            else:
                rec.is_invisilbe_wait_fiance_dept = True

    def _compute_is_invisible_request_approval(self):
        for rec in self:
            if rec.state == 'draft' and rec.requested_by.user_id.id == rec.env.user.id:
                rec.is_invisible_request_approval = False
            else:
                rec.is_invisible_request_approval = True


    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('overtime.request.sequence')
        res = super(OverTimeRequest, self).create(vals)
        return res

    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError(_('You only can delete request in Draft state !'))
        return super(OverTimeRequest, self).unlink()

    def action_send_ot_request(self):
        if self.state != 'draft':
            return
        self.state = 'wait_supervisor_approve'
        url = self.get_current_record_url()
        receiver = self.department_id.manager_id
        template_id = self.env.ref('th_payroll.th_overtime_request_wait_template').id
        self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_supervisor_approve(self):
        if self.state != 'wait_supervisor_approve':
            return
        self.state = 'wait_finance_approve'

        responsible_user_id = self.env['ir.config_parameter'].sudo().get_param('th_responsible_fiance_dept_approve', default=False)
        receiver = self.env['res.users'].browse([int(responsible_user_id)])
        template_id = self.env.ref('th_payroll.th_overtime_request_wait_template').id
        self.send_notification_email(receiver.name, receiver.login, template_id)

    def action_done(self):
        if self.state != 'wait_finance_approve':
            return
        self.state = 'done'
        receiver = self.requested_by
        template_id = self.env.ref('th_payroll.th_overtime_request_done_template').id
        self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_back_to_draft(self):
        if self.state != 'rejected':
            return
        self.state = 'draft'
        self.reject_reason = False

    def action_reject1(self):
        return self.action_open_popup_reject()

    def action_reject2(self):
        return self.action_open_popup_reject()

    def action_open_popup_reject(self):
        if self.state not in ('wait_supervisor_approve', 'wait_finance_approve'):
            return

        return {
            'name': _('Reject Overtime Request'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.overtime.request',
            'view_id': self.env.ref('th_payroll.reject_overtime_request_view_form').id,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_reject(self):
        if self.state not in ('wait_supervisor_approve', 'wait_finance_approve'):
            return
        self.state = 'rejected'
        receiver = self.requested_by
        template_id = self.env.ref('th_payroll.th_overtime_request_reject_template').id
        self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_draft_selected_records(self):
        for rec in self:
            rec.state = 'draft'

    @api.depends('overtime_from', 'overtime_to')
    def _compute_duration(self):
        if not self.overtime_from or not self.overtime_to:
            self.duration = 0
        else:
            duration = (self.overtime_to - self.overtime_from).total_seconds() / 3600
            self.duration = round(duration, 2)

    def get_current_record_url(self):
        url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=th.overtime.request' % (request.env.cr.dbname, self.id)
        return url

    def send_notification_email(self, receive_name, receive_email, template_id):
        url = self.get_current_record_url()
        template = self.env['mail.template'].browse(template_id)
        ctx = {
            'receive_name': receive_name,
            'email_to': receive_email,
            'url': url
        }
        template.with_context(ctx).send_mail(self.id, force_send=True)