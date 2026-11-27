from odoo import fields, models, api, _
from odoo.exceptions import ValidationError


class ThDifficultyLevel(models.Model):
    _name = "th.difficulty.level"
    _description = "Đội dự án ITC"

    name = fields.Char(string="Tên")
    diff_point = fields.Integer("Điểm KPI")
    description = fields.Text("Mô tả")

    @api.constrains('name')
    def _check_name_uniq(self):
        for rec in self:
            if self.search_count([('name', '=', rec.name), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên %s đã tồn tại." % rec.name)
