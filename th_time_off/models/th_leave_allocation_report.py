# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, tools


class ThLeaveAllocationReport(models.Model):
    _name = "th.leave.allocation.report"
    _description = "Allocation Report"

    th_department_id = fields.Many2one('hr.department', string="Phòng ban", related="th_employee_id.department_id", readonly=True)
    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên", readonly=True)
    th_registration_number = fields.Char(string="Mã nhân viên", compute="_compute_th_registration_number")
    th_holiday_status_id = fields.Many2one(comodel_name="hr.leave.type", string="Loại nghỉ")
    th_leave_allocation_id = fields.One2many(comodel_name="hr.leave.allocation", inverse_name='th_leave_allocation_report_id', string="Cấp phát")
    th_date_from = fields.Date(string="Từ ngày", default=fields.Date.today().replace(month=1, day=1))
    th_date_to = fields.Date(string="đến ngày", default=fields.Date.today().replace(month=1, day=1) + relativedelta(years=1) - relativedelta(days=1))
    th_max_leaves = fields.Float(string="Số ngày nghỉ được cấp", compute="_compute_th_remaining_days")
    th_leaves_taken = fields.Float(string="Số ngày nghỉ đã dùng", compute="_compute_th_remaining_days")
    th_remaining_days = fields.Float(string="Số ngày còn lại", compute="_compute_th_remaining_days")

    @api.depends('th_employee_id')
    def _compute_th_registration_number(self):
        for rec in self:
            rec.th_registration_number = rec.th_employee_id.registration_number if rec.th_employee_id else False

    @api.depends('th_leave_allocation_id',)
    def _compute_th_remaining_days(self):
        for rec in self:
            max_leaves = sum(rec.th_leave_allocation_id.mapped('max_leaves'))
            leaves_taken = sum(rec.th_leave_allocation_id.mapped('leaves_taken'))
            rec.th_max_leaves = max_leaves
            rec.th_leaves_taken = leaves_taken
            rec.th_remaining_days = max_leaves - leaves_taken