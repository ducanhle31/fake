# -*- coding: utf-8 -*-
from uuid import uuid4

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'

    program_type = fields.Selection(
        selection_add=[('fixed_price', 'Đồng Giá')],
        ondelete={'fixed_price': 'set default'}
    )

    th_fixed_price = fields.Monetary(
        string='Mức giá đồng giá',
        currency_field='currency_id',
    )
    th_max_use_per_partner = fields.Integer(
        string='Số lần dùng tối đa mỗi khách hàng',
        help='Giới hạn số lần một khách hàng được sử dụng CTKM Đồng Giá này.',
    )
    th_pricelist_id = fields.Many2one(
        'product.pricelist',
        string='Bảng giá đã tạo',
        readonly=True,
        copy=False,
    )

    # Thêm chương trình khuyến mãi đồng giá vào danh sách của base
    @api.model
    def _program_items_name(self):
        result = super()._program_items_name()
        result['fixed_price'] = _('Fixed Price Promos')
        return result

    @api.model
    def _program_type_default_values(self):
        result = super()._program_type_default_values()
        # Khi user chọn program_type = fixed_price, Odoo sẽ lấy bộ giá trị mặc định này
        result['fixed_price'] = {
            'applies_on': 'current',                                 # Áp dụng trên đơn hiện tại
            'trigger': 'with_code',                                  # Chương trình này chỉ chạy khi nhập mã
            'portal_visible': False,                                 # Không hiển thị theo kiểu loyalty portal
            'portal_point_name': _('Discount point(s)'),
            'rule_ids': [(5, 0, 0), (0, 0, {                         # xóa rule cũ, tạo sẵn 1 rule mặc định
                'mode': 'with_code',
                'code': 'DONGGIA_' + str(uuid4())[:6].upper(),
                'minimum_qty': 0,
                'reward_point_amount': 1,
                'reward_point_mode': 'order',
            })],
            'reward_ids': [(5, 0, 0)],                               # Xóa hết reward, vì CTKM này không dùng reward line chuẩn của sale_loyalty
            'communication_plan_ids': [(5, 0, 0)],                   # Xóa plan truyền thông mặc định nếu có
        }
        return result

    @api.constrains('reward_ids', 'program_type')
    def _constrains_reward_ids(self):
        # Không áp dụng phần thưởng cho chương trình KM đồng giá
        programs_to_check = self.filtered(lambda p: p.program_type != 'fixed_price')
        if programs_to_check:
            return super(LoyaltyProgram, programs_to_check)._constrains_reward_ids()
        return True

    @api.constrains('program_type', 'th_fixed_price', 'th_max_use_per_partner', 'rule_ids', 'rule_ids.code', 'rule_ids.product_ids', 'rule_ids.product_category_id', 'rule_ids.minimum_amount')
    def _check_fixed_price_program(self):
        for rec in self:
            if rec.program_type != 'fixed_price':
                continue

            # Validate chính cho CTKM Đồng Giá
            if rec.th_fixed_price is None or rec.th_fixed_price < 0:
                raise ValidationError(_('Mức giá đồng giá phải lớn hơn hoặc bằng 0.'))

            if rec.th_max_use_per_partner and rec.th_max_use_per_partner < 0:
                raise ValidationError(_('Số lần dùng tối đa mỗi khách hàng phải lớn hơn hoặc bằng 0.'))

            if not rec.rule_ids:
                raise ValidationError(_('CTKM Đồng Giá bắt buộc phải có một điều kiện áp dụng.'))

            if len(rec.rule_ids) != 1:
                raise ValidationError(_('CTKM Đồng Giá chỉ hỗ trợ đúng 1 rule cấu hình trên chương trình.'))

            rule = rec.rule_ids[:1]
            if not rule.code:
                raise ValidationError(_('CTKM Đồng Giá bắt buộc phải có Mã CTKM trên rule.'))

            if not rule.product_ids and not rule.product_category_id:
                raise ValidationError(_('CTKM Đồng Giá yêu cầu chọn Sản phẩm hoặc Danh mục trên rule.'))

    def _th_get_program_date_from(self):
        self.ensure_one()
        return getattr(self, 'date_from', False) or getattr(self, 'start_date', False) or False

    def _th_get_program_date_to(self):
        self.ensure_one()
        return getattr(self, 'date_to', False) or getattr(self, 'thc_date_to', False) or False

    def _th_get_fixed_price_rule(self):
        self.ensure_one()
        # Lấy rule đầu tiên của CTKM Đồng Giá
        if self.program_type != 'fixed_price':
            return self.env['loyalty.rule']
        return self.rule_ids[:1]

    # Luồng tạo pricelist
    def action_create_pricelist_from_program(self):
        self.ensure_one()

        # Chỉ cho CTKM Đồng Giá
        if self.program_type != 'fixed_price':
            raise UserError(_('Chỉ CTKM Đồng Giá mới tạo được Bảng giá.'))

        rule = self._th_get_fixed_price_rule()
        if not rule:
            raise UserError(_('CTKM Đồng Giá chưa có rule để tạo bảng giá.'))

        if not rule.product_ids and not rule.product_category_id:
            raise UserError(_('Rule của CTKM Đồng Giá phải có Sản phẩm hoặc Danh mục để tạo bảng giá.'))

        pricelist = self.th_pricelist_id
        if not pricelist:
            # Nếu chưa có pricelist thì tạo mới
            pricelist = self.env['product.pricelist'].create({
                'name': _('Bảng giá - %s') % self.name,
                'currency_id': self.currency_id.id,
            })
            # Ghi lại pricelist vào chương trình
            self.th_pricelist_id = pricelist.id

        # Xóa item cũ
        pricelist.item_ids.unlink()

        # Lấy ngày hiệu lực
        start_date = self._th_get_program_date_from()
        end_date = self._th_get_program_date_to()

        item_vals = []
        # Nếu rule chọn sản phẩm cụ thể: tạo từng item pricelist cho từng product variant
        for product in rule.product_ids:
            item_vals.append((0, 0, {
                'applied_on': '0_product_variant',
                'product_id': product.id,
                'compute_price': 'fixed',
                'fixed_price': self.th_fixed_price,
                'date_start': start_date,
                'date_end': end_date,
            }))

        # Nếu rule chọn danh mục: tạo 1 item pricelist theo category
        if rule.product_category_id:
            item_vals.append((0, 0, {
                'applied_on': '2_product_category',
                'categ_id': rule.product_category_id.id,
                'compute_price': 'fixed',
                'fixed_price': self.th_fixed_price,
                'date_start': start_date,
                'date_end': end_date,
            }))

        # Ghi item vào pricelist
        pricelist.write({'item_ids': item_vals})

        # Mở form pricelist
        return {
            'type': 'ir.actions.act_window',
            'name': _('Pricelist'),
            'res_model': 'product.pricelist',
            'res_id': pricelist.id,
            'view_mode': 'form',
            'target': 'current',
        }
