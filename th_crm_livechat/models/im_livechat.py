# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields
from odoo.addons.http_routing.models.ir_http import slug
from odoo.tools.translate import html_translate


class ImLivechatChannel(models.Model):
    _inherit = 'im_livechat.channel'

    th_store_livechat = fields.Selection(selection=[('crm', 'CRM'), ('prm', 'PRM'), ('vmc', 'VMC')], string="Kho cơ hội", required=1, default='crm')
    th_origin_id = fields.Many2one('th.origin', string='Trường đại học')
