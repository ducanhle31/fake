# -*- coding: utf-8 -*-
from odoo import models, fields

class ThEmployeePosition(models.Model):
    _name = 'th.employee.position'
    _description = 'Chức vụ nhân viên'

    name = fields.Char(string='Tên chức vụ', required=True)
    description = fields.Char(string='Mô tả')
    active = fields.Boolean(default=True)
