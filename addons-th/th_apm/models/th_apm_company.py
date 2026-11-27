from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ThApmCompany(models.Model):
    _name = 'th.apm.company'
    _description = 'APM company'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên đơn vị', required=True, tracking=True)
    th_company_code = fields.Char(string='Mã đơn vị', required=True, tracking=True)
    th_is_original_company = fields.Boolean(string='Là đơn vị gốc', default=False, tracking=True)


    @api.constrains('th_company_code')
    def _th_check_company_code_unique(self):
        for record in self:
            if record.th_company_code:
                existing = self.search([
                    ('th_company_code', '=', record.th_company_code),
                    ('id', '!=', record.id)
                ])
                if existing:
                    raise ValidationError(f'Mã đơn vị "{record.th_company_code}" đã tồn tại trong hệ thống!')
