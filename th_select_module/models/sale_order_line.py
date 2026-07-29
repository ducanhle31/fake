from odoo.exceptions import UserError
from odoo import models, fields, api
from uuid import uuid4


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    th_domain_line = fields.Char(default='[]')
    th_sale_order = fields.Selection(selection=[('crm', 'CRM'), ('apm', 'APM'), ('srm', 'SRM')],
                                     related='order_id.th_sale_order', store=True)
    name_short = fields.Char(compute="_compute_name_short")
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True,default=lambda self: str(uuid4()))

    @api.model_create_multi
    def create(self, values_list):
        for values in values_list:
            if not values.get('th_uuid'):
                values['th_uuid'] = str(uuid4())
        return super().create(values_list)

    @api.depends('product_id.display_name')
    def _compute_name_short(self):
        """ Compute a short name for this sale order line, to be used on the website where we don't have much space.
            To keep it short, instead of using the first line of the description, we take the product name without the internal reference.
        """
        for record in self:
            record.name_short = record.product_id.with_context(display_default_code=False).display_name
