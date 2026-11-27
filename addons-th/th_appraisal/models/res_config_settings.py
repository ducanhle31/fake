# -*- coding: utf-8 -*-
from odoo import fields, models

class ResConfigSettings(models.TransientModel):
    """Kế thừa cài đặt cấu hình để tích hợp cấu hình th_appraisal"""
    _inherit = 'res.config.settings'

    th_appraisal_plan = fields.Boolean(related='company_id.th_appraisal_plan', readonly=False)
    th_assessment_note_line_ids = fields.One2many(
        related='company_id.th_assessment_note_line_ids', string="Evaluation Scale", readonly=False)
    th_appraisal_employee_feedback_template = fields.Html(related='company_id.th_appraisal_employee_feedback_template', readonly=False)
    th_appraisal_manager_feedback_template = fields.Html(related='company_id.th_appraisal_manager_feedback_template', readonly=False)

    th_duration_after_recruitment = fields.Integer(related='company_id.th_duration_after_recruitment', readonly=False)
    th_duration_first_appraisal = fields.Integer(related='company_id.th_duration_first_appraisal', readonly=False)
    th_duration_next_appraisal = fields.Integer(related='company_id.th_duration_next_appraisal', readonly=False)
