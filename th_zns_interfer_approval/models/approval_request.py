from odoo import api, fields, models


class ApprovalRequest(models.Model):
    _inherit = "th.custom.approval.request"
    _description = "Approval request expand"

    approval_zalo_wallet = fields.Boolean(
        string="Cấp duyệt cho ví Zalo", store=True
    )
    th_zns_wallet_id = fields.Many2one(
        comodel_name="th.zns.wallet", string="Ví ZNS", store=True
    )

    def th_action_mark_completed(self):
        wallet_requests = self.filtered(lambda rec: rec.th_zns_wallet_id and rec.th_request_status == "approved")
        other_requests = self - wallet_requests

        if other_requests:
            super(ApprovalRequest, other_requests).th_action_mark_completed()

        for rec in wallet_requests:
            rec.write({"th_request_status": "completed"})
            self.env["th.wallet.transaction"].create(
                {
                    "th_wallet_used_id": rec.th_zns_wallet_id.id,
                    "th_transaction_date": fields.Date.today(),
                    "th_amount": rec.th_amount,
                    "th_type": "topup",
                    "th_user_id": self.env.uid,
                }
            )

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        for rec in res:
            if rec._context.get("from_zns_wallet"):
                rec.action_confirm()
        return res
