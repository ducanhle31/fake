# -*- coding: utf-8 -*-
from odoo import models, fields, api
from dateutil.relativedelta import relativedelta
import datetime

class HrEmployee(models.Model):
    """Kế thừa nhân viên để tích hợp thông tin đánh giá"""
    _inherit = "hr.employee"

    th_next_appraisal_date = fields.Date(
        string='Ngày đánh giá tiếp theo', compute='th_compute_next_appraisal_date', groups="hr.group_hr_user",
        help="Ngày đánh giá tiếp theo được tính theo lịch đánh giá.")
    th_last_appraisal_date = fields.Date(
        string='Ngày đánh giá gần nhất', groups="hr.group_hr_user",
        default=fields.Date.today)
    th_related_partner_id = fields.Many2one('res.partner', compute='th_compute_related_partner', groups="hr.group_hr_user")
    th_ongoing_appraisal_count = fields.Integer(compute='th_compute_ongoing_appraisal_count', store=True, groups="hr.group_hr_user")
    th_appraisal_count = fields.Integer(compute='th_compute_appraisal_count', store=True, groups="hr.group_hr_user")
    th_uncomplete_goals_count = fields.Integer(compute='th_compute_uncomplete_goals_count')
    th_appraisal_line_ids = fields.One2many('th.appraisal.appraisal', 'th_employee_id', string="Đánh giá")
    th_last_appraisal_id = fields.Many2one('th.appraisal.appraisal', string="Đánh giá gần nhất", groups="hr.group_hr_user")

    def th_compute_related_partner(self):
        """Tính toán đối tác liên kết của nhân viên."""
        for rec in self:
            rec.th_related_partner_id = rec.user_id.partner_id

    @api.depends('th_appraisal_line_ids')
    def th_compute_appraisal_count(self):
        """Tính toán tổng số bản đánh giá của nhân viên."""
        read_group_result = self.env['th.appraisal.appraisal'].with_context(active_test=False).read_group(
            [('th_employee_id', 'in', self.ids)], ['th_employee_id'], ['th_employee_id'])
        result = dict((data['th_employee_id'][0], data['th_employee_id_count']) for data in read_group_result)
        for employee in self:
            employee.th_appraisal_count = result.get(employee.id, 0)

    @api.depends('th_appraisal_line_ids.state')
    def th_compute_ongoing_appraisal_count(self):
        """Tính toán số bản đánh giá đang thực hiện (chờ xác nhận hoặc đang tiến hành)."""
        read_group_result = self.env['th.appraisal.appraisal'].with_context(active_test=False).read_group(
            [('th_employee_id', 'in', self.ids), ('state', 'in', ['new', 'pending', 'manager_approved'])],
            ['th_employee_id'], ['th_employee_id'])
        result = dict((data['th_employee_id'][0], data['th_employee_id_count']) for data in read_group_result)
        for employee in self:
            employee.th_ongoing_appraisal_count = result.get(employee.id, 0)

    def th_compute_uncomplete_goals_count(self):
        """Tính toán số mục tiêu chưa hoàn thành của nhân viên."""
        read_group_result = self.env['th.appraisal.goal'].read_group(
            [('th_employee_id', 'in', self.ids), ('th_progression', '!=', '100')], ['th_employee_id'], ['th_employee_id'])
        result = dict((data['th_employee_id'][0], data['th_employee_id_count']) for data in read_group_result)
        for employee in self:
            employee.th_uncomplete_goals_count = result.get(employee.id, 0)

    @api.depends('th_ongoing_appraisal_count')
    def th_compute_next_appraisal_date(self):
        """Tính toán ngày đánh giá tiếp theo của nhân viên."""
        self.filtered('th_ongoing_appraisal_count').th_next_appraisal_date = False
        employees_without_appraisal = self.filtered(lambda e: e.th_ongoing_appraisal_count == 0)
        dates = employees_without_appraisal._upcoming_appraisal_creation_date()
        for employee in employees_without_appraisal:
            employee.th_next_appraisal_date = dates.get(employee.id)

    def _upcoming_appraisal_creation_date(self):
        """Tính toán ngày tạo đánh giá dự kiến cho nhân viên."""
        days = int(self.env['ir.config_parameter'].sudo().get_param('th_appraisal.appraisal_create_in_advance_days', 8))
        today = datetime.date.today()
        dates = {}
        for employee in self:
            if employee.th_appraisal_count == 0:
                month = employee.company_id.th_duration_after_recruitment or 6
                starting_date = employee._get_appraisal_plan_starting_date() or today
            else:
                month = employee.company_id.th_duration_first_appraisal if employee.th_appraisal_count == 1 else employee.company_id.th_duration_next_appraisal
                starting_date = employee.th_last_appraisal_date or today
            dates[employee.id] = (starting_date or today) + relativedelta(months=month, days=-days)
        return dates

    def _get_appraisal_plan_starting_date(self):
        """Lấy ngày bắt đầu để tính toán chu kỳ đánh giá (mặc định là ngày tạo nhân viên)."""
        self.ensure_one()
        return self.create_date.date() if self.create_date else datetime.date.today()

    def th_action_open_appraisals(self):
        """Mở danh sách các bản đánh giá của nhân viên này."""
        self.ensure_one()
        return {
            'name': 'Appraisals',
            'type': 'ir.actions.act_window',
            'res_model': 'th.appraisal.appraisal',
            'view_mode': 'kanban,tree,form',
            'domain': [('th_employee_id', '=', self.id)],
            'context': {'default_th_employee_id': self.id},
        }

    def th_action_open_goals(self):
        """Mở danh sách mục tiêu của nhân viên này."""
        self.ensure_one()
        return {
            'name': 'Goals',
            'type': 'ir.actions.act_window',
            'res_model': 'th.appraisal.goal',
            'view_mode': 'kanban,tree,form',
            'domain': [('th_employee_id', '=', self.id)],
            'context': {'default_th_employee_id': self.id},
        }

