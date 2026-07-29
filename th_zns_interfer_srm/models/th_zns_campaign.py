from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import datetime
import pytz

class ZnsCampaign(models.Model):
    _inherit = "th.zns.campaign"

    th_tuition_ticket_ids = fields.One2many(
        comodel_name="th.tuition.ticket",
        inverse_name="th_zns_campaign_id",
        string="Danh sách phiếu chăm sóc học phí",
        store=True,
    )

    th_learning_ticket_ids = fields.One2many(
        comodel_name="th.learning.ticket",
        inverse_name="th_zns_campaign_id",
        string="Danh sách phiếu chăm sóc học tập",
        store=True,
    )

    th_tuition_ticket_count = fields.Integer(string="Số lượng phiếu chăm sóc học phí", compute="_compute_th_tuition_ticket_count")
    th_learning_ticket_count = fields.Integer(string="Số lượng phiếu chăm sóc học tập",  compute="_compute_th_learning_ticket_count")
    th_expected_costs = fields.Float(string="Chi phí dự kiến", default=0.0, store=True)
    th_reason_rejected = fields.Char(string="Lý do từ chối", store=True)
    is_outside_working_hours = fields.Boolean(
        compute="_compute_is_outside_working_hours", store=False
    )
    # Hiện nút "Duyệt" trên chiến dịch nếu là trưởng nhóm
    @api.depends_context("uid")
    def _compute_is_leader(self):
        self.ensure_one()
        team = self.env["th.zns.team"].search([
            ("th_oa_ids", "in", [self.th_oa_id.id]),
            "|",
            ("th_member_ids", "in", [self._uid]),
            ("th_leader_id", "=", self._uid)
        ])
        self.is_leader = team.th_leader_id.id == self._uid
    is_leader = fields.Boolean(string="Là trưởng nhóm", compute=_compute_is_leader)

    # Hàm tính số lượng phiếu chăm sóc học phí
    @api.depends("th_tuition_ticket_ids")
    def _compute_th_tuition_ticket_count(self):
        self.th_tuition_ticket_count = len(self.th_tuition_ticket_ids)

    # Hàm tính số lượng phiếu chăm sóc học tập
    @api.depends("th_learning_ticket_ids")
    def _compute_th_learning_ticket_count(self):
        self.th_learning_ticket_count = len(self.th_learning_ticket_ids)

    # Hàm mở popup hiển thị danh sách phiếu chăm sóc học phí
    def action_view_tuition_ticket(self):
        self.ensure_one()
        return {
            "name":"Danh sách phiếu chăm sóc học phí",
            "type":"ir.actions.act_window",
            "res_model":"th.tuition.ticket",
            "view_mode":"tree",
            "domain":[('id','in', self.th_tuition_ticket_ids.ids)],
            "target":"new"
        }

    # Hàm mở popup hiển thị danh sách phiếu chăm sóc học tập
    def action_view_learning_ticket(self):
        self.ensure_one()
        return {
            "name":"Danh sách phiếu chăm sóc học tập",
            "type":"ir.actions.act_window",
            "res_model":"th.learning.ticket",
            "view_mode":"tree",
            "domain":[('id','in', self.th_learning_ticket_ids.ids)],
            "target":"new"
        }

    # Hàm mở popup thêm người nhận vào chiến dịch
    def action_view_add_tickets_campaign(self):
        self.ensure_one()
        if not self.th_tuition_ticket_ids and self.th_learning_ticket_ids:
            return {
                "name":"Thêm người nhận",
                "type":"ir.actions.act_window",
                "res_model":"th.learning.ticket",
                "view_mode":"tree",
                "domain":[('id','not in', self.th_learning_ticket_ids.ids)],
                "target":"new",
                "context":{
                    "default_th_zns_campaign_id" : self.id,
                    "open_from_zns": True
                }
            }
        elif not self.th_learning_ticket_ids and self.th_tuition_ticket_ids:
            return {
                "name":"Thêm người nhận",
                "type":"ir.actions.act_window",
                "res_model":"th.tuition.ticket",
                "view_mode":"tree",
                "domain":[('id','not in', self.th_tuition_ticket_ids.ids)],
                "target":"new",
                "context":{
                    "default_th_zns_campaign_id" : self.id,
                    "open_from_zns": True
                }
            }

    # Hàm tính số tiền tạm tính của chiến dịch
    # @api.depends("th_tuition_ticket_ids", "th_learning_ticket_ids")
    # def _compute_expected_costs(self):
    #     for rec in self:
    #         # Tạm tính chi phí chiến dịch, tính thêm 10% phí VAT
    #         if rec.th_tuition_ticket_count == 0 and rec.th_learning_ticket_count > 0:
    #             campaign_cost = rec.th_learning_ticket_count * rec.th_zns_template_id.th_cost_template
    #             rec.th_expected_costs = campaign_cost + campaign_cost * 0.1
    #         elif rec.th_learning_ticket_count == 0 and rec.th_tuition_ticket_count > 0:
    #             campaign_cost = rec.th_tuition_ticket_count * rec.th_zns_template_id.th_cost_template
    #             rec.th_expected_costs = campaign_cost + campaign_cost * 0.1
    #         else:
    #             rec.th_expected_costs = 0

    # Hàm xử lý nút "Gửi duyệt" trên chiến dịch
    def action_waiting_internal(self):
        self.ensure_one()
        # Tìm nhóm theo thành viên/ trưởng nhóm tạo trong cùng OA
        # team = self.env["th.zns.team"].search([
        #     ("th_oa_ids", "in", [self.th_oa_id.id]),
        #     "|",
        #     ("th_member_ids", "in", [self._uid]),
        #     ("th_leader_id", "=", self._uid)
        # ])
        # Lấy ví nhóm
        wallet = self.env["th.zns.wallet"].search(
            [("th_oa_id", "=", self.th_oa_id.id), ("th_is_wallet_zalo_sam", "=", False), ("th_zns_team_id", "=", self.th_team_id.id)]
        )
        if not wallet:
            raise ValidationError("Không tìm thấy ví nhóm để chi trả chiến dịch!")
        # So sánh tiền trong ví với tiền chiến dịch
        if self.th_expected_costs > wallet.th_current_balance or self.th_actual_costs > wallet.th_current_balance:
            raise ValidationError("Ví nhóm không đủ tiền chi trả chiến dịch!")
        else:
            # Lấy lượng tin cần gửi:
            message_count = self.th_tuition_ticket_count if self.th_tuition_ticket_count >0 else self.th_learning_ticket_count 
            # Nếu số lượng tin cần gửi > số lượng tin nhắn cho phép trên OA
            if message_count > self.th_oa_id.th_daily_message_limit:
                raise ValidationError("Số lượng tin không đủ để gửi trong chiến dịch!")
            else:
                # Lấy leader phụ trách OA
                leader = self.th_zns_template_id.th_team_id.th_leader_id
                # Gửi thông báo cho leader
                self.activity_schedule(
                    activity_type_id=self.env.ref("mail.mail_activity_data_todo").id,
                    summary="Thông báo việc gửi tin ZNS cho chiến dịch",
                    note=f'Số tin ZNS cho chiến dịch: {self.th_zns_template_id.name} thỏa mãn với số lượng tin trong OA',
                    user_id=leader.id,
                )
                # Đồng thời tạo một giao dịch trên ví của đội nhóm đó
                wallet_balance = wallet.th_current_balance - self.th_expected_costs 
                self.env["th.wallet.transaction"].with_context({"from_zns_campaign":True, "content":f"Tạm tính chi phí cho chiến dịch {self.name}"}).create({
                    "th_wallet_used_id": wallet.id,
                    "th_transaction_date": fields.Date.today(),
                    "th_amount": self.th_expected_costs,
                    "th_type": "spend",
                    "th_user_id": self._uid,
                    "th_wallet_balance": wallet_balance,
                    "th_content_transaction": f"Tạm tính chi phí cho chiến dịch {self.name}"
                })
                # Đồng thời sẽ cập lại số lương tin được phép gửi trên OA
                self.th_oa_id.th_daily_message_limit = self.th_oa_id.th_daily_message_limit - message_count
                # Đổi trạng thái sang chờ duyệt:
                self.state = "waiting_internal"

    # Hàm xử lý nút "Duyệt" trên chiến dịch
    def action_in_progress(self):
        self.ensure_one()
        self.state = "in_progress"

    # Hàm ẩn nút "Gửi duyệt" ngoài giờ hành chính
    def _compute_is_outside_working_hours(self):
        vn_tz = pytz.timezone("Asia/Ho_Chi_Minh")
        for record in self:
            current_hour = datetime.now(pytz.utc).astimezone(vn_tz).hour
            # ngoài giờ làm việc: từ 21h -> 6h hôm sau
            record.is_outside_working_hours = (current_hour >= 21 or current_hour < 6)

    # Hàm xử lý nút "Từ chối" trên chiến dịch
    def action_rejected_internal(self):
        self.ensure_one()
        # Tìm nhóm theo thành viên/ trưởng nhóm tạo trong cùng OA
        team = self.env["th.zns.team"].search([
            ("th_oa_ids", "in", [self.th_oa_id.id]),
            "|",
            ("th_member_ids", "in", [self._uid]),
            ("th_leader_id", "=", self._uid)
        ])
        # Lấy ví nhóm
        wallet = self.env["th.zns.wallet"].search(
            [("th_oa_id", "=", self.th_oa_id.id), ("th_is_wallet_zalo_sam", "=", False), ("th_zns_team_id", "=", team.id)]
        )
        # Tính số tiền mới cho ví
        wallet_balance = wallet.th_current_balance + self.th_expected_costs 
        # Trả lại số lượng tin đã trừ ở trên bước gửi duyệt vào OA
        message_count = self.th_tuition_ticket_count if self.th_tuition_ticket_count >0 else self.th_learning_ticket_count
        self.th_oa_id.th_daily_message_limit = self.th_oa_id.th_daily_message_limit + message_count
        # Chuyển sang trạng thái từ chối nội bộ
        self.state = "rejected_internal"
        # Mở popup ghi lý do từ chối
        return {
            "type": "ir.actions.act_window",
            "name": "Lý do từ chối",
            "res_model": "th.reason.reject.campaign.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "campaign_name": self.name,
                "default_zns_campaign_id": self.id,
                "th_wallet_used_id": wallet.id,
                "th_amount": self.th_expected_costs,
                "th_wallet_balance": wallet_balance,
            },
        }