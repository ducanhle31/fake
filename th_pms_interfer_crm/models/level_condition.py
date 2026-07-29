from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
class ThLevelCondition(models.Model):
    _inherit = "th.level.condition"

    th_no_profile = fields.Boolean(string="Chưa có hồ sơ")
    th_missing_profile = fields.Boolean(string="Hồ sơ thiếu")
    th_enough_profile = fields.Boolean(string="Hồ sơ đủ")
    th_handed_over_profile = fields.Boolean(string="Đã bàn giao hồ sơ đủ")

