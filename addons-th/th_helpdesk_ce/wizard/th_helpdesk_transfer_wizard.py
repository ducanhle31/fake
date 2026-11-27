import json

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError


class ThHelpdeskTransferWizard(models.TransientModel):
    _name = "th.helpdesk.transfer.wizard"
    _description = "TH Helpdesk Transfer Wizard"

    th_transferor_user_id = fields.Many2one(
        "res.users",
        string="Người chuyển giao",
        default=lambda self: self.env.user,
    )
    th_transfer_to_id = fields.Many2one(
        "res.users",
        string="Chuyển sang",
        required=True,
    )
    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Ticket", required=True)
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Chuyển sang nhóm")
    th_ticket_type = fields.Selection(
        [("external", "Phiếu hỗ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")],
        string="Loại phiếu hỗ trợ",
    )
    th_category_id = fields.Many2one("th.helpdesk.category.ce", string="Danh mục")
    th_topic_id = fields.Many2one("th.helpdesk.topic", string="Chủ đề")
    th_transfer_date = fields.Datetime(string="Ngày chuyển giao", default=fields.Datetime.now)
    th_transfer = fields.Boolean(string="Escalation", default=False)
    th_user_groups = fields.Boolean(string='🛒')
    th_reason = fields.Char(string="Lý do", required=True)

    th_transfer_to_id_domain = fields.Char(
        string="Chuyển sang Domain",
        compute="_compute_th_transfer_to_id_domain",
        default="[]",
    )
    th_support_area_id = fields.Many2one(
        comodel_name="th.support.area.ce",
        string="Khu vực hỗ trợ"
    )
    th_category_characteristic_id = fields.Many2one(comodel_name="th.category.characteristic.ce",
                                                    string="Đặc điểm danh mục",
                                                    domain="[('th_category_id', '=?', th_category_id)]")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ticket_id = res.get("th_ticket_id") or self.env.context.get("default_th_ticket_id")
        if ticket_id:
            ticket = self.env["th.helpdesk.ticket"].browse(ticket_id)
            if ticket.exists():
                res.setdefault("th_ticket_type", ticket.th_ticket_type)
                res.setdefault("th_support_area_id", ticket.th_support_area_id.id)
                res.setdefault("th_category_id", ticket.th_category_id.id)
                res.setdefault("th_category_characteristic_id", ticket.th_category_characteristic_id.id)
                res.setdefault("th_topic_id", ticket.th_topic_id.id)
                res.setdefault("th_team_id", ticket.th_team_id.id)
                res.setdefault("th_transfer_to_id", ticket.th_user_id.id)
        return res

    @api.depends(
        "th_team_id",
        "th_team_id.th_member_ids",
        "th_team_id.th_user_id",
    )
    def _compute_th_transfer_to_id_domain(self):
        for wiz in self:
            users = self.env["res.users"].browse()
            if wiz.th_team_id:
                users = wiz.th_team_id._get_assignable_users()
            users = users.filtered(lambda u: u.active)
            domain = [("id", "in", users.ids)] if users else [("id", "=", False)]
            wiz.th_transfer_to_id_domain = json.dumps(domain)

    @api.onchange("th_topic_id")
    def _onchange_th_topic_id(self):
        """Tự động set team từ topic được chọn (tương đồng onchange_th_help_topic trong bản gốc)"""
        for wiz in self:
            topic = wiz.th_topic_id
            if topic:
                if topic.th_category_characteristic_id:
                    wiz.th_category_characteristic_id = topic.th_category_characteristic_id
                wiz.th_category_id = topic.th_category_id or topic.th_category_characteristic_id.th_category_id
                wiz.th_support_area_id = wiz.th_category_id.th_support_area_id
                if topic.th_team_id:
                    wiz.th_team_id = topic.th_team_id

    @api.onchange("th_category_id", "th_category_characteristic_id")
    def _onchange_th_category_id(self):
        for wiz in self:
            if wiz.th_category_id:
                wiz.th_support_area_id = wiz.th_category_id.th_support_area_id
                if wiz.th_category_id.th_team_id:
                    wiz.th_team_id = wiz.th_category_id.th_team_id
                if (
                    wiz.th_topic_id
                    and wiz.th_category_characteristic_id
                    and wiz.th_topic_id.th_category_characteristic_id != wiz.th_category_characteristic_id
                ):
                    wiz.th_topic_id = False
            else:
                wiz.th_category_characteristic_id = False
                wiz.th_topic_id = False

    @api.onchange("th_team_id")
    def _onchange_th_team_id(self):
        """Xóa transfer_to_id; nếu team thay đổi không khớp topic thì xóa topic
        (tương đồng onchange_th_team_id trong bản gốc)"""
        for wiz in self:
            wiz.th_transfer_to_id = False
            if wiz.th_topic_id and wiz.th_team_id and wiz.th_topic_id.th_team_id != wiz.th_team_id:
                wiz.th_topic_id = False

    def action_th_transfer(self):
        self.ensure_one()

        if not self.th_reason:
            raise UserError(_("Bắt buộc nhập lý do chuyển giao."))

        ticket = self.th_ticket_id.sudo()

        self.env["th.helpdesk.transfer"].sudo().create({
            "th_ticket_id": ticket.id,
            "th_transferor_user_id": self.th_transferor_user_id.id or self.env.user.id,
            "th_original_assignee_id": ticket.th_user_id.id,
            "th_transfer_to_id": self.th_transfer_to_id.id,
            "th_transfer_date": fields.Datetime.now(),
            "th_reason": self.th_reason,
            "th_team_id": self.th_team_id.id or False,
            "th_ticket_type": self.th_ticket_type,
            "th_support_area_id": self.th_support_area_id.id or False,
            "th_category_id": self.th_category_id.id or False,
            "th_category_characteristic_id": self.th_category_characteristic_id.id or False,
            "th_topic_id": self.th_topic_id.id or False,
            "th_transfer": self.th_transfer,
            "th_user_groups": self.th_user_groups,
            "th_state": "done",
        })

        vals = {
            "th_user_id": self.th_transfer_to_id.id,
            "th_team_id": self.th_team_id.id or False,
            "th_ticket_type": self.th_ticket_type,
            "th_support_area_id": self.th_support_area_id.id or False,
            "th_category_id": self.th_category_id.id or False,
            "th_category_characteristic_id": self.th_category_characteristic_id.id or False,
            "th_topic_id": self.th_topic_id.id or False,
        }

        ticket.write(vals)
        ticket.message_post(body=_("Chuyển giao ticket: %s") % self.th_reason)

        return self._action_after_transfer(ticket)

    def _action_after_transfer(self, ticket):
        try:
            ticket.with_user(self.env.user).check_access_rights("read")
            ticket.with_user(self.env.user).check_access_rule("read")
        except AccessError:
            action = self.env.ref("th_helpdesk_ce.action_th_helpdesk_ticket", raise_if_not_found=False)
            if action:
                result = action.sudo().read()[0]
                result.update({
                    "target": "main",
                    "domain": [],
                    "context": {"search_default_th_my_assigned": 1},
                })
                return result
        return {"type": "ir.actions.act_window_close"}
