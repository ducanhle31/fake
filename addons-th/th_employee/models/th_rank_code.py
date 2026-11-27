from odoo import fields, models, api


class RankCode(models.Model):
    _name = "th.rank.code"
    _description = "Mã Ngạch-Bậc"

    name = fields.Char(string="Mã Ngạch", required=1)
    th_department_id = fields.Many2one(comodel_name="hr.department", string="Phòng ban", required=1)