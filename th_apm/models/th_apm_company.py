from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ThApmCompany(models.Model):
    _name = 'th.apm.company'
    _description = 'APM company'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên đơn vị', required=True, tracking=True)
    th_company_code = fields.Char(string='Mã đơn vị', required=True, tracking=True)
    th_is_original_company = fields.Boolean(string='Là đơn vị gốc', default=False, tracking=True)

    _sql_constraints = [
        (
            'th_company_code_unique',
            'unique(th_company_code)',
            'Mã đơn vị đã tồn tại trong hệ thống!'
        )
    ]
