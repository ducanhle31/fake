# -*- coding: utf-8 -*-
from odoo import models, fields, api

class HrDepartment(models.Model):
    """Kế thừa phòng ban để lưu cấu hình template đánh giá"""
    _inherit = "hr.department"

    th_appraisals_to_process_count = fields.Integer(compute='th_compute_appraisals_to_process', string='Appraisals to Process')
    th_employee_feedback_template = fields.Html(
        compute='th_compute_appraisal_feedbacks', store=True, readonly=False, string="Employee Feedback Template")
    th_manager_feedback_template = fields.Html(
        compute='th_compute_appraisal_feedbacks', store=True, readonly=False, string="Manager Feedback Template")
    th_is_custom_appraisal_templates = fields.Boolean(string="Custom Appraisal Templates", default=False)

    def th_compute_appraisals_to_process(self):
        """Tính số lượng bản đánh giá cần xử lý thuộc phòng ban."""
        appraisals = self.env['th.appraisal.appraisal'].read_group(
            [('th_department_id', 'in', self.ids), ('state', 'in', ['new', 'pending'])], ['th_department_id'], ['th_department_id'])
        result = dict((data['th_department_id'][0], data['th_department_id_count']) for data in appraisals)
        for department in self:
            department.th_appraisals_to_process_count = result.get(department.id, 0)

    @api.depends('company_id')
    def th_compute_appraisal_feedbacks(self):
        """Tính toán template mặc định cho phòng ban dựa trên thiết lập công ty."""
        for department in self:
            department.th_employee_feedback_template = department.company_id.th_appraisal_employee_feedback_template or self.env.company.th_appraisal_employee_feedback_template
            department.th_manager_feedback_template = department.company_id.th_appraisal_manager_feedback_template or self.env.company.th_appraisal_manager_feedback_template
