from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class Subject(models.Model):
    _name = "th.subject"
    _description = "Môn học"
    _rec_name = "name"

    name = fields.Char('Tên môn học', required=1)
    subject_code = fields.Char('Mã môn học', required=1)
    number_of_credits = fields.Float('Số tín chỉ')

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Môn học không được trùng, kiểm tra lại!")