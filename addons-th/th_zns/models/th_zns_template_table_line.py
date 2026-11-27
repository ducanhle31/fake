from odoo import models, fields

class ZnsTemplateTableLine(models.Model):
    _name = "th.zns.template.table.line"
    _description = "ZNS Template Table Line"

    name = fields.Char(string="Tiêu đề", store=True)
    th_param_id = fields.Many2one(
        comodel_name="th.zns.param", string="Tham số", store=True
    )
    th_zns_template_id = fields.Many2one(
        comodel_name="th.zns.template", string="Mẫu ZNS", store=True
    )
