from odoo import fields, models, api


class ThEMployee(models.Model):
    _inherit = "hr.employee"

    th_rank_code_id = fields.Many2one(comodel_name="th.rank.code", string="Mã Ngạch-Bậc")