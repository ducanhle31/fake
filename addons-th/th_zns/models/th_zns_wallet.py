from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ZnsWallet(models.Model):
    _name = "th.zns.wallet"
    _description = "Zns Wallet"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên ví", store=True, required=True)
    th_current_balance = fields.Float(string="Số dư", store=True, default=0.0)
    th_is_wallet_zalo_sam = fields.Boolean(string="Là ví Zalo Sam")
    th_wallet_parent_id = fields.Many2one(
        comodel_name="th.zns.wallet", string="Ví cha", store=True
    )
    th_oa_id = fields.Many2one(
        comodel_name="th.zalo.account",
        string="Zalo OA",
        store=True,
    )
    th_transaction_ids = fields.One2many(
        comodel_name="th.wallet.transaction",
        inverse_name="th_wallet_used_id",
        string="Các giao dịch",
    )
    th_zns_team_id = fields.Many2one(
        comodel_name="th.zns.team", string="Đội nhóm", store=True
    )

    # Hàm ràng buộc chỉ cho phép tồn tại một ví zalo sam với một Zalo OA tương ứng
    @api.constrains("th_is_wallet_zalo_sam", "th_oa_id")
    def _constraint_wallet_zalo_sam(self):
        for rec in self:
            if rec.th_is_wallet_zalo_sam and rec.th_oa_id:
                wallet_count = self.env["th.zns.wallet"].search_count(
                    [
                        ("id", "!=", rec.id),
                        ("th_is_wallet_zalo_sam", "=", True),
                        ("th_oa_id", "=", rec.th_oa_id.id),
                    ],
                )
                if wallet_count > 0:
                    raise ValidationError(
                        "Chỉ cho phép tồn tại một ví zalo sam với một Zalo OA tương ứng!"
                    )

    # Hàm khi tạo ví là ví con của một ví khác thì tự động lấy "Zalo OA" theo ví cha
    @api.onchange("th_is_wallet_zalo_sam", "th_wallet_parent_id")
    def _onchange_th_oa_id(self):
        for rec in self:
            if rec.th_wallet_parent_id and rec.th_is_wallet_zalo_sam == False:
                rec.th_oa_id = rec.th_wallet_parent_id.th_oa_id

    # Mở form yêu cầu cấp duyệt chi phí
    # def action_server_approval_request_expense(self):
    #     self.ensure_one()
    #     # Lấy lĩnh vực phê duyệt cho zns
    #     approval_category_zns = self.env["approval.category"]
    #     return {
    #         "type": "ir.actions.act_window",
    #         "name": f"Yêu cầu cấp duyệt chi phí cho {self.name}",
    #         "res_model": "approval.request",
    #         "view_mode": "form",
    #         "target": "new",
    #         "context": {
    #             "default_approval_zalo_wallet": True,
    #             "default_th_zns_wallet_id": self.id,
    #             "from_zns_wallet": True,
    #             "default_request_owner_id": self._uid,
    #             # "default_th_sector_id": 
    #         },
    #     }
