# -*- coding: utf-8 -*-
from odoo import models, fields

class ThCategoryCharacteristic(models.Model):
    _name = 'th.category.characteristic.ce'
    _description = 'Đặc điểm danh mục'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên đặc điểm danh mục vừa tạo đã bị trùng, vui lòng đổi tên khác!')
    ]

    name = fields.Char(string='Tên đặc điểm danh mục', required=True)
    th_topic_ids = fields.One2many('th.helpdesk.topic', 'th_category_characteristic_id', string='Chủ đề')
    th_category_id = fields.Many2one('th.helpdesk.category.ce', string='Danh mục hỗ trợ')
