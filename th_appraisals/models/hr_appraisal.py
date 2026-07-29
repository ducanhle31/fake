# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
import json
import datetime
import logging
import pytz


class HrAppraisal(models.Model):
    _inherit = 'hr.appraisal'

    employee_feedback_published = fields.Boolean(string="Employee Feedback Published", tracking=True, default=True)
    manager_feedback_published = fields.Boolean(string="Manager Feedback Published", tracking=True, default=True)
    date_close = fields.Date(
        string='Appraisal Date',
        help='Date of the appraisal, automatically updated when the appraisal is Done or Cancelled.', required=True,
        index=True,
        default=lambda self: date.today() + relativedelta(days=+7))
    hr_appraisal_run_id = fields.Many2one('hr.appraisal.run', string='Appraisal run', ondelete='restrict')
    hr_appraisal_type_id = fields.Many2one('hr.appraisal.type', string='Appraisal type', ondelete='restrict')
    state = fields.Selection(
        [('new', 'CHỜ XÁC NHẬN'),
         ('pending', 'ĐÃ ĐƯỢC XÁC NHẬN'),
         ('manager_approved', 'QLTT ĐÃ XÁC NHẬN'),
         ('done', 'HOÀN THÀNH'),
         ('cancel', "ĐÃ HỦY")],
        string='Status', tracking=True, required=True, copy=False,
        default='new', index=True, group_expand='_group_expand_states')
    th_check_user = fields.Boolean(string="Kiểm tra user là nhân viên", compute='_th_check_user', default=False)
    readonly_domain = fields.Char(compute="_compute_readonly_domain")

    @api.depends('manager_ids')
    def _th_check_user(self):
        """Check if the current user is an employee."""
        for rec in self:
            if rec.env.user.employee_id.id in rec.manager_ids.ids or rec.env.user.has_group('hr_appraisal.group_hr_appraisal_manager'):
                rec.th_check_user = True
            else:
                rec.th_check_user = False

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        self = self.sudo()  # fields are not on the employee public
        if self.employee_id:
            manager_ids = []
            direct_manager = self.employee_id.parent_id.id
            indirect_manager = self.employee_id.parent_id.parent_id.id
            if direct_manager:
                manager_ids.append(direct_manager)
            if indirect_manager:
                manager_ids.append(indirect_manager)
            self.manager_ids = [(6, 0, manager_ids)]

    @api.depends('department_id', 'hr_appraisal_type_id')
    def _compute_employee_feedback(self):
        for appraisal in self.filtered(lambda a: a.state == 'new'):
            if appraisal.hr_appraisal_type_id:
                appraisal.employee_feedback = appraisal.hr_appraisal_type_id.appraisal_employee_feedback_template
                continue
            appraisal.employee_feedback = appraisal.department_id.employee_feedback_template if appraisal.department_id.custom_appraisal_templates \
                else appraisal.company_id.appraisal_employee_feedback_template

    @api.depends('department_id', 'hr_appraisal_type_id')
    def _compute_manager_feedback(self):
        for appraisal in self.filtered(lambda a: a.state == 'new'):
            if appraisal.hr_appraisal_type_id:
                appraisal.manager_feedback = appraisal.hr_appraisal_type_id.appraisal_manager_feedback_template
                continue
            appraisal.manager_feedback = appraisal.department_id.manager_feedback_template if appraisal.department_id.custom_appraisal_templates \
                else appraisal.company_id.appraisal_manager_feedback_template

    def th_action_manager_confirm(self):
        self.state = 'manager_approved'

    def _compute_readonly_domain(self):
        for rec in self:
            if (rec.state != 'new' and self.env.user.id == rec.employee_id.user_id.id) or rec.state in ('done', 'cancel'):
                rec.readonly_domain = json.dumps([])
            else:
                rec.readonly_domain = False

    def _check_access(self, fields):
        # Chỉ skip khi có context flag, còn lại vẫn chạy chuẩn
        if self.env.context.get("skip_appraisal_check_access"):
            return
        return super()._check_access(fields)

    def write(self, vals):
        force_published = self.env['hr.appraisal']
        if vals.get('employee_feedback_published'):
            user_employees = self.env.user.employee_ids
            force_published = self.filtered(lambda a: (a.is_implicit_manager or a.is_appraisal_manager) and not (a.employee_feedback_published or a.employee_id in user_employees))
        current_date = datetime.date.today()
        if 'state' in vals and vals['state'] in ['pending', 'done']:
            for appraisal in self:
                appraisal.employee_id.sudo().write({
                    'last_appraisal_id': appraisal.id,
                    'last_appraisal_date': current_date})
        if 'state' in vals and vals['state'] == 'pending':
            for appraisal in self:
                if appraisal.state != 'done':
                    appraisal.activity_feedback(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])
                    appraisal.send_appraisal()
        if 'state' in vals and vals['state'] == 'done':
            vals['employee_feedback_published'] = True
            vals['manager_feedback_published'] = True
            self.activity_feedback(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])
            self._appraisal_plan_post()
            body = _("The appraisal's status has been set to Done by %s", self.env.user.name)
            self.env['mail.thread'].message_notify(
                subject=_("Your Appraisal has been completed"),
                body=body,
                partner_ids=appraisal.message_partner_ids.ids)
            appraisal.message_post(body=body)
        if 'state' in vals and vals['state'] == 'cancel':
            self.meeting_ids.unlink()
            self.activity_unlink(['mail.mail_activity_data_meeting', 'mail.mail_activity_data_todo'])
        previous_managers = {}
        if 'manager_ids' in vals:
            previous_managers = {x: y for x, y in self.mapped(lambda a: (a.id, a.manager_ids))}
        result = super(HrAppraisal,self.with_context(skip_appraisal_check_access=True)).write(vals)
        if force_published:
            for appraisal in force_published:
                role = _('Manager') if self.env.user.employee_id in appraisal.manager_ids else _('Appraisal Officer')
                appraisal.message_post(body=_('%(user)s decided, as %(role)s, to publish the employee\'s feedback', user=self.env.user.name, role=role))
        if 'manager_ids' in vals:
            self._sync_meeting_attendees(previous_managers)
        return result