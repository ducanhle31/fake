from collections import defaultdict
from odoo import _, fields, models
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta


class SaleOrder(models.Model):
    _inherit = "sale.order"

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
    th_is_fixed_price_applied = fields.Boolean(
        string='Đã áp CTKM Đồng Giá',
        default=False,
        copy=False,
    )

    # ================= LOGIC CTKM ĐỒNG GIÁ==================== #
    def _th_get_fixed_price_rule_by_code(self, code):
        self.ensure_one()
        # Chuẩn hóa code
        code = (code or '').strip()
        if not code:
            return False

        today = fields.Date.context_today(self)
        # Tìm rule theo code
        rule = self.env['loyalty.rule'].search([
            ('program_id.program_type', '=', 'fixed_price'),
            ('mode', '=', 'with_code'),
            ('code', '=ilike', code),
            ('active', '=', True),
            ('program_id.active', '=', True),
        ], limit=1)

        # Nếu không có rule thì trả False
        if not rule:
            return False

        program = rule.program_id
        date_from = program._th_get_program_date_from()
        date_to = program._th_get_program_date_to()
        # Kiểm tra ngày hiệu lực
        if date_from and fields.Date.to_date(date_from) > today:
            raise UserError(_('Mã CTKM chưa đến thời gian hiệu lực.'))

        if date_to and fields.Date.to_date(date_to) < today:
            raise UserError(_('Mã CTKM đã hết hạn.'))

        # Hợp lệ thì trả về rule
        return rule

    # Kiểm tra điều kiện limit
    def _th_check_fixed_price_rule_limits(self, rule):
        self.ensure_one()
        # Lấy program
        program = rule.program_id

        # Tính minimum amount theo currency của SO
        minimum_amount = rule._compute_amount(self.currency_id)
        if minimum_amount:
            # Nếu min amount theo untaxed
            if rule.minimum_amount_tax_mode == 'excl' and self.amount_untaxed < minimum_amount:
                raise UserError(_('Đơn hàng chưa đạt giá trị tối thiểu để áp CTKM Đồng Giá.'))
            # Nếu min amount theo total
            if rule.minimum_amount_tax_mode == 'incl' and self.amount_total < minimum_amount:
                raise UserError(_('Đơn hàng chưa đạt giá trị tối thiểu để áp CTKM Đồng Giá.'))

        confirmed_states = ['sale', 'done']
        # Đếm số đơn đã xác nhận/done đã dùng CTKM này, nếu vượt thì chặn
        if program.limit_usage and program.max_usage:
            used_total = self.search_count([
                ('id', '!=', self.id),
                ('th_fixed_price_program_id', '=', program.id),
                ('state', 'in', confirmed_states),
            ])
            if used_total >= program.max_usage:
                raise UserError(_('Mã CTKM đã vượt quá số lượng sử dụng cho phép.'))

        # Kiểm tra giới hạn số lần một khách hàng được sử dụng CTKM Đồng Giá này
        if program.th_max_use_per_partner:
            if not self.partner_id:
                raise UserError(_('Vui lòng chọn khách hàng trước khi áp mã Đồng Giá.'))

            used_by_partner = self.search_count([
                ('id', '!=', self.id),
                ('partner_id', '=', self.partner_id.id),
                ('th_fixed_price_program_id', '=', program.id),
                ('state', 'in', confirmed_states),
            ])
            if used_by_partner >= program.th_max_use_per_partner:
                raise UserError(_('Khách hàng đã dùng hết số lần cho phép của mã CTKM này.'))

    # Xác định line nào được áp
    def _th_get_fixed_price_eligible_lines(self, rule):
        self.ensure_one()

        lines = self.order_line.filtered(
            lambda l: not l.display_type and l.product_id and not l.is_reward_line
        )
        valid_products = rule._get_valid_products()
        if not valid_products:
            return self.env['sale.order.line']

        valid_product_ids = set(valid_products.ids)
        return lines.filtered(lambda l: l.product_id.id in valid_product_ids)

    # Hàm gỡ trạng thái Đồng Giá
    def _th_restore_fixed_price_original_prices(self):
        self.ensure_one()

        # Lấy các line đã từng bị áp
        restore_lines = self.order_line.filtered(lambda l: l.th_is_fixed_price_applied)
        for line in restore_lines:
            # Với từng line, xóa dấu áp mã
            vals = {
                'th_is_fixed_price_applied': False,
                'th_fixed_price_program_id': False,
                'th_fixed_price_rule_id': False,
                'th_fixed_price_code': False,
            }
            # Nếu có giá gốc thì khôi phục
            if line.th_original_price_unit:
                vals['price_unit'] = line.th_original_price_unit
            # Xóa giá gốc đã lưu
            vals['th_original_price_unit'] = 0.0
            # Ghi với context chống loop
            line.with_context(th_skip_fixed_price_reapply=True).write(vals)
        
        # Reset trạng thái trên order
        self.write({
            'th_fixed_price_program_id': False,
            'th_fixed_price_rule_id': False,
            'th_fixed_price_code': False,
            'th_is_fixed_price_applied': False,
        })

    # Hàm áp mã chính
    def _th_apply_fixed_price_rule(self, rule, code):
        self.ensure_one()
        # Lấy program
        program = rule.program_id

        # Chặn nhiều CTKM Đồng Giá trên cùng đơn
        if self.th_is_fixed_price_applied and self.th_fixed_price_program_id and self.th_fixed_price_program_id != program:
            raise UserError(_('Mỗi đơn hàng chỉ được áp dụng một CTKM Đồng Giá.'))

        # Re-apply cùng chương trình: restore lại giá gốc rồi áp lại từ đầu
        if self.th_is_fixed_price_applied and self.th_fixed_price_program_id == program:
            self._th_restore_fixed_price_original_prices()

        # Kiểm tra limit
        self._th_check_fixed_price_rule_limits(rule)
        # Lấy line đủ điều kiện
        eligible_lines = self._th_get_fixed_price_eligible_lines(rule)

        # Nếu không có line phù hợp thì báo lỗi
        if not eligible_lines:
            raise UserError(_('Không có sản phẩm nào phù hợp để áp mã Đồng Giá.'))

        # Convert giá đồng giá về currency đơn hàng
        fixed_price = program.currency_id._convert(
            program.th_fixed_price,
            self.currency_id,
            self.company_id,
            fields.Date.context_today(self),
        )

        # Với từng line hợp lệ
        for line in eligible_lines:
            vals = {
                'price_unit': fixed_price,
                'th_is_fixed_price_applied': True,
                'th_fixed_price_program_id': program.id,
                'th_fixed_price_rule_id': rule.id,
                'th_fixed_price_code': code,
            }
            # Nếu line chưa từng bị áp thì lưu giá gốc
            if not line.th_is_fixed_price_applied:
                vals['th_original_price_unit'] = line.price_unit
            # Update line
            line.with_context(th_skip_fixed_price_reapply=True).write(vals)

        # Ghi trạng thái lên order
        self.write({
            'th_fixed_price_program_id': program.id,
            'th_fixed_price_rule_id': rule.id,
            'th_fixed_price_code': code,
            'th_is_fixed_price_applied': True,
        })
        return True

    # Giữ giá Đồng Giá khi sửa line
    def _th_reapply_fixed_price_program(self):
        self.ensure_one()
        # Lấy program và rule đang áp
        program = self.th_fixed_price_program_id
        rule = self.th_fixed_price_rule_id
        if not program or not rule:
            return True

        # Tính lại fixed price theo currency đơn
        fixed_price = program.currency_id._convert(
            program.th_fixed_price,
            self.currency_id,
            self.company_id,
            fields.Date.context_today(self),
        )

        # Lấy line hợp lệ hiện tại
        eligible_lines = self._th_get_fixed_price_eligible_lines(rule)
        eligible_line_ids = set(eligible_lines.ids)

        # Lấy line đã từng áp
        applied_lines = self.order_line.filtered(
            lambda l: l.th_is_fixed_price_applied and l.th_fixed_price_rule_id == rule
        )

        # Tìm các line từng áp nhưng giờ không còn hợp lệ
        lines_to_restore = applied_lines.filtered(lambda l: l.id not in eligible_line_ids)
        # Restore các line đó
        for line in lines_to_restore:
            vals = {
                'th_is_fixed_price_applied': False,
                'th_fixed_price_program_id': False,
                'th_fixed_price_rule_id': False,
                'th_fixed_price_code': False,
            }
            if line.th_original_price_unit:
                vals['price_unit'] = line.th_original_price_unit
            vals['th_original_price_unit'] = 0.0
            line.with_context(th_skip_fixed_price_reapply=True).write(vals)

        # Với line hiện đang hợp lệ thì áp lại fixed price
        for line in eligible_lines:
            vals = {
                'price_unit': fixed_price,
                'th_is_fixed_price_applied': True,
                'th_fixed_price_program_id': program.id,
                'th_fixed_price_rule_id': rule.id,
                'th_fixed_price_code': self.th_fixed_price_code or rule.code,
            }
            if not line.th_is_fixed_price_applied:
                vals['th_original_price_unit'] = line.price_unit
            line.with_context(th_skip_fixed_price_reapply=True).write(vals)

        return True
    # ================= END LOGIC CTKM ĐỒNG GIÁ==================== #

    def _th_loyalty_points_breakdown(self):
        self.ensure_one()
        earned = defaultdict(float)
        spent = defaultdict(float)

        # earned from coupon_point_ids
        for pe in self.coupon_point_ids.filtered(lambda x: x.coupon_id and x.coupon_id.program_id.program_type == "loyalty"):
            earned[pe.coupon_id.id] += (pe.points or 0.0)

        # spent from reward lines
        for l in self.order_line.filtered(lambda x: x.is_reward_line and x.coupon_id and x.coupon_id.program_id.program_type == "loyalty"):
            spent[l.coupon_id.id] += (l.points_cost or 0.0)

        return earned, spent

    def action_confirm(self):
        res = super().action_confirm()
        hist = self.env["th.loyalty.card.order.point"].sudo()

        for o in self:
            earned, spent = o._th_loyalty_points_breakdown()
            coupon_ids = set(earned.keys()) | set(spent.keys())
            if not coupon_ids:
                continue

            cards = self.env["loyalty.card"].browse(list(coupon_ids)).exists()
            for card in cards:
                points_earned = earned.get(card.id, 0.0)
                points_spent = spent.get(card.id, 0.0)
                if points_earned == 0 and points_spent == 0:
                    continue
                vals = {
                    "th_points_earned": earned.get(card.id, 0.0),
                    "th_points_spent": spent.get(card.id, 0.0),
                    "th_balance_after": card.points,  # sau khi base đã cộng/trừ
                    "state": "confirmed",
                    "th_date_confirm": fields.Date.today(),
                    "th_date_expire": fields.Date.today().replace(day=1) + relativedelta(months=2, days=-1),
                }
                rec = hist.search([("th_card_id", "=", card.id), ("th_order_id", "=", o.id)], limit=1)
                if rec:
                    rec.write(vals)
                else:
                    vals.update({"th_card_id": card.id, "th_order_id": o.id})
                    hist.create(vals)

        return res

    def action_cancel(self):
        res = super().action_cancel()
        hist = self.env["th.loyalty.card.order.point"].sudo()

        for o in self:
            # cập nhật trạng thái canceled cho lịch sử đã ghi (nếu có)
            recs = hist.search([("th_order_id", "=", o.id), ("state", "=", "confirmed")])
            for rec in recs:
                # balance_after = rec.balance_after
                # points_earned = rec.points_earned
                # points_spent = rec.points_spent
                rec.write({
                    "state": "canceled",
                    "th_note": f"Số dư sau hủy: {rec.th_balance_after - rec.th_points_net}"
                    # "balance_after": balance_after - points_earned + points_spent,
                })

        return res

    def _update_programs_and_rewards(self):
        self.ensure_one()

        res = super()._update_programs_and_rewards()

        LoyaltyCard = self.env['loyalty.card']

        # Chỉ lấy coupon của CTKM "đơn hàng tiếp theo"
        coupons = LoyaltyCard.search([
            ('order_id', '=', self.id),
            ('partner_id', '=', False),
            ('program_id.program_type', '=', 'next_order_coupons'),
        ])

        if not coupons:
            return res

        # Lấy trước coupon pending của partner theo program
        existing = LoyaltyCard.search([
            ('partner_id', '=', self.partner_id.id),
            ('state', '=', 'new'),
            ('program_id', 'in', coupons.mapped('program_id').ids),
        ])

        existing_program_ids = set(existing.mapped('program_id').ids)

        for coupon in coupons:
            # nếu partner đã có coupon chưa sử dụng
            if coupon.program_id.id in existing_program_ids:
                coupon.sudo().unlink()
            else:
                coupon.partner_id = self.partner_id.id

        return res

    #  Chặn dùng coupon sai khách hàng, chỉ chấp nhận coupon nếu coupon đó chưa gán khách nào hoặc đã gán đúng khách hàng của đơn hàng
    def _try_apply_code(self, code):

        res = super()._try_apply_code(code)

        coupon = self.env['loyalty.card'].search([
            ('code', '=', code)
        ], limit=1)

        if coupon.partner_id and coupon.partner_id != self.partner_id:
            return {'error': 'Coupon không thuộc khách hàng này'}

        return res

    def _apply_program_reward(self, reward, coupon, **kwargs):
        res = super()._apply_program_reward(reward, coupon, **kwargs)

        # Logic cộng trừ điểm cập nhật vào bảng lịch sử của chương trình Thẻ khách hàng thân thiết
        # Trường hợp sau khi tạo hóa đơn mới add mã giảm giá

        # Tìm danh sách điểm cộng và trừ khuyến mãi theo card cho đơn hàng
        earned, spent = self._th_loyalty_points_breakdown()
        coupon_ids = set(earned.keys()) | set(spent.keys())

        if coupon_ids:
            cards = self.env["loyalty.card"].browse(list(coupon_ids)).exists()

            for card in cards:
                points_earned = earned.get(card.id, 0.0)
                points_spent = spent.get(card.id, 0.0)

                if points_earned or points_spent:
                    # Tìm lịch sử để cập nhật
                    hist = self.env["th.loyalty.card.order.point"].search([
                        ("th_order_id", "=", self.id),
                        ("th_card_id", "=", card.id)
                    ], limit=1)

                    # Nếu lịch sử tồn tại thì cập nhật, không thì tạo mới
                    vals = {}
                    if hist:
                        vals = {
                            "th_points_earned": points_earned,
                            "th_points_spent": points_spent,
                            "th_balance_after": card.points,
                        }
                        hist.write(vals)
                    else:
                        vals = {
                            "th_order_id": self.id,
                            "th_card_id": card.id,
                            "th_points_earned": points_earned,
                            "th_points_spent": points_spent,
                            "th_balance_after": card.points,
                            "state": "confirmed",
                            "th_date_confirm": fields.Date.today(),
                            "th_date_expire": fields.Date.today().replace(day=1) + relativedelta(months=2, days=-1),
                        }
                        self.env["th.loyalty.card.order.point"].create(vals)
        return res
