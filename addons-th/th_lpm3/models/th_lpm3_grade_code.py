from odoo import models, fields

class ThLpm3GradeCode(models.Model):
    _name = 'th.lpm3.grade.code'
    _description = 'Cấu hình Mã ngạch'

    name = fields.Char(string='Tên ngạch', required=True)
    th_code = fields.Char(string='Mã ngạch', required=True)
    th_description = fields.Text(string='Mô tả')
