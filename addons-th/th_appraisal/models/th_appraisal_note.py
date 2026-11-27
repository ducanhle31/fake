# -*- coding: utf-8 -*-
from odoo import models, fields

class ThAppraisalNote(models.Model):
    """Ghi chú đánh giá"""
    _name = "th.appraisal.note"
    _description = "Ghi chú đánh giá"
    _order = "sequence, id"

    name = fields.Char(string="Tên")
    sequence = fields.Integer(string="Thứ tự", default=10)
    th_company_id = fields.Many2one('res.company', string="Công ty", default=lambda self: self.env.company)
