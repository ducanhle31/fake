import json

from odoo import api, fields, models, _


class ThHelpdeskTransfer(models.Model):
    _name = "th.helpdesk.transfer"
    _description = "Chuyển đổi hỗ trợ"
    _order = "th_transfer_date desc, id desc"
    _rec_name = "th_reason"

    th_transferor_user_id = fields.Many2one(
        "res.users",
        string="Người chuyển giao",
        default=lambda self: self.env.user,
    )
    th_transfer_to_id = fields.Many2one("res.users", string="Chuyển tới")
    th_original_assignee_id = fields.Many2one("res.users", string="Người xử lý ban đầu")
    th_transfer_date = fields.Datetime(string="Ngày chuyển giao", default=fields.Datetime.now)
    th_reason = fields.Char(string="Lý do", required=True)
    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Phiếu hỗ trợ", ondelete="cascade")
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Chuyển sang đội")
    th_support_area_id = fields.Many2one("th.support.area.ce", string="Khu vực hỗ trợ")
    th_category_characteristic_id = fields.Many2one("th.category.characteristic.ce", string="Đặc điểm danh mục")

    th_ticket_type = fields.Selection(
        [("external", "Phiếu hộ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")],
        string="Loại ticket",
    )
    th_category_id = fields.Many2one("th.helpdesk.category.ce", string="Danh mục hỗ trợ")
    th_topic_id = fields.Many2one("th.helpdesk.topic", string="Chủ đề")
    th_transfer = fields.Boolean(string="Escalation", default=False)
    th_user_groups = fields.Boolean(string="Groups")
    th_transfer_to_id_domain = fields.Char(
        string="Transfer to Domain",
        compute="_compute_th_transfer_to_id_domain",
        default="[]",
    )

    th_state = fields.Selection(
        [("draft", "Draft"), ("done", "Done"), ("cancel", "Cancel")],
        default="done",
    )

    @api.depends(
        "th_team_id",
        "th_team_id.th_member_ids",
        "th_team_id.th_user_id",
    )
    def _compute_th_transfer_to_id_domain(self):
        for rec in self:
            users = self.env["res.users"].browse()

            if rec.th_team_id:
                users = rec.th_team_id._get_assignable_users()

            users = users.filtered(lambda u: u.active)

            domain = [("id", "in", users.ids)] if users else [("id", "=", False)]
            rec.th_transfer_to_id_domain = json.dumps(domain)

    @api.onchange("th_team_id")
    def _onchange_th_team_id(self):
        for rec in self:
            rec.th_transfer_to_id = False

    def action_th_apply(self):
        for rec in self:
            vals = {
                "th_ticket_type": rec.th_ticket_type,
                "th_support_area_id": rec.th_support_area_id.id or False,
                "th_category_id": rec.th_category_id.id or False,
                "th_category_characteristic_id": rec.th_category_characteristic_id.id or False,
                "th_topic_id": rec.th_topic_id.id or False,
                "th_user_id": rec.th_transfer_to_id.id or False,
            }

            vals.update({
                "th_team_id": rec.th_team_id.id or False,
            })

            rec.th_ticket_id.sudo().write(vals)
            rec.th_ticket_id.message_post(body=_("Ticket transferred: %s") % rec.th_reason)

        return True
