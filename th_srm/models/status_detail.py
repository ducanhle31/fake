from odoo import models, fields, api
from odoo.exceptions import ValidationError


class StudentStatusDetail(models.Model):
    _name = "th.student.status.detail"
    _description = "Tình Trạng Chi Tiết Học tập"

    name = fields.Char('Trạng thái chi tiết', required=True)
    th_student_status_id = fields.Many2one('th.student.status', string='Tình trạng học tập')

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Tình Trạng Chi Tiết Học tập không được trùng, kiểm tra lại!")
