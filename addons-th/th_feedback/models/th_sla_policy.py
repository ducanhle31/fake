from odoo import fields, models


class SlaDeadline(models.Model):
    _name = "th.sla.policy"
    _description = "Chính sách SLA"

    name = fields.Char(string="Tên chính sách", required=True)
    th_description = fields.Html(string="Mô tả")
    th_hour = fields.Float(string="Giờ")
