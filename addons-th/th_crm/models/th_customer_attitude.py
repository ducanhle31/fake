from odoo import fields, models, api


class CustomerAttitude(models.Model):
    _name = 'th.customer.attitude'
    _description = 'Thái độ khách hàng'

    name = fields.Char(string="Thái độ")
