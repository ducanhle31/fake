from odoo import api, fields, models, _
from xml.etree import ElementTree as etree
from odoo.exceptions import ValidationError, UserError
from datetime import datetime
import xmlrpc.client
from odoo.tools import float_compare
import logging

_logger = logging.getLogger(__name__)


class SaleLoyaltyCouponWizard(models.TransientModel):
    _inherit = 'sale.loyalty.coupon.wizard'

    def action_apply(self):
        self.ensure_one()
        if not self.order_id:
            raise ValidationError(_('Invalid sales order.'))
            
        now = fields.Datetime.now()
        # Kiểm tra mã trong active vouchers và thời gian
        active_program_ids = self.env['th.promotional.event'].search([('active_voucher', '=', True)])
        # Lấy vouchers có program_type là promo_code
        active_vouchers = active_program_ids.mapped('voucher').filtered(lambda v: v.program_type == 'promo_code')
        valid_coupon = False
        
        for voucher in active_vouchers:
            # Kiểm tra thời gian
            if ((not voucher.start_date or voucher.start_date <= now) and
                (not voucher.thc_date_to or voucher.thc_date_to >= now)):
                # Nếu thời gian hợp lệ thì kiểm tra mã
                for rule in voucher.rule_ids:
                    if rule.code and rule.code.strip() == self.coupon_code.strip():
                        valid_coupon = True
                        break
            if valid_coupon:
                break
                
        if not valid_coupon:
            raise ValidationError(_('Mã giảm giá này không hợp lệ hoặc đã hết hạn.'))
            
        # Tiếp tục xử lý với mã hợp lệ
        status = self.order_id._try_apply_code(self.coupon_code)
        if 'error' in status:
            raise ValidationError(status['error'])
            
        # Chỉ lấy rewards từ chương trình promo_code
        all_rewards = self.env['loyalty.reward']
        for rewards in status.values():
            filtered_rewards = rewards.filtered(
                lambda r: r.program_id.program_type == 'promo_code'
                          and r.program_id.th_origin_id
                          and r.order_id.th_origin_id
                          and r.program_id.th_origin_id == r.order_id.th_origin_id
            )
            all_rewards |= filtered_rewards
            
        action = self.env['ir.actions.actions']._for_xml_id('sale_loyalty.sale_loyalty_reward_wizard_action')
        action['context'] = {
            'active_id': self.order_id.id,
            'default_reward_ids': all_rewards.ids,
        }
        return action

class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'
    _description = "Mã giảm giá"

    start_date = fields.Datetime(string="Start Date")
    date_to = fields.Date(string="Validity")
    thc_date_to = fields.Datetime(string="Validity")
    program_type = fields.Selection(selection='_get_new_question_type', default='promotion', required=True)
    is_preorder = fields.Boolean("Preorder", store=True)
    th_2e_discount_loyalty_id = fields.Integer(string='ID mã giảm giá 2e')

    @api.model_create_multi
    def create(self, vals_list):
        if 'trigger_product_ids' in vals_list[0] and vals_list[0]['program_type'] not in ['gift_card', 'ewallet']:
            del vals_list[0]['trigger_product_ids']
        res = super(LoyaltyProgram, self).create(vals_list)
        if not self._context.get('th_test_import', False):
            self.th_synchronized_discount_loyalty(res)
        return res


    def write(self, values):
        # Add code here
        res = super(LoyaltyProgram, self).write(values)
        for rec in self:
            if rec.th_2e_discount_loyalty_id and not self._context.get('th_test_import', False):
                rec.th_synchronized_discount_loyalty(rec)

        return res

    def th_synchronized_discount_loyalty(self, res):
        data_to_send = False
        server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'vmc')], limit=1,
                                                      order='id desc')
        try:
            if not server_api:
                raise ValidationError('Không tìm thấy server!')
            result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
            db = server_api.th_db_api
            uid_api = server_api.th_uid_api
            password = server_api.th_password
            for item in res:
                loyal_rule = [(5, 0, 0)]
                for rule in res.rule_ids:
                    # if not rule.th_2e_rule_loyalty_id:
                    loyal_rule.append((0, 0, {
                        'product_category_id': rule.product_category_id.th_2e_id if rule.product_category_id else False,
                        'product_ids': rule.product_ids.mapped('th_e2_product_pro_id') if rule.product_ids else False,
                        'reward_point_mode': rule.reward_point_mode,
                        'mode': rule.mode,
                        'code': rule.code,
                        'minimum_amount': rule.minimum_amount,
                        'reward_point_split': rule.reward_point_split,
                        'reward_point_amount': rule.reward_point_amount,
                        'product_domain': rule.product_domain,
                        'minimum_qty': rule.minimum_qty,
                        'product_tag_id': rule.product_tag_id.th_2e_id if rule.product_tag_id else False,
                        'rule_sambala_id': rule.id,
                    }))
                loyal_reward = [(5, 0, 0)]
                for reward in res.reward_ids:
                    # if not reward.th_2e_reward_loyalty_id:
                    loyal_reward.append((0, 0, {
                        'discount_product_category_id': reward.discount_product_category_id.th_2e_id if reward.discount_product_category_id else False,
                        'reward_type': reward.reward_type,
                        'discount_line_product_id': False,
                        'reward_product_id': reward.reward_product_id.th_e2_product_pro_id if reward.reward_product_id else  False,
                        'reward_product_category': reward.reward_product_category.th_2e_id if reward.reward_product_category else False,
                        'reward_product_tag_id': reward.reward_product_tag_id.th_2e_id if reward.reward_product_tag_id else False,
                        'reward_product_qty': reward.reward_product_qty,
                        'discount_mode': reward.discount_mode,
                        'discount_applicability': reward.discount_applicability,
                        'discount_product_domain': reward.discount_product_domain,
                        'description': reward.description,
                        'discount_max_amount': reward.discount_max_amount,
                        'condition_des': reward.condition_des,
                        'discount': reward.discount,
                        'required_points': reward.required_points,
                        'clear_wallet': reward.clear_wallet,
                        'discount_product_ids': reward.discount_product_ids.mapped('th_e2_product_pro_id') if reward.discount_product_ids else False,
                        'discount_product_tag_id': reward.discount_product_tag_id.th_2e_id if reward.discount_product_tag_id else False,
                        'reward_sambala_id': reward.id,
                    }))
                data_to_send = {
                    'applies_on': item.applies_on,
                    'trigger': item.trigger,
                    'date_to': item.date_to,
                    'name': item.name,
                    'limit_usage': item.limit_usage,
                    'max_usage': item.max_usage,
                    'ecommerce_ok': item.ecommerce_ok,
                    'sale_ok': item.sale_ok,
                    'state': 'approved',
                    'start_date': item.start_date,
                    'thc_date_to': item.thc_date_to,
                    'is_preorder': item.is_preorder,
                    'reward_ids': loyal_reward,
                    'rule_ids': loyal_rule,
                    'loyal_sambala_id': item.id,
                    'program_type': item.program_type,
                    'active': item.active,
                }
                if data_to_send:
                    if not item.th_2e_discount_loyalty_id:
                        discount_loyalty = result_apis.execute_kw(db, uid_api, password, 'loyalty.program', 'create',
                                                                  [data_to_send])
                        item.with_context(th_test_import=True).write({'th_2e_discount_loyalty_id': discount_loyalty})
                    else:
                        discount_loyalty = result_apis.execute_kw(db, uid_api, password, 'loyalty.program', 'write',
                                                                  [[item.th_2e_discount_loyalty_id], data_to_send])
                    for rule in item.rule_ids:
                        e2_rule_id = result_apis.execute_kw(db, uid_api, password, 'loyalty.rule', 'search',
                                                            [[['rule_sambala_id', '=', rule.id], ['program_id', '=', item.th_2e_discount_loyalty_id]]])
                        rule.write({'th_2e_rule_loyalty_id': e2_rule_id[0] if e2_rule_id else False})
                    for reward in item.reward_ids:
                        e2_reward_id = result_apis.execute_kw(db, uid_api, password, 'loyalty.reward', 'search',
                                                            [[['reward_sambala_id', '=', reward.id], ['program_id', '=', item.th_2e_discount_loyalty_id]]])
                        reward.write({'th_2e_reward_loyalty_id': e2_reward_id[0] if e2_reward_id else False})
        except Exception as e:
            print(e)
            # self.env['th.log.api'].create({
            #     'state': 'error',
            #     'th_model': str(self._name),
            #     'th_description': str(e),
            #     'th_record_id': str(res.ids),
            #     'th_input_data': str(data_to_send),
            #     'th_function_call': str('th_synchronized_discount_loyalty'),
            # })
            return

    @api.constrains('thc_date_to')
    def _constrain_thc_date_to(self):
        for record in self:
            if record.thc_date_to:
                record.date_to = record.thc_date_to.date()

    @api.model
    def _get_new_question_type(self):
        selection = [('promotion', 'Khuyến mại'), ('promo_code', 'Mã giảm giá'), ('buy_x_get_y', 'Mua X tặng Y')]
        return selection

    def th_sync_loyalty_program(self):
        return self.env['loyalty.program'].search([]).ids

    def call_sync_discount_from_e2(self):
        return {
            "discounts": [
                {"id": item.id,
                 'trigger': item.trigger,
                 'date_to': item.date_to,
                 'name': item.name,
                 'limit_usage': item.limit_usage,
                 'max_usage': item.max_usage,
                 'ecommerce_ok': item.ecommerce_ok,
                 'sale_ok': item.sale_ok,
                 'state': 'approved',
                 'start_date': item.start_date,
                 'thc_date_to': item.thc_date_to,
                 'is_preorder': item.is_preorder,
                 'reward_ids': [{
                                    'discount_product_category_id': reward.discount_product_category_id.th_2e_id if reward.discount_product_category_id else False,
                                    'reward_type': reward.reward_type,
                                    'discount_line_product_id': False,
                                    'reward_product_id': reward.reward_product_id.th_e2_product_pro_id if reward.reward_product_id else False,
                                    'reward_product_category': reward.reward_product_category.th_2e_id if reward.reward_product_category else False,
                                    'reward_product_tag_id': reward.reward_product_tag_id.th_2e_id if reward.reward_product_tag_id else False,
                                    'reward_product_qty': reward.reward_product_qty,
                                    'discount_mode': reward.discount_mode,
                                    'discount_applicability': reward.discount_applicability,
                                    'discount_product_domain': reward.discount_product_domain,
                                    'description': reward.description,
                                    'discount_max_amount': reward.discount_max_amount,
                                    'condition_des': reward.condition_des,
                                    'discount': reward.discount,
                                    'required_points': reward.required_points,
                                    'clear_wallet': reward.clear_wallet,
                                    'discount_product_ids': reward.discount_product_ids.mapped(
                                        'th_e2_product_pro_id') if reward.discount_product_ids else False,
                                    'discount_product_tag_id': reward.discount_product_tag_id.th_2e_id if reward.discount_product_tag_id else False,
                                    'reward_sambala_id': reward.id,
                                    } for reward in item.reward_ids],
                 'rule_ids': [{
                                  'product_category_id': rule.product_category_id.th_2e_id if rule.product_category_id else False,
                                  'product_ids': rule.product_ids.mapped(
                                      'th_e2_product_pro_id') if rule.product_ids else False,
                                  'reward_point_mode': rule.reward_point_mode,
                                  'mode': rule.mode,
                                  'code': rule.code,
                                  'minimum_amount': rule.minimum_amount,
                                  'reward_point_split': rule.reward_point_split,
                                  'reward_point_amount': rule.reward_point_amount,
                                  'product_domain': rule.product_domain,
                                  'minimum_qty': rule.minimum_qty,
                                  'product_tag_id': rule.product_tag_id.th_2e_id if rule.product_tag_id else False,
                                  'rule_sambala_id': rule.id,
                                  } for rule in item.rule_ids],
                 'loyal_sambala_id': item.id,
                 'program_type': item.program_type,
                 } for item in self.search([])]}

    @api.model
    def _program_type_default_values(self):
        res = super()._program_type_default_values()
        res['promo_code']['reward_ids'] = [(5, 0, 0), (0, 0, {
            'reward_type': 'discount',
            'discount_mode': 'percent',
            'discount': 10,
            'discount_applicability': 'order',
        })]
        return res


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
            if program and program.program_type != 'buy_x_get_y' and vals.get('reward_type') == 'discount' and vals.get('discount_max_amount') == 0:
                raise UserError('Vui lòng không thiết lập giá trị Giảm giá tối đa bằng 0 cho Chiết khấu trong Phần thưởng !')
            if not vals.get('condition_des'):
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
                    
                    # Cập nhật reward_ids với các rewards thỏa mãn điều kiện
                    wizard.reward_ids = self.env['loyalty.reward'].search(rewards_domain)
                else:
                    wizard.reward_ids = self.env['loyalty.reward']  


#     def th_get_loyalty_reward_domain(self):
#         active_program_ids = self.env['th.promotional.event'].search([('active_voucher', '=', True)])
#         if not self._context.get('promotion', False):
#             res = [('id', 'in', active_program_ids.voucher.reward_ids.ids),
#                    ('program_id.program_type', '=', 'promo_code'),
#                    '|',
#                    ('program_id.start_date', '<=', fields.Datetime.now()),
#                    ('program_id.start_date', '=', False),
#                    '|',
#                    ('program_id.thc_date_to', '>=', fields.Datetime.now()),
#                    ('program_id.thc_date_to', '=', False)]
#         else:
#             res = [('id', 'in', active_program_ids.voucher.reward_ids.ids),
#                    ('program_id.program_type', 'in', ('promotion', 'buy_x_get_y')),
#                    '|', ('program_id.start_date', '<=', datetime.now()), ('program_id.start_date', '=', False), '|',
#                    ('program_id.thc_date_to', '>=', datetime.now()), ('program_id.thc_date_to', '=', False)]
#         return res
