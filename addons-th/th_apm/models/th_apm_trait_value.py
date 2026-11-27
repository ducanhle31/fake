from odoo import fields, models


class APMTraitValue(models.Model):
    _name = "th.apm.trait.value"
    _description = "Giá trị đặc điểm"
    _rec_name = "name"

    name = fields.Char(string="Giá trị", required=True)
    th_apm_trait_id = fields.Many2one("th.apm.trait", string="Đặc điểm")
