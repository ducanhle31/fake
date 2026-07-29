from odoo import api, fields, models

class ThSaleAdvancePaymentInv(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def create_invoices(self):
        res = super().create_invoices()
        for order in self.sale_order_ids:
            if order.th_order_vmc_id:
                order.write({'th_status': 'processing'})
        return res