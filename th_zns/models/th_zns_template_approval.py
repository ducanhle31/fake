from odoo import models, fields


class ZnsTemplateApproval(models.Model):
    _name = "th.zns.template.approval"
    _description = "Zns template approval"

    th_zns_template_id = fields.Many2one(
        comodel_name="th.zns.template", string="Mẫu ZNS", store=True
    )
    user_id = fields.Many2one(
        comodel_name="res.users", string="Tên người duyệt", store=True
    )
    th_is_approved = fields.Boolean(string="Đã phê duyệt", store=True)
