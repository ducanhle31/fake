from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ThFeedbackError(models.Model):
    _name = 'th.feedback.error'
    _description = 'Cấu hình lỗi'

    name = fields.Char(string='Phân loại', required=True)
    description = fields.Text(string='Đặc điểm')
    th_error_detail_ids = fields.One2many('th.feedback.error.detail', 'th_error_id', string='Chi tiết lỗi')
    is_no_error = fields.Boolean(string='Không phải lỗi', default=False)
    
    @api.constrains('name')
    def check_duplicate_error(self):
        for rec in self:
            if self.env['th.feedback.error'].search([('name', '=', rec.name),('id', '!=', rec.id)]):
                raise ValidationError(f'Lỗi {rec.name} đã tồn tại')

    @api.onchange('name')
    def check_no_error(self):
        if self.name and (self.name.lower() == 'không phải lỗi' or self.name.lower() == 'lỗi từ sinh viên'):
            self.is_no_error = True
        else:
            self.is_no_error = False

class ThFeedbackErrorDetail(models.Model):
    _name = 'th.feedback.error.detail'
    _description = 'Đặc điểm lỗi'

    name = fields.Char(string='Đặc điểm', required=True)
    description = fields.Text(string='Mô tả đặc điểm')
    th_error_id = fields.Many2one('th.feedback.error', string='Lỗi')
    
