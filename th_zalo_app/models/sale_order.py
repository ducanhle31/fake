from odoo import api, fields, models, _


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    th_zalo_order = fields.Boolean(string='Zalo')

    # def th_sale_orders(self, partner_id=None):
    #     if not partner_id:
    #         return []
    #     orders = self.env['sale.order'].search([('partner_id', '=', partner_id)])
    #     values = []
    #     for order in orders:
    #         value = {
    #             'partner_id': order.partner_id.id,
    #             'name': order.partner_id.name,
    #             'phone': order.partner_id.phone,
    #             'email': order.partner_id.email,
    #             'order_id': order.id,
    #             'time': order.create_date,
    #             'note': order.note,
    #             'totalPrice': order.amount_total,
    #             'order_line': [{
    #                 'product_id': order_line.product_id.id,
    #                 'name': order_line.product_id.name,
    #                 'product_uom_qty': order_line.product_uom_qty,
    #                 'price_unit': order_line.price_unit,
    #                 'price_subtotal': order_line.price_subtotal,
    #             } for order_line in order.order_line]}
    #         values.append(value)
    #     return values
    #
    # def th_create_apm(self, vals=None):
    #     th_partner_reference_id = False
    #     if vals.get('th_utm_source', False):
    #         th_partner_reference_id = self.env['res.partner'].search(
    #             [('th_affiliate_code', '=', vals.get('th_utm_source', False))], limit=1)
    #     apm_state = self.env['th.apm.level'].search([('th_last_status', '=', True)], limit=1)
    #     product_ids = []
    #     if vals.get('order_line', False):
    #         for prod in vals.get('order_line'):
    #             product_ids.append(prod[2]['product_id'])
    #     apm_lead = self.env['th.apm'].with_context(from_2e_sale_order=True).create({
    #         'th_stage_id': apm_state.id,
    #         'name': 'MỚI',
    #         'th_partner_id': vals.get('partner_id', False),
    #         'th_partner_reference_id': th_partner_reference_id.id if th_partner_reference_id else False,
    #         'th_ownership_unit_id': self.env.ref('th_setup_parameters.th_aum_ownership_unit').id,
    #         'th_status_detail_id': self.env.ref('th_apm.th_no_process_detail').id,
    #         'th_status_category_id': self.env.ref('th_apm.th_no_process_category').id,
    #         'th_source_group_id': self.env.ref('th_apm.th_no_process_source').id,
    #         'th_product_ids': [(6, 0, product_ids)],
    #         'th_campaign_id': self.env.ref('th_apm.campaign_lead_auto').id,
    #         'th_origin_id': self.env.ref('th_setup_parameters.th_origin_vmc').id,
    #     })
    #     return apm_lead
    #
    # @api.model_create_multi
    # def create(self, values):
    #     try:
    #         apm_lead = False
    #         for vals in values:
    #             if vals.get('th_zalo_order', False):
    #                 apm_lead = self.th_create_apm(vals)
    #         sale_order = super(SaleOrder, self).create(values)
    #         if sale_order.th_sale_order == 'apm':
    #             sale_order.name = 'APM-' + sale_order.name
    #         for rec in sale_order:
    #             if apm_lead:
    #                 rec.th_apm_id = apm_lead.id
    #                 rec.th_sale_order = 'apm'
    #                 sale_order.name = 'APM-' + sale_order.name
    #             # Create sale order on Affiliate system
    #             if rec.th_introducer_id and not self._context.get('th_test_import', False):
    #                 rec.check_synchronization_aff_sale_order([], rec.th_introducer_id.th_affiliate_code)
    #             # Check if th_apm_id is present and related to an opportunity
    #             if rec.th_apm_id and rec.th_apm_id._name == 'th.apm':
    #                 opportunity = rec.th_apm_id
    #                 menu_id = self.env['ir.ui.menu'].search([('name', '=', 'Cơ hội')], limit=1)
    #                 log_note = _(
    #                     "Đơn hàng được tạo từ cơ hội: <a href='/web?#id=%s&model=th.apm&menu_id=%s&view_type=form'>%s</a>") % (
    #                                opportunity.id, menu_id.id, opportunity.name)
    #
    #                 # Add the log note to the chatter of the sale order
    #                 rec.message_post(body=log_note)
    #             # Check the order conditions created from apm
    #             if self._context.get('order_create_from_apm'):
    #                 rec.partner_id.write({'th_is_order_apm': True})
    #                 # rec.action_confirm()
    #                 rec.write({'th_status': 'draft'})
    #                 # Create notification
    #                 th_search_apm = self.env['th.apm'].search(
    #                     [('th_partner_id', '=', rec.partner_id.id), ('th_is_lead_TTVH', '=', True),
    #                      ('th_after_sales_care', '=', True), ('th_reason', '=', None), ('th_order_id', '=', False)],
    #                     limit=1)
    #
    #                 if th_search_apm:
    #                     th_search_apm.message_post(
    #                         message_type='notification',
    #                         body='Khách hàng vừa mua thêm đơn hàng và đã được cập nhật vào lịch sử mua hàng',
    #                     )
    #                 # author_id = self.env.user.partner_id.id
    #                 # noti = {
    #                 #     'date': datetime.now(),
    #                 #     'author_id': author_id,
    #                 #     'message_type': 'notification',
    #                 #     'subtype_id': self.env['mail.message.subtype'].search([('name', '=', 'Ghi chú')]).id,
    #                 #     'model': 'th.apm',
    #                 #     'res_id': rec.th_apm_id.id,
    #                 #     'body': 'Khách hàng vừa mua thêm đơn hàng và đã được cập nhật vào lịch sử mua hàng',
    #                 # }
    #                 # self.env['mail.message'].create(noti)
    #
    #             if rec.th_introducer_id and not rec.th_utm_source:
    #                 rec.th_utm_source = rec.th_introducer_id.th_affiliate_code
    #
    #             if not rec.th_introducer_id and rec.th_utm_source:
    #                 rec.th_introducer_id = self.th_introducer_id.sudo().search([('th_affiliate_code', '=', rec.th_utm_source)], limit=1)
    #         return sale_order
    #     except Exception as e:
    #         print(e)
    #         return super(SaleOrder, self).create(values)
