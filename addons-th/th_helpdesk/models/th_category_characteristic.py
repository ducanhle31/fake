# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ThCategoryCharacteristic(models.Model):
    _name = 'th.category.characteristic'
    _description = 'Đặc điểm danh mục'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên đặc điểm danh mục vừa tạo đã bị trùng, vui lòng đổi tên khác!')
    ]

    name = fields.Char(string='Tên đặc điểm danh mục',
                       required=True)
    th_help_topic_ids = fields.One2many('th.help.topic',
                                        'th_category_characteristic_id',
                                        string='Chủ đề')
    th_helpdesk_category_id = fields.Many2one('th.helpdesk.category',
                                              string='Danh mục hỗ trợ')
