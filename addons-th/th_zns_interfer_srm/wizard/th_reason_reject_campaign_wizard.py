from odoo import models, fields

class ReasonRejectCampaignWizard(models.TransientModel):
    _name = "th.reason.reject.campaign.wizard"
    _description = "Reason reject campaign wizard"

    th_reason_reject = fields.Char(string="Lý do từ chối", store=True)

    # Hàm cập nhật lý do từ chối vào chiến dịch
    def action_update_reason_reject_campaign(self):
        campaign = self.env["th.zns.campaign"].browse(
            self.env.context.get("default_zns_campaign_id")
        )
        # Lưu lý do từ chối
        campaign.write({
            "th_reason_rejected": self.th_reason_reject
        })
        # Tạo một giao dịch "Nạp tiền" vào ví nhóm
        self.env["th.wallet.transaction"].with_context({"from_zns_campaign_topup":True, "reason":f"Hoàn tiền từ chiến dịch {self.env.context.get('campaign_name')} bị từ chối với lý do: {self.th_reason_reject}"}).create({
            "th_wallet_used_id": self.env.context.get("th_wallet_used_id"),
            "th_transaction_date": fields.Date.today(),
            "th_amount": self.env.context.get("th_amount"),
            "th_type": "topup",
            "th_user_id": self._uid,
            "th_wallet_balance": self.env.context.get("th_wallet_balance"),
            "th_content_transaction": f"Hoàn tiền từ chiến dịch {self.env.context.get('campaign_name')} bị từ chối với lý do: {self.th_reason_reject}"
        })
        msg = "Chiến dịch %s đã bị từ chối với lý do: %s" % (campaign.name, self.th_reason_reject)
        self.env["bus.bus"]._sendone(
            self.env.user.partner_id,
            "simple_notification",
            {
                "title": "Thông báo",
                "message": msg,
                "sticky": False,
                "warning": False,
            },
        )