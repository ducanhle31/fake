from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ThCallingStatus(models.Model):
    _name = 'th.calling.status'
    _description = 'Tình trạng gọi CRM'

    name = fields.Char(string="Tình trạng gọi", required=True)
    th_description = fields.Text(string="Mô tả")

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên tình trạng không được trùng, kiểm tra lại!")