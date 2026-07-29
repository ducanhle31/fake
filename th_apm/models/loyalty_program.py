from odoo import api, fields, models, _
from xml.etree import ElementTree as etree
from odoo.exceptions import ValidationError, UserError
from datetime import datetime
import xmlrpc.client

class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'
    _description = "Mã giảm giá"


    start_date = fields.Datetime(string="Start Date")
    date_to = fields.Date(string="Validity")
    thc_date_to = fields.Datetime(string="Validity")
    # program_type = fields.Selection(selection='_get_new_question_type', default='promotion', required=True)
    is_preorder = fields.Boolean("Preorder", store=True)
    th_2e_discount_loyalty_id = fields.Integer(string='ID mã giảm giá 2e')
    th_origin_id = fields.Many2one('th.origin', string="Dòng sản phẩm")
    ecommerce_ok = fields.Boolean("Available on Website", default=True)

    @api.constrains('thc_date_to')
    def _constrain_thc_date_to(self):
        for record in self:
            if record.thc_date_to:
                record.date_to = record.thc_date_to.date()

    # @api.model
    # def _get_new_question_type(self):
    #     selection = [('promotion', 'Khuyến mại'), ('promo_code', 'Mã giảm giá'), ('buy_x_get_y', 'Mua X tặng Y')]
    #     return selection

    def th_sync_loyalty_program(self):
        return self.env['loyalty.program'].search([]).ids

    # @api.model
    # def _program_type_default_values(self):
    #     res = super()._program_type_default_values()
    #     res['promo_code']['reward_ids'] = [(5, 0, 0), (0, 0, {
    #         'reward_type': 'discount',
    #         'discount_mode': 'percent',
    #         'discount': 10,
    #         'discount_applicability': 'order',
    #     })]
    #     return res


class LoyaltyReward(models.Model):
    _inherit = 'loyalty.reward'
    _description = ""

    condition_des = fields.Text(string="Condition Description")
    reward_product_category = fields.Many2one("product.category", string="Categories")
    th_2e_reward_loyalty_id = fields.Integer(string="ID Reward e2")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            program = self.env['loyalty.program'].browse(vals.get('program_id', []))
            if (program and program.program_type not in ('buy_x_get_y', 'gift_card', 'ewallet') and vals.get('reward_type') == 'discount'
                    and vals.get('discount_max_amount') == 0):
                raise UserError(
                    'Vui lòng không thiết lập giá trị Giảm giá tối đa bằng 0 cho Chiết khấu trong Phần thưởng !')
            if (program and program.program_type not in ('buy_x_get_y', 'gift_card', 'ewallet') and
                    not vals.get('condition_des')):
                raise UserError('Vui lòng thêm Mô tả điều kiện trong Phần thưởng !')
        res = super().create(vals_list)
        res._create_missing_discount_line_products()
        return res


class LoyaltyRule(models.Model):
    _inherit = 'loyalty.rule'
    _description = ""

    th_2e_rule_loyalty_id = fields.Integer(string="ID Reward e2")


class SaleLoyaltyRewardWizard(models.TransientModel):
    _inherit = 'sale.loyalty.reward.wizard'

    #     selected_reward_id = fields.Many2one('loyalty.reward',
    #                                          domain=lambda self: self.th_get_loyalty_reward_domain())

    @api.depends('order_id')
    def _compute_claimable_reward_ids(self):
        # Gọi phương thức gốc để lấy rewards từ order
        super(SaleLoyaltyRewardWizard, self)._compute_claimable_reward_ids()

        for wizard in self:
            # if not wizard.id:
            #     # Bỏ qua các wizard mới tạo
            #     continue

            if wizard.order_id:
                # Tìm rewards từ active promotional events
                active_program_ids = self.env['th.promotional.event'].search([('active_voucher', '=', True)])
                filtered_programs = active_program_ids.filtered(
                    lambda p: any(v.program_type in ['promotion', 'buy_x_get_y'] for v in p.voucher)
                )
                # Lấy rewards từ active_program_ids
                active_rewards = self.env['loyalty.reward']
                for program in filtered_programs:
                    for voucher in program.voucher:
                        active_rewards |= voucher.reward_ids

                now = fields.Datetime.now()

                # Lọc rewards theo điều kiện thời gian và program_type
                if active_rewards:
                    rewards_domain = [
                        ('id', 'in', wizard.reward_ids.ids),
                        ('id', 'in', active_rewards.ids),
                        ('program_id.th_origin_id', '=', wizard.order_id.th_origin_id.id),
                        '|', ('program_id.start_date', '<=', now), ('program_id.start_date', '=', False),
                        '|', ('program_id.thc_date_to', '>=', now), ('program_id.thc_date_to', '=', False)
                    ]
                    # Thêm điều kiện lọc theo chiến dịch cho đơn hàng APM
                    if wizard.order_id.th_apm_id and wizard.order_id.th_apm_id.th_campaign_id.state == 'approve':
                        rewards_domain.append(('program_id', 'in', wizard.order_id.th_apm_id.th_campaign_id.th_program_ids.ids))
                    # Cập nhật reward_ids với các rewards thỏa mãn điều kiện
                    wizard.reward_ids = self.env['loyalty.reward'].search(rewards_domain)
                else:
                    wizard.reward_ids = self.env['loyalty.reward']




