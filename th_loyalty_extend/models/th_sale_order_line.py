# -*- coding: utf-8 -*-
from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    th_original_price_unit = fields.Float(
        string='Giá gốc trước đồng giá',
        digits='Product Price',
        copy=False,
    )
    th_is_fixed_price_applied = fields.Boolean(
        string='Đã áp CTKM Đồng Giá',
        default=False,
        copy=False,
    )
    th_fixed_price_program_id = fields.Many2one(
        'loyalty.program',
        string='CTKM Đồng Giá',
        copy=False,
    )
    th_fixed_price_rule_id = fields.Many2one(
        'loyalty.rule',
        string='Rule Đồng Giá',
        copy=False,
    )
    th_fixed_price_code = fields.Char(
        string='Mã Đồng Giá',
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # nếu context yêu cầu skip thì bỏ qua logic dưới
        if self.env.context.get('th_skip_fixed_price_reapply'):
            return lines

        # Nếu đơn đã áp Đồng Giá rồi mà user thêm line mới thì re-apply lại toàn bộ
        orders = lines.mapped('order_id').filtered(lambda o: o.th_fixed_price_program_id and o.th_fixed_price_rule_id)
        for order in orders:
            order._th_reapply_fixed_price_program()
        return lines

    def write(self, vals):
        res = super().write(vals)
        # nếu context yêu cầu skip thì bỏ qua logic dưới
        if self.env.context.get('th_skip_fixed_price_reapply'):
            return res

        # Nếu có thay đổi số lượng, sản phẩm và đơn vị tính thì re-apply lại toàn bộ
        tracked_fields = {'product_uom_qty', 'product_id', 'product_uom'}
        if tracked_fields.intersection(vals.keys()):
            orders = self.mapped('order_id').filtered(lambda o: o.th_fixed_price_program_id and o.th_fixed_price_rule_id)
            for order in orders:
                order._th_reapply_fixed_price_program()
        return res
