from odoo import _, fields, models


class ThHelpdeskCategory(models.Model):
    _name = "th.helpdesk.category.ce"
    _description = "Danh mục hỗ trợ"
    _order = "name"

    name = fields.Char(string="Tên", required=True, translate=True)
    th_description = fields.Text(string="Mô tả")
    th_color = fields.Char(string="Màu sắc", default="#000000")
    th_support_area_id = fields.Many2one("th.support.area.ce", string="Khu vực hỗ trợ")
    th_categ_of_tthl = fields.Boolean(string="Đánh dấu là của trung tâm học liệu")
    th_topic_ids = fields.One2many("th.helpdesk.topic", "th_category_id", string="Chủ đề hỗ trợ")
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Nhóm hỗ trợ mặc định")
    th_sla_policy_id = fields.Many2one("th.helpdesk.sla.policy", string="SLA mặc định")
    active = fields.Boolean(default=True)
    th_company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company)
    th_ticket_count = fields.Integer(string="Phiếu hỗ trợ", compute="_compute_th_ticket_count")
    th_unassigned_ticket_count = fields.Integer(string="Phiếu hỗ trợ chưa phân công", compute="_compute_th_ticket_count")

    def _compute_th_ticket_count(self):
        Ticket = self.env["th.helpdesk.ticket"]
        for category in self:
            category.th_ticket_count = Ticket.search_count([("th_category_id", "=", category.id)])
            category.th_unassigned_ticket_count = Ticket.search_count([
                ("th_category_id", "=", category.id),
                ("th_user_id", "=", False),
                ("th_stage_closed", "=", False),
            ])

    def action_th_view_tickets(self):
        self.ensure_one()
        action = self.env.ref("th_helpdesk_ce.action_th_helpdesk_ticket").sudo().read()[0]
        action["display_name"] = self.name
        action["domain"] = [("th_category_id", "=", self.id)]
        action["context"] = {"default_th_category_id": self.id}
        return action

    def action_th_create_ticket(self):
        self.ensure_one()
        context = dict(self.env.context)
        context.update({
            "default_th_support_area_id": self.th_support_area_id.id,
            "default_th_category_id": self.id,
        })
        if self.th_team_id:
            context["default_th_team_id"] = self.th_team_id.id
        return {
            "name": _("Tạo phiếu hỗ trợ"),
            "type": "ir.actions.act_window",
            "res_model": "th.helpdesk.ticket",
            "view_mode": "form",
            "views": [(self.env.ref("th_helpdesk_ce.view_th_helpdesk_ticket_form").id, "form")],
            "target": "current",
            "context": context,
        }

    def write(self, vals):
        res = super().write(vals)
        if "th_company_id" in vals:
            for category in self:
                category.th_topic_ids.sudo().write({"th_company_id": category.th_company_id.id})
        return res
