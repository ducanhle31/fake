from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ApprovalCategory(models.Model):
    _inherit = "th.custom.approval.category"

    th_is_zns_approval_expense = fields.Boolean(
        string="Duyệt chi phí cho Zalo", store=True, default=False
    )

    @api.constrains("th_is_zns_approval_expense")
    def _constrain_th_is_zns_approval_expense(self):
        for rec in self:
            if rec.th_is_zns_approval_expense and any(
                x.th_is_zns_approval_expense
                for x in self.env["th.custom.approval.category"].search([("id", "!=", rec.id)])
            ):
                raise ValidationError("Đã tồn tại bản ghi được duyệt chi phí cho Zalo!")
