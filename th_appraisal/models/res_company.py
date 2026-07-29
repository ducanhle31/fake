# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from dateutil.relativedelta import relativedelta
import datetime

class ResCompany(models.Model):
    """Kế thừa thiết lập công ty để cấu hình Appraisal Plan"""
    _inherit = "res.company"

    def _get_default_employee_feedback_template(self):
        """Mẫu phản hồi mặc định của nhân viên."""
        return """
    <p><b>Does my company recognize my value ?</b></p><p><br><br></p>
    <p><b>What are the elements that would have the best impact on my work performance?</b></p><p><br><br></p>
    <p><b>What are my best achievement(s) since my last appraisal?</b></p><p><br><br></p>
    <p><b>What do I like / dislike about my job, the company or the management?</b></p><p><br><br></p>
    <p><b>How can I improve (skills, attitude, etc)?</b></p><p><br><br></p>"""

    def _get_default_manager_feedback_template(self):
        """Mẫu phản hồi mặc định của quản lý."""
        return """
    <p><b>What are the responsibilities that the employee performs effectively?</b></p><p><br><br></p>
    <p><b>How could the employee improve?</b></p><p><br><br></p>
    <p><b>Short term (6-months) actions / decisions / objectives</b></p><p><br><br></p>
    <p><b>Long term (>6months) career discussion, where does the employee want to go, how to help him reach this path?</b></p><p><br><br></p>"""

    def _get_default_appraisal_confirm_mail_template(self):
        """Mẫu email xác nhận đánh giá mặc định."""
        return self.env.ref('th_appraisal.mail_template_appraisal_confirm', raise_if_not_found=False)

    th_appraisal_plan = fields.Boolean(string='Tự động tạo đánh giá', default=True)
    th_assessment_note_line_ids = fields.One2many('th.appraisal.note', 'th_company_id', string="Danh sách xếp hạng")
    th_appraisal_employee_feedback_template = fields.Html(default=_get_default_employee_feedback_template, string="Mẫu phản hồi nhân viên mặc định")
    th_appraisal_manager_feedback_template = fields.Html(default=_get_default_manager_feedback_template, string="Mẫu phản hồi quản lý mặc định")
    th_appraisal_confirm_mail_template_id = fields.Many2one(
        'mail.template', domain="[('model', '=', 'th.appraisal.appraisal')]",
        default=_get_default_appraisal_confirm_mail_template, string="Mẫu email xác nhận đánh giá")
    th_duration_after_recruitment = fields.Integer(string="Tạo đánh giá sau tuyển dụng (tháng)", default=6)
    th_duration_first_appraisal = fields.Integer(string="Tạo đánh giá thứ nhất sau (tháng)", default=6)
    th_duration_next_appraisal = fields.Integer(string="Tạo đánh giá tiếp theo sau (tháng)", default=12)

    _sql_constraints = [
        ('positif_number_months',
         'CHECK(th_duration_after_recruitment > 0 AND th_duration_first_appraisal > 0 AND th_duration_next_appraisal > 0)',
         "The duration time must be bigger or equal to 1 month."),
    ]

    @api.model
    def _get_default_assessment_note_ids(self):
        """Lấy các đánh giá xếp hạng mặc định."""
        return [
            (0, 0, {'name': _('Needs improvement'), 'sequence': 1}),
            (0, 0, {'name': _('Meets expectations'), 'sequence': 2}),
            (0, 0, {'name': _('Exceeds expectations'), 'sequence': 3}),
            (0, 0, {'name': _('Strongly Exceed Expectations'), 'sequence': 4}),
        ]

    @api.model_create_multi
    def create(self, vals_list):
        """Khởi tạo các xếp hạng mặc định khi tạo mới công ty."""
        res = super().create(vals_list)
        default_notes = self._get_default_assessment_note_ids()
        res.sudo().write({'th_assessment_note_line_ids': default_notes})
        return res

    def _run_employee_appraisal_plans(self):
        """Hàm CRON tự động quét tạo đánh giá theo kế hoạch định kỳ."""
        companies = self.env['res.company'].search([('th_appraisal_plan', '=', True)])
        days = int(self.env['ir.config_parameter'].sudo().get_param('th_appraisal.appraisal_create_in_advance_days', 8))
        current_date = datetime.date.today() + relativedelta(days=days)

        for company in companies:
            domain = company._get_appraisal_plan_domain(current_date)
            all_employees = self.env['hr.employee'].search(domain)
            if all_employees:
                appraisals = company._create_new_appraisal(all_employees)
                company._generate_activities(appraisals)

    def _create_new_appraisal(self, employees):
        """Tạo mới bản đánh giá nhân viên."""
        days = int(self.env['ir.config_parameter'].sudo().get_param('th_appraisal.appraisal_create_in_advance_days', 8))
        close_date = datetime.date.today() + relativedelta(days=days)
        appraisal_values = [{
            'th_company_id': employee.company_id.id,
            'th_employee_id': employee.id,
            'th_date_close': close_date,
            'th_manager_ids': [(6, 0, employee.parent_id.ids)] if employee.parent_id else False,
        } for employee in employees]
        return self.env['th.appraisal.appraisal'].create(appraisal_values)

    def _get_appraisal_plan_domain(self, current_date):
        """Lấy danh sách nhân viên cần được tạo bản đánh giá tự động."""
        self.ensure_one()
        domain = [
            ('company_id', '=', self.id),
            ('th_ongoing_appraisal_count', '=', 0),
            '|',
                '&',
                    '&',
                    ('th_appraisal_count', '=', 0),
                    ('create_date', '>', current_date - relativedelta(months=self.th_duration_after_recruitment + 1, day=1)),
                    ('create_date', '<=', current_date - relativedelta(months=self.th_duration_after_recruitment, day=31)),
            '|',
                '&',
                    ('th_appraisal_count', '=', 1),
                    ('th_last_appraisal_date', '<=', current_date - relativedelta(months=self.th_duration_first_appraisal)),
                '&',
                    ('th_appraisal_count', '>', 1),
                    ('th_last_appraisal_date', '<=', current_date - relativedelta(months=self.th_duration_next_appraisal))
        ]
        return domain

    def _generate_activities(self, appraisals):
        """Sinh hoạt động nhắc nhở đối với các đánh giá tự động được tạo."""
        self.ensure_one()
        today = fields.Date.today()
        for appraisal in appraisals:
            employee = appraisal.th_employee_id
            managers = appraisal.th_manager_ids
            last_appraisal_months = 0
            if employee.th_last_appraisal_date:
                last_appraisal_months = (today.year - employee.th_last_appraisal_date.year) * 12 + (today.month - employee.th_last_appraisal_date.month)
            if employee.user_id:
                if employee.th_appraisal_count == 1:
                    months = (appraisal.th_date_close.year - employee.create_date.year) * 12 + (appraisal.th_date_close.month - employee.create_date.month)
                    note = _("You arrived %s months ago. Your appraisal is created you can assess yourself here. Your manager will determinate the date for your '1to1' meeting.") % (months)
                else:
                    note = _("Your last appraisal was %s months ago. Your appraisal is created you can assess yourself here. Your manager will determinate the date for your '1to1' meeting.") % (
                        last_appraisal_months)
                appraisal.with_context(mail_activity_quick_update=True).activity_schedule(
                    'mail.mail_activity_data_todo', today,
                    summary=_('Appraisal to Confirm and Send'),
                    note=note, user_id=employee.user_id.id)
                
                for manager in managers.filtered('user_id'):
                    from odoo.tools.misc import format_date
                    formated_date = format_date(self.env, appraisal.th_date_close, date_format="MMM d y")
                    if employee.th_appraisal_count == 1:
                        note = _("The employee %s arrived %s months ago. An appraisal for %s is created. You can assess %s & determinate the date for '1to1' meeting before %s.") % (
                            employee.name, months, employee.name, employee.name, formated_date)
                    else:
                        note = _("Your employee's last appraisal was %s months ago. An appraisal for %s is created. You can assess %s & determinate the date for '1to1' meeting before %s.") % (
                            last_appraisal_months, employee.name, employee.name, formated_date)
                    appraisal.with_context(mail_activity_quick_update=True).activity_schedule(
                        'mail.mail_activity_data_todo', today,
                        summary=_('Appraisal to Confirm and Send'),
                        note=note, user_id=manager.user_id.id)
