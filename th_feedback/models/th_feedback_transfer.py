from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ThFeedbackTransfer(models.Model):
    _name = "th.feedback.transfer"
    _description = "Phiếu chuyển phiếu feedback"

    th_transfer_date = fields.Date(string="Ngày chuyển giao", required=True)
    th_reason = fields.Text(string="Lý do chuyển giao", required=True)
    th_category_id = fields.Many2one("th.feedback.category", string="Danh mục feedback", required=True)
    th_topic_id = fields.Many2one("th.feedback.topic",string="Chủ đề",domain="[('th_category_id', '=', th_category_id)]", required=True)
    th_team_id = fields.Many2one("th.feedback.team", string="Đội", required=True)
    th_assign_id = fields.Many2one("res.users", string="Chuyển tới",domain="[('id', 'in', th_user_auto_assign_ids)]")
    th_user_transfer_id = fields.Many2one("res.users", string="Người chuyển giao", default=lambda self: self.env.user.id)
    th_ticket_id = fields.Many2one("th.feedback.ticket", string="Phiếu feedback")
    th_user_auto_assign_ids = fields.Many2many("res.users", string="Người tự động gán", compute="_compute_get_user_auto_assign")

    
    @api.depends('th_team_id')
    def _compute_get_user_auto_assign(self):
        for record in self:
            if record.th_team_id:
                record.th_user_auto_assign_ids = record.th_team_id.th_user_auto_assign_ids
            else:
                record.th_user_auto_assign_ids = []
                
    # xử lý logic chuyển giao
    def action_confirm(self):
        """Xác nhận chuyển giao và cập nhật ticket"""
        for record in self:
            if record.th_ticket_id:
                record.th_ticket_id.write({
                    'th_assign_id': record.th_assign_id.id,
                    'th_category_id': record.th_category_id.id,
                    'th_topic_id': record.th_topic_id.id,
                    'th_team_id': record.th_team_id.id,
                })
        return {'type': 'ir.actions.act_window_close'}

    # # Thêm button confirm vào view
    # def write(self, vals):
    #     res = super(ThFeedbackTransfer, self).write(vals)
    #     if res:
    #         self.action_confirm()
    #     return res

    # @api.model
    # def create(self, vals):
    #     record = super(ThFeedbackTransfer, self).create(vals)
    #     record.action_confirm()
    #     return record
    

    # xử lý logic auto assign
    @api.onchange("th_team_id")
    def _onchange_auto_assign(self):
        if self.th_team_id.th_auto_assign:
            assign_to_users = self.th_team_id.th_user_auto_assign_ids
            if not assign_to_users:
                return
            # Lấy số lượng phiếu cho mỗi người
            user_ticket_counts = {}
            for user in assign_to_users:
                if self.th_team_id.th_assign_method == "equal_tickets":
                    count = self.env["th.feedback.ticket"].search_count(
                        [("th_assign_id", "=", user.id)]
                    )
                else:  # equal_open_tickets
                    count = self.env["th.feedback.ticket"].search_count(
                        [
                            ("th_assign_id", "=", user.id),
                            (
                                "th_stage_id.th_ticket_stage",
                                "not in",
                                ["close", "cancel"],
                            ),
                        ]
                    )
                user_ticket_counts[user.id] = count

            # Tìm người có số lượng phiếu ít nhất
            min_tickets = min(user_ticket_counts.values())
            users_with_min = [
                uid for uid, count in user_ticket_counts.items() if count == min_tickets
            ]
            # Gán phiếu cho người có số lượng phiếu ít nhất
            if users_with_min:
                self.th_assign_id = users_with_min[0]
            # Cập nhật số lượng phiếu cho đội
            self.th_team_id.th_ticket_count += 1
