from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class ThSalaryRangeCode(models.Model):
    _name = 'th.salary.range.code'
    _description = 'Salary range code'
    _rec_name = 'th_code'

    th_code = fields.Char('Salary range code')
    th_level = fields.Selection([('1', '1'),
                                 ('2', '2'),
                                 ('3', '3'),
                                 ('4', '4'),
                                 ('5', '5')], string='Level of salary', default='1')
    th_insurance_paid = fields.Float('Paid for insurance')
    th_currency_id = fields.Many2one(comodel_name='res.currency', string='Currency unit', default=lambda self: self.env.company.currency_id)
    th_responsible_unit = fields.Selection([('aum', 'AUM'), ('vmc', 'VMC'), ('th', 'TH')], string='Responsible unit')
    th_date_from = fields.Date(string="Từ ngày")
    th_date_to = fields.Date(string="Đến ngày")

    @api.constrains('th_code')
    def constrains_th_code(self):
        if any(self.search([('th_code', '=', rec.th_code), ('id', '!=', rec.id), ('th_responsible_unit', '=', rec.th_responsible_unit)]) for rec in self):
            raise ValidationError(_('Salary range code for a unit must be unique!'))

    @api.constrains('th_date_from', 'th_date_to')
    def constrains_date(self):
        for rec in self:
            if rec.th_date_from and rec.th_date_to and rec.th_date_from > rec.th_date_to:
                raise ValidationError(_('Từ ngày không thể lớn hơn đến ngày!'))

    @api.constrains('th_insurance_paid')
    def constrains_th_insurance_paid(self):
        for rec in self:
            if rec.th_insurance_paid < 0:
                raise ValidationError(_("Paid for insurance must be greater than 0."))
