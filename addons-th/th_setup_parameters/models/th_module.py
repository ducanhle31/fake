from odoo import fields, models

class ThModule(models.Model):
    _name = 'therp.module'
    _description = 'Module AUM'

    name = fields.Char(string='Tên module')
    active = fields.Boolean(string="Active", default=True)
    th_module_b2b_id = fields.Integer("Id Module B2B", copy=False)
