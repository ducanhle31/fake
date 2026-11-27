import ast

from odoo import api, fields, models, _


class ThHelpdeskTeam(models.Model):
    _name = "th.helpdesk.team.ce"
    _description = "Nhóm hỗ trợ"
    _inherit = ["mail.thread", "mail.activity.mixin", "mail.alias.mixin"]
    _order = "name"

    name = fields.Char(string="Tên", required=True, tracking=True)
    th_description = fields.Text(string="Mô tả")

    th_user_id = fields.Many2one("res.users", string="Quản trị viên", tracking=True)

    th_member_ids = fields.Many2many(
        "res.users",
        "th_helpdesk_team_user_rel",
        "th_team_id",
        "th_user_id",
        string="Thành viên",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
    )

    th_auto_assignment = fields.Boolean(
        string="Giao tự động",
        default=False,
        tracking=True,
    )

    th_assign_method = fields.Selection(
        [
            ("balanced", "Mỗi người có số phiếu đang mở bằng nhau"),
            ("randomly", "Mỗi người được phân công số phiếu bằng nhau"),
        ],
        string="Phương thức phân công",
        default="randomly",
        required=True,
        help="Phiếu mới sẽ được tự động phân công cho các thành viên trong nhóm đang sẵn sàng, theo giờ làm việc và thời gian nghỉ của họ.",
    )
    th_last_assigned_user_id = fields.Many2one(
        "res.users",
        string="Người được phân công gần nhất",
        copy=False,
    )

    th_show_in_portal = fields.Boolean(
        string="Hiển thị trên Portal",
        default=True,
    )

    th_use_sla = fields.Boolean(
        string="Chính sách SLA",
        default=True,
        tracking=True,
    )

    th_resource_calendar_id = fields.Many2one(
        "resource.calendar",
        string="Lịch làm việc",
        default=lambda self: self.env.company.resource_calendar_id,
    )

    alias_id = fields.Many2one(
        "mail.alias",
        string="Email Alias",
        ondelete="restrict",
        required=True,
        help="Email để tạo phiếu hỗ trợ từ email đến. Email đến được tự động tạo thành phiếu.",
    )
    alias_enabled = fields.Boolean(
        string="Sử dụng Email Alias",
        compute="_compute_alias_enabled",
        readonly=False,
    )
    alias_value = fields.Char(string="Địa chỉ Email Alias", compute="_compute_alias_value")
    th_color = fields.Integer(string="Màu")
    th_company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        default=lambda self: self.env.company,
    )
    active = fields.Boolean(string="Active", default=True)

    th_ticket_count = fields.Integer(compute="_compute_th_ticket_counts", string="Phiếu")
    th_open_ticket_count = fields.Integer(compute="_compute_th_ticket_counts", string="Phiếu mở")
    th_unassigned_ticket_count = fields.Integer(compute="_compute_th_ticket_counts", string="Chưa phân công")
    th_overdue_ticket_count = fields.Integer(compute="_compute_th_ticket_counts", string="Quá hạn")

    th_ticket_type = fields.Selection(
        [
            ("external", "Phiếu hỗ trợ bên ngoài"),
            ("internal", "Phiếu hỗ trợ nội bộ"),
        ],
        string="Loại phiếu",
        default="internal",
    )

    @api.depends("th_member_ids", "th_user_id")
    def _compute_th_ticket_counts(self):
        Ticket = self.env["th.helpdesk.ticket"].sudo()
        for team in self:
            base_domain = [("th_team_id", "=", team.id)]

            team.th_ticket_count = Ticket.search_count(base_domain)
            team.th_open_ticket_count = Ticket.search_count(
                base_domain + [("th_stage_id.th_closed", "=", False)]
            )
            team.th_unassigned_ticket_count = Ticket.search_count(
                base_domain + [("th_user_id", "=", False)]
            )
            team.th_overdue_ticket_count = Ticket.search_count(
                base_domain + [("th_sla_expired", "=", True)]
            )

    def _get_assignable_users(self):
        self.ensure_one()
        users = self.th_member_ids
        return users.filtered(lambda user: user.active)

    def _determine_user_to_assign(self):
        self.ensure_one()

        users = self._get_assignable_users().sorted(key=lambda user: (user.name or "", user.id))
        if not self.th_auto_assignment or not users:
            return False

        if self.th_assign_method == "randomly":
            if self.th_last_assigned_user_id in users:
                last_index = users.ids.index(self.th_last_assigned_user_id.id)
                next_user = users[(last_index + 1) % len(users)]
            else:
                next_user = users[0]
            self.sudo().write({"th_last_assigned_user_id": next_user.id})
            return next_user

        Ticket = self.env["th.helpdesk.ticket"].sudo()

        def open_ticket_count(user):
            return Ticket.search_count([
                ("th_team_id", "=", self.id),
                ("th_user_id", "=", user.id),
                ("th_stage_id.th_closed", "=", False),
            ])

        return min(users, key=open_ticket_count)

    def _determine_stage(self):
        """Get a dict with the first stage to assign for each team."""
        Stage = self.env["th.helpdesk.stage"]
        result = dict.fromkeys(self.ids, Stage)
        fallback_stage = Stage.search([("th_is_new_stage", "=", True)], order="th_sequence, id", limit=1) or Stage.search([], order="th_sequence, id", limit=1)
        for team in self:
            stage = Stage.search([("th_team_ids", "in", team.id)], order="th_sequence, id", limit=1)
            result[team.id] = stage or fallback_stage
        return result

    def _alias_get_creation_values(self):
        values = super()._alias_get_creation_values()
        values["alias_model_id"] = self.env["ir.model"]._get("th.helpdesk.ticket").id
        if self.id:
            values["alias_defaults"] = ast.literal_eval(self.alias_defaults or "{}")
            values["alias_defaults"]["th_team_id"] = self.id
        return values

    @api.onchange("alias_enabled")
    def _onchange_alias_name(self):
        if not self.alias_enabled:
            self.alias_name = False

    def _compute_alias_enabled(self):
        for team in self:
            team.alias_enabled = bool(team.alias_domain and team.alias_id.alias_name)

    @api.depends("alias_name", "alias_domain")
    def _compute_alias_value(self):
        for team in self:
            if team.alias_name and team.alias_domain:
                team.alias_value = "%s@%s" % (team.alias_name, team.alias_domain)
            else:
                team.alias_value = ""

    def action_th_view_tickets(self):
        self.ensure_one()

        action = self.env.ref(
            "th_helpdesk.action_th_helpdesk_ticket",
            raise_if_not_found=False,
        )
        if not action:
            action = self.env.ref(
                "th_helpdesk_ce.action_th_helpdesk_ticket",
                raise_if_not_found=False,
            )

        if not action:
            return False

        result = action.sudo().read()[0]
        result["domain"] = [("th_team_id", "=", self.id)]
        result["context"] = {
            "default_th_team_id": self.id,
        }
        return result