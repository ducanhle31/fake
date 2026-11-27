from odoo import models, fields, api


class ResGroups(models.Model):
    _inherit = 'res.groups'

    th_group_type = fields.Selection([('aum', 'AUM'),('other', 'Khác')],string="Phân loại nhóm",help="Phân loại nhóm người dùng")

