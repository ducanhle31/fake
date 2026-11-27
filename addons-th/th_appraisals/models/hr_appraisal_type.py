# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class HrAppraisalType(models.Model):
    _name = "hr.appraisal.type"
    _description = "Loại đánh giá"

    name = fields.Char("Name", required=True)
    appraisal_employee_feedback_template = fields.Html()
    appraisal_manager_feedback_template = fields.Html()