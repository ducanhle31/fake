# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields
from odoo.osv import expression
import json

import textwrap


class ChatbotScriptAnswer(models.Model):
    _inherit = 'chatbot.script.answer'

    name = fields.Char(store=True)
    th_major_id = fields.Many2one('th.major', string='ngành học')
    th_major_domain = fields.Char(string="domain", compute="th_domain_th_major_id")

    @api.depends('chatbot_script_id.th_origin_id')
    def th_domain_th_major_id(self):
        for rec in self:
            domain = []
            if rec.chatbot_script_id.th_origin_id:
                domain.append(('id', 'in', rec.chatbot_script_id.th_origin_id.th_university_major_ids.mapped('th_major_id').ids))
            rec.th_major_domain = json.dumps(domain)

    @api.onchange('th_major_id')
    def onchange_th_major_id(self):
        for rec in self:
            rec.name = False
            if rec.th_major_id:
                rec.name = rec.th_major_id.name
