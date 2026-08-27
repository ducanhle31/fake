# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime, date
from odoo.http import request
from dateutil.relativedelta import relativedelta


class SalaryAdvanceRequest(models.Model):
    _name = 'th.salary.advance.request'
    _description = 'Salary advance request '
    _inherit = ['mail.thread']

    _sql_constraints = [
        ('unique_salary_advance_request_name', 'unique (name)', _('Duplicated Code!')),
    ]

    def _get_current_employee(self):
        return self.env.user.employee_id

    def _get_current_limit_percentage(self):
        limit_advance_percentage = self.env['ir.config_parameter'].sudo().get_param('th_limit_salary_advance',
                                                                                    default=False)
        return float(limit_advance_percentage)

    name = fields.Char('Request no', copy=False)
    requested_by = fields.Many2one('hr.employee', string='Requested by', default=_get_current_employee)
    wage = fields.Monetary('Wage', related='requested_by.contract_id.wage')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    limit_advance_percentage = fields.Float('Limit advance', default=_get_current_limit_percentage, readonly=True)
    limit_advance_month = fields.Monetary('Limit advance month', compute='_compute_limit_advance_month')
    remaining_month = fields.Monetary('Remaining this month', compute='_compute_remaining_month')
    department_id = fields.Many2one('hr.department', string='Department')
    company_id = fields.Many2one('res.company', string='Company')
    creation_date = fields.Datetime('Creation date', default=datetime.today(), copy=False)
    requested_value = fields.Monetary('Requested value')
    rejected_reason = fields.Text('Reject Reason')

    state = fields.Selection([('draft', 'Draft'),
                              ('wait_supervisor_approve', 'Waiting for supervisor Approve'),
                              ('wait_finance_approve', 'Waiting for Finance Dept Approve'),
                              ('wait_paid', 'Waiting for paid'),
                              ('paid', 'Paid'),
                              ('rejected', 'Rejected'), ],
                             default='draft', copy=False, tracking=True)

    is_invisilbe_wait_supervisor = fields.Boolean(default=True, compute='_compute_is_invisilbe_wait_supervisor')
    is_invisilbe_wait_fiance_dept = fields.Boolean(default=True, compute='_compute_is_invisilbe_wait_fiance_dept')
    is_invisible_request_approval = fields.Boolean(default=True, compute='_compute_is_invisible_request_approval')
    is_invisible_paid = fields.Boolean(default=True, compute='_compute_is_invisible_paid')
    is_readonly_value = fields.Boolean(default=False, compute='_compute_is_readonly_value')
    sa_approved_by = fields.Many2one('hr.employee', string='SA approved by', readonly=True)
    sa_approved_on = fields.Datetime('SA approved on', readonly=True)
    fd_approved_by = fields.Many2one('hr.employee', string='FD approved by', readonly=True)
    fd_approved_on = fields.Datetime('FD approved on', readonly=True)
    rejected_by = fields.Many2one('hr.employee', string='Rejected by', readonly=True)
    rejected_on = fields.Datetime('Rejected on', readonly=True)
    paid_by = fields.Many2one('hr.employee', string='Paid by', readonly=True)
    paid_on = fields.Datetime('Paid on', readonly=True)
    salary_advance_request_ids = fields.Many2many('th.salary.advance.request', string='Salary advance request',
                                                  compute='_compute_salary_advance_request_ids')
    registration_number = fields.Char(string='Registration Number of the Employee')
    request_type = fields.Selection([('person', 'Person'), ('department', 'Department'), ('company', 'Company')],
                                    string='Type', default='person')
    money_type = fields.Selection([('fixed', 'Fixed value'), ('percentage', 'Percentage')], string="Money type",
                                  default='fixed')
    salary_advance_line_ids = fields.One2many('th.salary.advance.line', 'salary_advance_id')
    percentage = fields.Float("Percentage")

    def _compute_is_invisilbe_wait_supervisor(self):
        for rec in self:
            if rec.state == 'wait_supervisor_approve' and (
                    rec.department_id.manager_id.user_id.id == rec.env.user.id or self.user_has_groups(
                    'hr_payroll.group_hr_payroll_manager')):
                rec.is_invisilbe_wait_supervisor = False
            else:
                rec.is_invisilbe_wait_supervisor = True

    def _compute_is_invisilbe_wait_fiance_dept(self):
        for rec in self:
            if rec.state == 'wait_finance_approve' and (
                    rec.requested_by.contract_id.hr_responsible_id.id == rec.env.user.id or self.user_has_groups(
                    'hr_payroll.group_hr_payroll_manager')):
                rec.is_invisilbe_wait_fiance_dept = False
            else:
                rec.is_invisilbe_wait_fiance_dept = True

    def _compute_is_invisible_request_approval(self):
        for rec in self:
            if rec.state == 'draft' and (rec.requested_by.user_id.id == rec.env.user.id or self.user_has_groups(
                    'hr_payroll.group_hr_payroll_manager')):
                rec.is_invisible_request_approval = False
            else:
                rec.is_invisible_request_approval = True

    def _compute_is_invisible_paid(self):
        for rec in self:
            if rec.state == 'wait_paid' and (
                    rec.requested_by.contract_id.hr_responsible_id.id == rec.env.user.id or self.user_has_groups(
                    'hr_payroll.group_hr_payroll_manager')):
                rec.is_invisible_paid = False
            else:
                rec.is_invisible_paid = True

    def _compute_is_readonly_value(self):
        for rec in self:
            if rec.state == 'draft':
                rec.is_readonly_value = False
            elif rec.requested_by.contract_id.hr_responsible_id.id != rec.env.user.id or rec.state == 'paid':
                rec.is_readonly_value = True
            else:
                rec.is_readonly_value = False

    @api.depends('wage', 'limit_advance_percentage')
    def _compute_limit_advance_month(self):
        for rec in self:
            rec.limit_advance_month = rec.limit_advance_percentage * rec.wage

    @api.depends('requested_by', 'creation_date')
    def _compute_salary_advance_request_ids(self):
        creation_date = self.creation_date
        month = creation_date.month
        year = creation_date.year
        from_date = date(year=year, month=month, day=1)
        to_date = from_date + relativedelta(months=1)
        for rec in self:
            request_this_month = rec.env['th.salary.advance.request'].search([
                ('request_type', '=', 'person'),
                ('creation_date', '>=', from_date),
                ('creation_date', '<', to_date),
                ('requested_by', '=', self.requested_by.id),
                ('state', 'not in', ('draft', 'rejected'))
            ])
            rec.salary_advance_request_ids = request_this_month

    @api.depends('limit_advance_month', 'salary_advance_request_ids')
    def _compute_remaining_month(self):
        for rec in self:
            rec.remaining_month = rec.limit_advance_month - sum(
                rec.salary_advance_request_ids.mapped('requested_value'))

    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError(_('You only can delete request in Draft state !'))
        return super(SalaryAdvanceRequest, self).unlink()

    def action_send_salary_advance_request(self):
        if self.state != 'draft':
            return
        if self.request_type == 'person':
            self.validate_limit_salary_advance()
        self.state = 'wait_supervisor_approve'
        # receiver = self.department_id.manager_id
        # template_id = self.env.ref('th_payroll.th_salary_advance_request_wait_template').id
        # self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_back_to_draft(self):
        if self.state != 'rejected':
            return
        self.state = 'draft'
        self.rejected_reason = False

    def action_supervisor_approve(self):
        if self.state != 'wait_supervisor_approve':
            return
        self.state = 'wait_finance_approve'
        self.sa_approved_by = self.env.user.employee_id
        self.sa_approved_on = datetime.today()
        # responsible_user_id = self.requested_by.contract_id.hr_responsible_id
        # template_id = self.env.ref('th_payroll.th_salary_advance_request_wait_template').id
        # self.send_notification_email(responsible_user_id.name, responsible_user_id.login, template_id)

    def action_fiance_dept_approve(self):
        if self.state != 'wait_finance_approve':
            return
        self.state = 'wait_paid'
        self.fd_approved_by = self.env.user.employee_id
        self.fd_approved_on = datetime.today()
        # responsible_user_id = self.requested_by.contract_id.hr_responsible_id
        # template_id = self.env.ref('th_payroll.th_salary_advance_request_wait_template').id
        # self.send_notification_email(responsible_user_id.name, responsible_user_id.login, template_id)

    def action_paid(self):
        if self.state != 'wait_paid':
            return
        self.state = 'paid'
        self.paid_by = self.env.user.employee_id
        self.paid_on = datetime.today()
        self.salary_advance_line_ids.write({'state': '1'})
        # receiver = self.requested_by
        # template_id = self.env.ref('th_payroll.th_salary_advance_request_done_template').id
        # self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_reject1(self):
        return self.action_open_popup_reject()

    def action_reject2(self):
        return self.action_open_popup_reject()

    def action_reject3(self):
        return self.action_open_popup_reject()

    def action_open_popup_reject(self):
        if self.state not in ('wait_supervisor_approve', 'wait_finance_approve', 'wait_paid'):
            return

        return {
            'name': _('Reject Salary Advance Request'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.salary.advance.request',
            'view_id': self.env.ref('th_payroll.reject_salary_advance_view_form').id,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_open_current_month_list(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _(f"{self.requested_by.name}'s salary advance request history"),
            'view_mode': 'tree,form',
            'res_model': 'th.salary.advance.request',
            'domain': [('id', 'in', self.salary_advance_request_ids.ids)],
            'context': {'group_by': 'creation_date:month'}
        }

    def action_reject(self):
        if self.state not in ('wait_supervisor_approve', 'wait_finance_approve', 'wait_paid'):
            return
        self.state = 'rejected'
        self.sa_approved_by = False
        self.sa_approved_on = False
        self.fd_approved_by = False
        self.fd_approved_on = False
        self.paid_by = False
        self.paid_on = False
        self.rejected_by = self.env.user.employee_id
        self.rejected_on = datetime.today()
        # receiver = self.requested_by
        # template_id = self.env.ref('th_payroll.th_salary_advance_request_reject_template').id
        # self.send_notification_email(receiver.name, receiver.work_email, template_id)

    def action_draft_selected_records(self):
        for rec in self:
            rec.state = 'draft'

    def get_current_record_url(self):
        url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=th.salary.advance.request' % (request.env.cr.dbname, self.id)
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

    def validate_limit_salary_advance(self):
        for rec in self:
            if rec.requested_value > rec.remaining_month:
                raise ValidationError(_("This month's salary advance limit has been exceeded!"))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('salary.advance.request.sequence')
        res = super().create(vals_list)
        for rec in res:
            if self._context.get('import_file') and rec.registration_number:
                rec.write({'requested_by': self.env['hr.employee'].search(
                    [('registration_number', '=', rec.registration_number)]),
                           'state': 'paid'})
        return res

    def clear_department_company(self):
        for rec in self:
            rec.department_id = False
            rec.company_id = False

    @api.onchange('request_type')
    def _onchange_request_type(self):
        self.clear_department_company()
        for rec in self:
            rec.salary_advance_line_ids = False
            if rec.request_type != 'person':
                return
            rec.salary_advance_line_ids = [(0, 0, {'employee_id': rec.env.user.employee_id,
                                                   'request_date': rec.creation_date,
                                                   'state': '0'})]

    @api.onchange('department_id')
    def _onchange_department_id(self):
        for rec in self:
            if not rec.department_id:
                return
            rec.company_id = False
            rec.salary_advance_line_ids = False
            rec.salary_advance_line_ids = [(0, 0, {'employee_id': employee,
                                                   'request_date': rec.creation_date,
                                                   'state': '0'}) for employee in rec.sudo().department_id.member_ids]

    @api.onchange('company_id')
    def _onchange_company_id(self):
        for rec in self:
            if not rec.company_id:
                return
            rec.department_id = False
            rec.salary_advance_line_ids = False
            employee_ids = rec.sudo().env['hr.employee'].search([('company_id', '=', rec.company_id.id)])
            rec.salary_advance_line_ids = [(0, 0, {'employee_id': employee,
                                                   'request_date': rec.creation_date,
                                                   'state': '0'}) for employee in employee_ids]

    @api.onchange('requested_value')
    def _onchange_requested_value(self):
        for rec in self:
            if not rec.requested_value:
                return
            rec.salary_advance_line_ids._compute_amount()

    @api.onchange('percentage')
    def _onchange_percentage(self):
        for rec in self:
            if not rec.percentage:
                return
            rec.salary_advance_line_ids._compute_amount()