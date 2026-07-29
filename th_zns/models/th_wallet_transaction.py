from odoo import models, fields, api
from odoo.exceptions import ValidationError


class WalletTransaction(models.Model):
    _name = "th.wallet.transaction"\ 
    
    _description = "Wallet transaction"

    th_wallet_used_id = fields.Many2one(
        comodel_name="th.zns.wallet", string="Ví sử dụng   dghbsdfgsdfgg", store=True
    )
    th_transaction_date = fields.Date(string="Ngày giao dịch", store=True)
    th_amount = fields.Float(string="Số tiền", store=True, default=0.0)
    th_type = fields.Selection(
        selection=[
            ("topup", "Nạp tiền"),
            ("spend", "Chi tiền"),
        ],
        string="Loại giao dịch",
        store=True,
    )
    th_user_id = fields.Many2one(
        comodel_name="res.users", string="Người thực hiện", store=True
    )
    th_wallet_balance = fields.Float(
        string="Số dư ví", default=0.0, compute="_compute_wallet_balance", store=True
    )
    th_content_transaction = fields.Char(string="Nội dung giao dịch", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        for rec in res:
            if rec.th_wallet_used_id:
                # Giao dịch chi tiền thì số dư phải >= số tiền chi
                if rec.th_type == "spend":
                    if rec.th_wallet_used_id.th_current_balance >= rec.th_amount:
                        # Cập nhật số dư ví
                        balance = (
                            rec.th_wallet_used_id.th_current_balance - rec.th_amount
                        )
                        rec.th_wallet_balance = balance
                        rec.th_wallet_used_id.th_current_balance = balance
                        # Nếu ví đang dùng có nối đến ví cha ==> Lưu lịch sử giao dịch và cập nhật tiền vào ví cha
                        if rec.th_wallet_used_id.th_wallet_parent_id:
                            parent_balance = (
                                rec.th_wallet_used_id.th_wallet_parent_id.th_current_balance
                                - rec.th_amount
                            )
                            if self.env.context.get("from_zns_campaign", False):
                                rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                                    {
                                        "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                        "th_transaction_date": fields.Date.today(),
                                        "th_amount": rec.th_amount,
                                        "th_type": "spend",
                                        "th_user_id": self.env.uid,
                                        "th_wallet_balance": parent_balance,
                                        "th_content_transaction": self.env.context.get("content")
                                    }
                                ) 
                            elif self.env.context.get("from_zns_campaign_webhook", False):
                                rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                                    {
                                        "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                        "th_transaction_date": fields.Date.today(),
                                        "th_amount": rec.th_amount,
                                        "th_type": "spend",
                                        "th_user_id": self.env.context.get("uid_create"),
                                        "th_wallet_balance": parent_balance,
                                        "th_content_transaction": self.env.context.get("content")
                                    }
                                )                         
                            else:
                                rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                                    {
                                        "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                        "th_transaction_date": fields.Date.today(),
                                        "th_amount": rec.th_amount,
                                        "th_type": "spend",
                                        "th_user_id": self.env.uid,
                                        "th_wallet_balance": parent_balance,
                                    }
                                )

                    else:
                        raise ValidationError("Số dư trong ví không đủ để chi tiền!")
                elif rec.th_type == "topup":
                    # Cập nhật số dư ví
                    balance = rec.th_wallet_used_id.th_current_balance + rec.th_amount
                    rec.th_wallet_balance = balance
                    rec.th_wallet_used_id.th_current_balance = balance
                    # Nếu ví đang dùng có nối đến ví cha ==> Lưu lịch sử giao dịch và cập nhật tiền vào ví cha
                    if rec.th_wallet_used_id.th_wallet_parent_id:
                        parent_balance = (
                            rec.th_wallet_used_id.th_wallet_parent_id.th_current_balance
                            + rec.th_amount
                        )
                        if self.env.context.get("from_zns_campaign_topup", False):
                            rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                                {
                                    "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                    "th_transaction_date": fields.Date.today(),
                                    "th_amount": rec.th_amount,
                                    "th_type": "topup",
                                    "th_user_id": self.env.uid,
                                    "th_wallet_balance": parent_balance,
                                    "th_content_transaction": self.env.context.get("reason")
                                }
                            )
                        elif self.env.context.get("from_zns_campaign_webhook", False):
                                rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                                    {
                                        "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                        "th_transaction_date": fields.Date.today(),
                                        "th_amount": rec.th_amount,
                                        "th_type": "topup",
                                        "th_user_id": self.env.context.get("uid_create"),
                                        "th_wallet_balance": parent_balance,
                                        "th_content_transaction": self.env.context.get("content")
                                    }
                                ) 
                        else:
                            rec.th_wallet_used_id.th_wallet_parent_id.th_transaction_ids.create(
                            {
                                "th_wallet_used_id": rec.th_wallet_used_id.th_wallet_parent_id.id,
                                "th_transaction_date": fields.Date.today(),
                                "th_amount": rec.th_amount,
                                "th_type": "topup",
                                "th_user_id": self.env.uid,
                                "th_wallet_balance": parent_balance,
                            }
                        )
        return res
