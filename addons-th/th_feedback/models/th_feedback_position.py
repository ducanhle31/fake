from odoo import models, fields, api
from odoo.exceptions import ValidationError


class thFeedbackPosition(models.Model):
    _name = 'th.feedback.position'
    _description = 'Cấu hình vị trí thành phần'

    name = fields.Char(string = 'Tên thành phần', required=True)
    description = fields.Text(string = 'Mô tả')


    @api.onchange('name')
    def check_duplicate_name(self):
        if self.name:
            existing_position = self.env['th.feedback.position'].search([('name', '=', self.name)])
            if existing_position:
                raise ValidationError("Tên thành phần đã tồn tại.")
