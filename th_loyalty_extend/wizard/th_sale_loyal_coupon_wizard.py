from odoo import fields, models, _
from odoo.exceptions import ValidationError


class SaleLoyaltyCouponWizard(models.TransientModel):
    _inherit = 'sale.loyalty.coupon.wizard'

    def _active_event_programs(self):
        now = fields.Datetime.now()
        events = self.env['th.promotional.event'].search([('active_voucher', '=', True)])
        vouchers = events.mapped('voucher')
        programs = vouchers if vouchers._name == 'loyalty.program' else vouchers.mapped('program_id')

        # Nếu chương trình có field custom time: thc_date_to
        def _in_time(p):
            start_ok = (not getattr(p, 'start_date', False)) or p.start_date <= now
            end_dt = getattr(p, 'thc_date_to', False) or getattr(p, 'date_to', False)
            end_ok = (not end_dt) or end_dt >= now
            return start_ok and end_ok

        return programs.filtered(_in_time)

    def action_apply(self):
        self.ensure_one()
        order = self.order_id
        if not order:
            raise ValidationError(_('Invalid sales order.'))

        code = (self.coupon_code or '').strip()

        if not code:
            raise ValidationError(_("Please enter a coupon code."))

        # Thử tìm rule Đồng Giá
        fixed_price_rule = order._th_get_fixed_price_rule_by_code(code)
        # Nếu đúng là mã Đồng Giá chạy hàm áp mã Đồng Giá
        if fixed_price_rule:
            order._th_apply_fixed_price_rule(fixed_price_rule, (fixed_price_rule.code or code).upper())
            return {'type': 'ir.actions.act_window_close'}

        card = self.env['loyalty.card'].search([('code', '=', code), ('program_type', '=', 'next_order_coupons')], limit=1)
        
        status = order._try_apply_code(code)

        if isinstance(status, dict) and status.get('error'):
            raise ValidationError(status['error'])
        else:
            card.state = 'used'
        # lấy rewards theo cả 2 kiểu return
        rewards = self.env['loyalty.reward']
        if isinstance(status, dict):
            if status.get('rewards'):
                rewards |= status['rewards']
            else:
                for v in status.values():
                    if hasattr(v, '_name') and v._name == 'loyalty.reward':
                        rewards |= v

        if not rewards:
            raise ValidationError(_("Không có phần thưởng nào cho khách hàng này!"))

        action = self.env['ir.actions.actions']._for_xml_id('sale_loyalty.sale_loyalty_reward_wizard_action')
        action['context'] = {
            'active_id': order.id,
            'default_reward_ids': rewards.ids,
        }
        return action