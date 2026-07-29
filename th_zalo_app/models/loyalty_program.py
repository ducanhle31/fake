# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from uuid import uuid4


class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'
    _description = 'Loyalty Program'

    def th_get_all_loyalty_program(self):
        vals = [{
            "id": loyalty.id,
            "name": loyalty.name,
            "program_type": loyalty.program_type,
            "rule_ids": [{
                "id": 1,
                "code": rec.code,
                "product_ids": rec.product_ids.ids,
            } for rec in loyalty.rule_ids if loyalty.rule_ids],
            "reward_ids": [{
                "id": rec.id,
                "program_id": rec.program_id.id,
                "description": rec.description,
                "discount": rec.discount,
                "reward_type": rec.reward_type,
                "discount_applicability": rec.discount_applicability,
                "discount_max_amount": rec.discount_max_amount,
                "discount_product_ids": rec.discount_product_ids.ids,
                "reward_product_id": rec.reward_product_id.id,
            } for rec in loyalty.reward_ids if loyalty.reward_ids],
        } for loyalty in self.search([])]
        return vals


class LoyaltyReward(models.Model):
    _inherit = 'loyalty.reward'

    def check_loyalty_reward(self, product_ids=None):
        if not product_ids:
            return []
        reward = self.env['loyalty.reward'].search([('discount_product_ids', 'in', product_ids)])
        datas = [{"id": rec.id,
                  "program_id": rec.program_id.id,
                  "description": rec.description,
                  "discount_applicability": rec.discount_applicability,
                  "discount": rec.discount,
                  "program_type": rec.program_type,
                  "reward_type": rec.reward_type,
                  "discount_max_amount": rec.discount_max_amount,
                  "discount_product_ids": rec.discount_product_ids.ids,
                  "reward_product_id": rec.reward_product_id.id, } for rec in reward]
        return datas