from odoo.exceptions import UserError
from odoo import models, fields, api
from uuid import uuid4


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    th_domain_line = fields.Char(default='[]')
    th_sale_order = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],
                                     related='order_id.th_sale_order', store=True)
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True,default=lambda self: str(uuid4()))

    @api.model_create_multi
    def create(self, values_list):
        for values in values_list:
            if not values.get('th_uuid'):
                values['th_uuid'] = str(uuid4())
        return super().create(values_list)

