from odoo import _, fields, models
from odoo.exceptions import ValidationError


class ZnsWallet(models.Model):
    _inherit = "th.zns.wallet"

    th_approval_request_ids = fields.One2many(
        comodel_name="th.custom.approval.request",
        inverse_name="th_zns_wallet_id",
        string="Yêu cầu cấp duyệt chi phí",
    )

    def action_server_approval_request_expense(self):
        self.ensure_one()
        approval_category_zns = self.env["th.custom.approval.category"].search(
            [("th_is_zns_approval_expense", "=", True)], limit=1
        )
        if not approval_category_zns:
            raise ValidationError(_("Chưa cấu hình loại phê duyệt chi phí ZNS."))

        return {
            "type": "ir.actions.act_window",
            "name": _("Yêu cầu cấp duyệt chi phí cho %s", self.name),
            "res_model": "th.custom.approval.request",
            "view_mode": "form",
            "target": "new",
            "context": {
                "form_view_initial_mode": "edit",
                "default_approval_zalo_wallet": True,
                "default_th_zns_wallet_id": self.id,
                "from_zns_wallet": True,
                "default_th_request_owner_id": self.env.user.id,
                "default_th_sector_id": approval_category_zns.th_sector_id.id,
                "default_th_category_id": approval_category_zns.id,
                "default_th_request_status": "new",
            },
        }
