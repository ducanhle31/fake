# -*- coding: utf-8 -*-
from odoo import models, fields

class ThAppraisalType(models.Model):
    """Loại đánh giá"""
    _name = "th.appraisal.type"
    _description = "Loại đánh giá"

    name = fields.Char(string="Tên")
    th_appraisal_employee_feedback_template = fields.Html(string="Mẫu phản hồi nhân viên")
    th_appraisal_manager_feedback_template = fields.Html(string="Mẫu phản hồi quản lý")
