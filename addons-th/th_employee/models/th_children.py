from datetime import datetime
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ChildrenEmployee(models.Model):
    _name = 'children.employee'
    _description = "Người phụ thuộc"

    th_child_information = fields.Many2one("hr.employee")
    th_children_name = fields.Char("Họ tên con")
    th_birthday = fields.Date("Ngày sinh của con")
    th_relationship = fields.Char("Mối quan hệ")

    @api.onchange('th_birthday')
    def onchange_th_birthday(self):
        for rec in self:
            if rec.th_birthday and rec.th_birthday > datetime.today().date():
                raise ValidationError("Ngày sinh không được lớn hơn ngày hiên tại!")
