from odoo import fields, models, api
from odoo.exceptions import ValidationError



class CustomerAttitude(models.Model):
    _name = 'th.customer.attitude'
    _description = 'Thái độ khách hàng'

    name = fields.Char(string="Thái độ", required=True)

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên không được trùng, kiểm tra lại!")
