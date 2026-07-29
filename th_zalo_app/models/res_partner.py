from odoo import api, fields, models, _


class ResPartner(models.Model):
    _inherit = 'res.partner'

    th_all_total_price = fields.Float('Tổng đơn hàng')

    def th_count_all_total_price(self, partner_id):
        value = 0
        if not partner_id:
            return value
        orders = self.env['sale.order'].search([('partner_id', '=', partner_id)])
        for order in orders:
            value += order.amount_total
        self.browse(partner_id).th_all_total_price = value

        return {
            'name': self.browse(partner_id).name,
            'email': self.browse(partner_id).email,
            'phone': self.browse(partner_id).phone,
            'allTotalPrice': self.browse(partner_id).th_all_total_price,
        }
