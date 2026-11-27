import logging
from datetime import datetime, timedelta
import json

# pyrefly: ignore [missing-import]
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class ThHelpdeskTicket(models.Model):
    _name = "th.helpdesk.ticket"
    _description = "Phiếu hỗ trợ"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "th_priority desc, id desc"

    th_number = fields.Char(string="Số phiếu", default=lambda self: _("New"), copy=False, readonly=True, tracking=True)
    name = fields.Char(string="Tiêu đề", required=True, tracking=True)
    th_description = fields.Html(string="Mô tả")
    th_color = fields.Char(string="Màu sắc", default="#000000")
    th_stage_id = fields.Many2one(
        "th.helpdesk.stage",
        string="Giai đoạn",
        default=lambda self: self._default_th_stage_id(),
        tracking=True,
        group_expand="_read_group_th_stage_ids",
    )
    th_stage_closed = fields.Boolean(related="th_stage_id.th_closed", store=True, string="Đã đóng")
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Nhóm hỗ trợ", tracking=True)
    th_user_id = fields.Many2one("res.users", string="Phân công cho", tracking=True)

    th_partner_id = fields.Many2one("res.partner", string="Khách hàng", tracking=True, default=lambda self: self.env.user.partner_id)
    th_partner_name = fields.Char(string="Tên khách hàng")
    th_partner_email = fields.Char(string="Email")
    th_partner_phone = fields.Char(string="Điện thoại")

    th_category_id = fields.Many2one(
        "th.helpdesk.category.ce", 
        string="Danh mục trợ giúp", 
        tracking=True, 
        domain="[('th_support_area_id', '=?', th_support_area_id)]" )
    th_topic_id = fields.Many2one(
        "th.helpdesk.topic",
        string="Chủ đề hỗ trợ",
        tracking=True,
        domain="[('th_category_characteristic_id', '=?', th_category_characteristic_id)]",
    )
    th_provider_unit_id = fields.Many2one("th.helpdesk.provider.unit", string="Phòng ban chức năng", tracking=True)
    th_ticket_type = fields.Selection(
        [("external", "Phiếu hỗ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")],
        string="Loại phiếu hỗ trợ",
        default="internal",
        tracking=True,
    )
    th_priority = fields.Selection(
        [("0", "Low"), ("1", "Normal"), ("2", "High"), ("3", "Urgent")],
        string="Độ ưu tiên",
        default="0",
        tracking=True,
    )
    th_company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company, tracking=True)
    active = fields.Boolean(default=True)

    th_actions = fields.Html(string="Phương án")
    th_suggestion = fields.Html(string="Những sửa đổi")
    th_class = fields.Char(string="Lớp học")
    th_course = fields.Char(string="Khóa học")
    th_attachment_ids = fields.Many2many(
        "ir.attachment",
        "th_helpdesk_ticket_attachment_rel",
        "th_ticket_id",
        "th_attachment_id",
        string="Tệp đính kèm",
    )
    th_is_help_web = fields.Boolean(string="Phiếu hỗ trợ website", default=False)

    th_assigned_date = fields.Datetime(string="Ngày phân công", readonly=True, tracking=True)
    th_last_stage_update = fields.Datetime(string="Ngày đổi giai đoạn", readonly=True, tracking=True)
    th_closed_date = fields.Datetime(string="Ngày đóng", readonly=True, tracking=True)
    th_in_progress_date = fields.Datetime(string="Ngày bắt đầu xử lý", tracking=True)
    th_solved_date = fields.Datetime(string="Ngày xử lý", tracking=True)
    th_in_progress_hours = fields.Integer(string="Thời gian xử lý (giờ)", compute="_compute_th_in_progress_hours", store=True)

    th_sla_policy_id = fields.Many2one("th.helpdesk.sla.policy", string="SLA chính", readonly=True, tracking=True)
    th_sla_deadline_ids = fields.Many2many(
        "th.helpdesk.sla.policy",
        "th_helpdesk_ticket_sla_policy_rel",
        "th_ticket_id",
        "th_sla_policy_id",
        string="SLA Deadline",
    )
    th_sla_deadline = fields.Datetime(string="Deadline dự kiến", compute="_compute_th_sla_deadline", store=True)
    th_sla_expired = fields.Boolean(string="SLA quá hạn", default=False, readonly=True, tracking=True)
    th_sla_status = fields.Selection(
        [("none", "No SLA"), ("running", "Running"), ("ok", "On Time"), ("failed", "Failed")],
        default="none",
        string="Trạng thái SLA",
        tracking=True,
    )
    th_deadline_user = fields.Datetime(string="Deadline đề xuất", tracking=True)
    th_deadline_assignees = fields.Datetime(string="Deadline người xử lý", tracking=True)
    th_is_deadline_user = fields.Boolean(compute="_compute_th_deadline_access", string="Deadline User")
    th_is_deadline_assignees = fields.Boolean(compute="_compute_th_deadline_access", string="Deadline Assignee")
    th_is_overdue = fields.Boolean(string="Là phiếu quá hạn", compute="_compute_th_overdue_flags", store=True)

    th_check_groups = fields.Boolean(string="Groups", compute="_compute_th_check_groups")
    th_check_user_assign_to = fields.Boolean(compute="_compute_th_check_user_assign_to", string="Là người phụ trách hiện tại")
    th_is_ticket_seeker = fields.Boolean(compute="_compute_th_is_ticket_seeker")
    th_is_done_ticket = fields.Boolean(string="Là phiếu đã xử lý", related="th_stage_id.th_is_done_stage", store=True)
    th_is_new_ticket = fields.Boolean(string="Là phiếu mới", related="th_stage_id.th_is_new_stage", store=True)
    th_ticket_stage = fields.Selection(string="Giai đoạn phiếu", related="th_stage_id.th_ticket_stage", store=True)
    th_error_level = fields.Char('Mức độ lỗi truyền thông')
    th_penalty_level = fields.Char('Mức phạt thu hồi')

    th_transfer_ids = fields.One2many(
        "th.helpdesk.transfer",
        "th_ticket_id",
        string="Đã chuyển nhượng",
        domain=[("th_transfer", "=", False)],
    )
    th_escalate_ids = fields.One2many(
        "th.helpdesk.transfer",
        "th_ticket_id",
        string="Escalate",
        domain=[("th_transfer", "=", True)],
    )
    th_rating_ids = fields.One2many("th.helpdesk.rating", "th_ticket_id", string="Đánh giá")
    th_ticket_rating = fields.Selection(
        [("1", "Xuất sắc"), ("2", "Rất tốt"), ("3", "Khá tốt"), ("4", "Tạm hài lòng"), ("5", "Không hài lòng")],
        compute="_compute_th_ticket_rating",
        store=True,
        string="Mức độ hài lòng",
    )
    th_transfer_count = fields.Integer(compute="_compute_th_counts")
    th_rating_count = fields.Integer(compute="_compute_th_counts")
    th_partner_ticket_count = fields.Integer(
        string="Số phiếu của khách hàng",
        compute="_compute_th_smart_button_counts",
    )

    th_partner_open_ticket_count = fields.Integer(
        string="Số phiếu mở của khách hàng",
        compute="_compute_th_smart_button_counts",
    )
    th_category_characteristic_id = fields.Many2one(comodel_name="th.category.characteristic.ce",
                                                    string="Đặc điểm danh mục",
                                                    tracking=True,
                                                    domain="[('th_category_id', '=?', th_category_id)]")
    th_support_area_id = fields.Many2one(comodel_name="th.support.area.ce",
                                         tracking=True,
                                         string="Khu vực hỗ trợ")
    th_user_id_domain = fields.Char(compute="_compute_assigned_user")         
    th_topic_id_domain = fields.Char(compute="_compute_th_topic_id_domain")
    th_is_user_ticket = fields.Boolean(default=False, compute="_compute_th_is_user_ticket")

    th_categ_of_tthl = fields.Boolean(string="Đánh dấu là của trung tâm học liệu", related="th_category_id.th_categ_of_tthl", store=True)
    
    th_user_production_id = fields.Many2one("res.users", string="Phụ trách sản xuất")

    th_check_helpdesk_normal_user = fields.Boolean(string="Check nhóm quyền nhân viên Helpdesk", compute="_compute_th_check_helpdesk_normal_user")

    def _compute_th_check_helpdesk_normal_user(self):
        for rec in self:
            rec.th_check_helpdesk_normal_user = self.env.user.has_group('th_helpdesk_ce.th_helpdesk_group_employee')
            if self.env.user.has_group('th_helpdesk_ce.th_helpdesk_group_manager'):
                rec.th_check_helpdesk_normal_user = False



    @api.model
    def _default_th_stage_id(self):
        return self.env["th.helpdesk.stage"].search([("th_is_new_stage", "=", True)], limit=1) or self.env["th.helpdesk.stage"].search([], limit=1)

    @api.model
    def _read_group_th_stage_ids(self, stages, domain, order):
        return stages.search([], order="th_sequence, id")

    @api.depends("th_transfer_ids", "th_escalate_ids", "th_rating_ids")
    def _compute_th_counts(self):
        Transfer = self.env["th.helpdesk.transfer"]
        Rating = self.env["th.helpdesk.rating"]
        transfer_data = Transfer.read_group([("th_ticket_id", "in", self.ids)], ["th_ticket_id"], ["th_ticket_id"])
        rating_data = Rating.read_group([("th_ticket_id", "in", self.ids)], ["th_ticket_id"], ["th_ticket_id"])
        transfer_map = {row["th_ticket_id"][0]: row["th_ticket_id_count"] for row in transfer_data if row.get("th_ticket_id")}
        rating_map = {row["th_ticket_id"][0]: row["th_ticket_id_count"] for row in rating_data if row.get("th_ticket_id")}
        for ticket in self:
            ticket.th_transfer_count = transfer_map.get(ticket.id, 0)
            ticket.th_rating_count = rating_map.get(ticket.id, 0)

    @api.depends("th_rating_ids.th_rating")
    def _compute_th_ticket_rating(self):
        for ticket in self:
            rating = ticket.th_rating_ids.sorted("th_rated_date", reverse=True)[:1]
            ticket.th_ticket_rating = rating.th_rating if rating else False

    @api.depends("th_in_progress_date", "th_solved_date")
    def _compute_th_in_progress_hours(self):
        for ticket in self:
            hours = 0
            if ticket.th_solved_date and ticket.th_in_progress_date:
                delta = ticket.th_solved_date - ticket.th_in_progress_date
                hours = int(delta.total_seconds() / 3600.0)
                days = (ticket.th_solved_date.date() - ticket.th_in_progress_date.date()).days + 1
                weekend_hours = 0
                for i in range(max(days, 0)):
                    day = ticket.th_in_progress_date.date() + timedelta(days=i)
                    if day.weekday() == 6:
                        weekend_hours += 8
                    elif day.weekday() == 5:
                        weekend_hours += 4
                hours = max(hours - weekend_hours, 0)
            ticket.th_in_progress_hours = hours

    @api.depends("th_sla_deadline_ids", "create_date")
    def _compute_th_sla_deadline(self):
        for ticket in self:
            deadline = False
            policies = ticket.th_sla_deadline_ids
            if policies:
                computed = [policy._compute_deadline(ticket.create_date or fields.Datetime.now()) for policy in policies]
                computed = [value for value in computed if value]
                deadline = min(computed) if computed else False
            ticket.th_sla_deadline = deadline

    @api.depends("th_deadline_user", "th_deadline_assignees", "th_sla_deadline", "th_sla_expired", "th_stage_closed")
    def _compute_th_overdue_flags(self):
        now = fields.Datetime.now()
        for ticket in self:
            open_ticket = not ticket.th_stage_closed
            ticket.th_is_overdue = bool(open_ticket and (
                ticket.th_sla_expired
                or (ticket.th_deadline_user and ticket.th_deadline_user < now)
                or (ticket.th_deadline_assignees and ticket.th_deadline_assignees < now)
                or (ticket.th_sla_deadline and ticket.th_sla_deadline < now)
            ))

    def _compute_th_deadline_access(self):
        is_manager = self.env.user.has_group("th_helpdesk_ce.th_helpdesk_group_manager")
        is_support_user = self.env.user.has_group("th_helpdesk_ce.th_helpdesk_group_team_member")
        user = self.env.user
        for ticket in self:
            ticket.th_is_deadline_user = bool(is_manager or ticket.th_partner_id == user.partner_id)
            is_team_user = ticket.th_team_id and (
                ticket.th_team_id.th_user_id == user
                or user in ticket.th_team_id.th_member_ids
            )
            ticket.th_is_deadline_assignees = bool(
                is_manager
                or ticket.th_user_id == user
                or (is_support_user and is_team_user)
            )

    def _compute_th_check_groups(self):
        is_user = self.env.user.has_group("th_helpdesk_ce.th_helpdesk_group_employee") or self.env.user.has_group("th_helpdesk_ce.th_helpdesk_group_manager")
        for ticket in self:
            ticket.th_check_groups = bool(is_user)

    def _compute_th_check_user_assign_to(self):
        for ticket in self:
            ticket.th_check_user_assign_to = bool(ticket.th_user_id and ticket.th_user_id == self.env.user)

    def _compute_th_is_ticket_seeker(self):
        partner = self.env.user.partner_id
        for ticket in self:
            ticket.th_is_ticket_seeker = bool(ticket.th_partner_id and ticket.th_partner_id == partner)

    @api.depends(
        "th_team_id",
        "th_team_id.th_member_ids",
        "th_team_id.th_user_id",
    )
            
    @api.onchange("th_partner_id")
    def _onchange_th_partner_id(self):
        for ticket in self:
            if ticket.th_partner_id:
                ticket.th_partner_name = ticket.th_partner_id.name
                ticket.th_partner_email = ticket.th_partner_id.email
                ticket.th_partner_phone = ticket.th_partner_id.phone or ticket.th_partner_id.mobile

    @api.onchange("th_category_id", "th_category_characteristic_id")
    def _onchange_th_category_id(self):
        for ticket in self:
            if ticket.th_category_id:
                if ticket.th_category_id.th_team_id:
                    ticket.th_team_id = ticket.th_category_id.th_team_id
                if (
                    ticket.th_topic_id
                    and ticket.th_category_characteristic_id
                    and ticket.th_topic_id.th_category_characteristic_id != ticket.th_category_characteristic_id
                ):
                    ticket.th_topic_id = False
            else:
                ticket.th_topic_id = False

    @api.onchange("th_topic_id", "th_provider_unit_id")
    def _onchange_th_topic_id(self):
        for ticket in self:
            topic = ticket.th_topic_id
            if not topic:
                continue
            if topic.th_category_characteristic_id:
                ticket.th_category_characteristic_id = topic.th_category_characteristic_id
            ticket.th_category_id = topic.th_category_id or topic.th_category_characteristic_id.th_category_id
            if not ticket.th_ticket_type and topic.th_ticket_type:
                ticket.th_ticket_type = topic.th_ticket_type
            if topic.th_team_id:
                ticket.th_team_id = topic.th_team_id
            if topic.th_provider_unit_id:
                ticket.th_provider_unit_id = topic.th_provider_unit_id
            if topic.th_user_id:
                ticket.th_user_id = topic.th_user_id
            if ticket.th_team_id and not ticket.th_team_id.th_member_ids:
                raise ValidationError(_('Chủ đề hỗ trợ "%s" hiện tại chưa có người phụ trách!') % topic.name)

    @api.onchange("th_team_id")
    def _onchange_th_team_id(self):
        for ticket in self:
            ticket.th_user_id = False
            if ticket.th_team_id and ticket.th_team_id.th_auto_assignment:
                ticket.th_user_id = ticket.th_team_id._determine_user_to_assign()

    @api.onchange("th_team_id")
    def _onchange_th_team_id_check_user(self):
        for ticket in self:
            if ticket.th_team_id and not ticket.th_team_id.th_member_ids:
                raise ValidationError(_('Đội hỗ trợ "%s" hiện tại chưa có người phụ trách!') % ticket.th_team_id.name)

    def _sync_th_partner_values(self):
        for ticket in self:
            if ticket.th_partner_id:
                vals = {}
                if not ticket.th_partner_name:
                    vals["th_partner_name"] = ticket.th_partner_id.name
                if not ticket.th_partner_email:
                    vals["th_partner_email"] = ticket.th_partner_id.email
                if not ticket.th_partner_phone:
                    vals["th_partner_phone"] = ticket.th_partner_id.phone or ticket.th_partner_id.mobile
                if vals:
                    ticket.with_context(th_skip_sync=True).write(vals)

    def _get_assignable_users(self):
        self.ensure_one()
        if self.th_team_id:
            return self.th_team_id._get_assignable_users()
        return self.env["res.users"]

    def _auto_assign_if_needed(self):
        for ticket in self.filtered(lambda t: not t.th_user_id):
            user = False
            if ticket.th_topic_id and ticket.th_topic_id.th_user_id:
                user = ticket.th_topic_id.th_user_id
            elif ticket.th_team_id and ticket.th_team_id.th_auto_assignment:
                user = ticket.th_team_id._determine_user_to_assign()
            if user:
                ticket.with_context(skip_auto_assign=True).write({"th_user_id": user.id})
                ticket.message_post(body=_("Ticket was assigned to %s") % user.display_name)

    def _send_assignment_notification(self, tickets):
        """Gửi mail thông báo phân công cho người được phân công xử lý phiếu."""
        template = self.env.ref(
            "th_helpdesk_ce.mail_template_th_helpdesk_ticket_assigned",
            raise_if_not_found=False,
        )
        if not template:
            return
        for ticket in tickets.filtered(lambda t: t.th_user_id and t.th_user_id.partner_id.email):
            template.send_mail(ticket.id, force_send=False)

    @api.model_create_multi
    def create(self, vals_list):
        now = fields.Datetime.now()
        for vals in vals_list:
            if not vals.get("th_ticket_type"):
                vals["th_ticket_type"] = "internal"
            if not vals.get("th_number") or vals.get("th_number") in ("New", _("New")):
                vals["th_number"] = self.env["ir.sequence"].next_by_code("th.helpdesk.ticket") or _("New")
            if vals.get("th_user_id") and not vals.get("th_assigned_date"):
                vals["th_assigned_date"] = now
            vals.setdefault("th_last_stage_update", now)
            stage_id = vals.get("th_stage_id")
            if stage_id and self.env["th.helpdesk.stage"].browse(stage_id).th_closed:
                vals["th_closed_date"] = now
            if vals.get("th_team_id") and not vals.get("th_stage_id"):
                stage = self.env["th.helpdesk.team.ce"].browse(vals["th_team_id"])._determine_stage().get(vals["th_team_id"])
                if stage:
                    vals["th_stage_id"] = stage.id
        tickets = super().create(vals_list)
        tickets._sync_th_partner_values()
        if not self.env.context.get("skip_auto_assign"):
            tickets._auto_assign_if_needed()
        tickets._apply_th_sla_policy()
        for ticket in tickets:
            for attachment in ticket.th_attachment_ids:
                if not attachment.res_model or attachment.res_model == "th.helpdesk.ticket":
                    attachment.write({"res_model": "th.helpdesk.ticket", "res_id": ticket.id})
        # Gửi mail thông báo phân công nếu ticket được tạo kèm người xử lý
        self._send_assignment_notification(tickets)
        return tickets

    def write(self, vals):
        now = fields.Datetime.now()
        if "th_stage_id" in vals:
            stage = self.env["th.helpdesk.stage"].browse(vals["th_stage_id"])
            vals["th_last_stage_update"] = now
            if stage.th_closed:
                vals.setdefault("th_closed_date", now)
                vals.setdefault("th_sla_status", "failed" if any(t.th_sla_expired for t in self) else "ok")
            if stage.th_ticket_stage == "in_progress":
                vals.setdefault("th_in_progress_date", now)
            if stage.th_ticket_stage in ("solved", "close"):
                vals.setdefault("th_solved_date", now)
        if "th_user_id" in vals:
            vals.setdefault("th_assigned_date", now if vals.get("th_user_id") else False)
        res = super().write(vals)
        if not self.env.context.get("th_skip_sync"):
            self._sync_th_partner_values()
        if any(key in vals for key in ["th_team_id", "th_category_id", "th_topic_id", "th_ticket_type"]):
            self._apply_th_sla_policy()
        if "th_user_id" in vals and vals.get("th_user_id"):
            user = self.env["res.users"].browse(vals["th_user_id"])
            for ticket in self:
                ticket.message_subscribe(partner_ids=user.partner_id.ids)
                ticket.message_post(body=_("Ticket was assigned to %s") % user.display_name)
            # Gửi mail thông báo phân công đến người được phân công
            template = self.env.ref(
                "th_helpdesk_ce.mail_template_th_helpdesk_ticket_assigned",
                raise_if_not_found=False,
            )
            if template and user.partner_id.email:
                for ticket in self:
                    template.send_mail(ticket.id, force_send=False)
        if "th_stage_id" in vals:
            for ticket in self:
                template = ticket.th_stage_id.th_mail_template_id
                if template:
                    template.send_mail(ticket.id, force_send=False)
        return res

    def _sla_policy_matches(self, policy):
        self.ensure_one()
        if "th_team_ids" in policy._fields:
            if policy.th_team_ids and self.th_team_id not in policy.th_team_ids:
                return False
        elif "th_team_id" in policy._fields:
            if policy.th_team_id and policy.th_team_id != self.th_team_id:
                return False
        if "th_support_area_id" in policy._fields and policy.th_support_area_id and policy.th_support_area_id != self.th_support_area_id:
            return False
        if (
            "th_category_characteristic_id" in policy._fields
            and policy.th_category_characteristic_id
            and policy.th_category_characteristic_id != self.th_category_characteristic_id
        ):
            return False
        if policy.th_category_ids and self.th_category_id not in policy.th_category_ids:
            return False
        if policy.th_topic_ids and self.th_topic_id not in policy.th_topic_ids:
            return False
        if policy.th_ticket_type and policy.th_ticket_type != self.th_ticket_type:
            return False
        extra_domain = policy._get_extra_domain()
        if extra_domain and not self.search_count([("id", "=", self.id)] + extra_domain):
            return False
        return True

    def _apply_th_sla_policy(self):
        Policy = self.env["th.helpdesk.sla.policy"].sudo()
        for ticket in self:
            policies = Policy.search([("active", "=", True)]).filtered(lambda p: ticket._sla_policy_matches(p))
            if ticket.th_category_id.th_sla_policy_id:
                policies |= ticket.th_category_id.th_sla_policy_id
            vals = {"th_sla_deadline_ids": [(6, 0, policies.ids)]}
            vals["th_sla_policy_id"] = policies[:1].id if policies else False
            vals["th_sla_status"] = "running" if policies and not ticket.th_stage_closed else ("ok" if ticket.th_stage_closed else "none")
            ticket.with_context(th_skip_sync=True).write(vals)

    def _cron_check_sla_overdue(self):
        now = fields.Datetime.now()
        tickets = self.search([
            ("th_stage_closed", "=", False),
            "|", "|",
            ("th_sla_deadline", "<", now),
            ("th_deadline_assignees", "<", now),
            ("th_deadline_user", "<", now),
        ])
        for ticket in tickets:
            if not ticket.th_sla_expired:
                ticket.write({"th_sla_expired": True, "th_sla_status": "failed"})
                ticket.message_post(body=_("Phiếu hỗ trợ đã quá hạn SLA."))
            ticket._th_escalate_overdue_ticket()

    def _th_escalate_overdue_ticket(self):
        for ticket in self:
            if not ticket.th_user_id:
                continue
            target_user = False
            if ticket.th_team_id and ticket.th_team_id.th_user_id and ticket.th_team_id.th_user_id != ticket.th_user_id:
                target_user = ticket.th_team_id.th_user_id
            if target_user:
                existing = self.env["th.helpdesk.transfer"].search([
                    ("th_ticket_id", "=", ticket.id),
                    ("th_transfer", "=", True),
                    ("th_transfer_to_id", "=", target_user.id),
                    ("th_reason", "=", _("Phiếu hỗ trợ đã quá hạn SLA")),
                ], limit=1)
                if not existing:
                    self.env["th.helpdesk.transfer"].create({
                        "th_ticket_id": ticket.id,
                        "th_transfer": True,
                        "th_transferor_user_id": self.env.user.id,
                        "th_original_assignee_id": ticket.th_user_id.id,
                        "th_transfer_to_id": target_user.id,
                        "th_team_id": ticket.th_team_id.id,
                        "th_reason": _("Phiếu hỗ trợ đã quá hạn SLA"),
                    })
                    ticket.write({"th_user_id": target_user.id})

    def action_th_assign_to_me(self):
        self.write({"th_user_id": self.env.user.id})
        return True

    def action_th_open_transfer_wizard(self):
        self.ensure_one()
        return {
            "name": _("Transfer reason"),
            "view_mode": "form",
            "res_model": "th.helpdesk.transfer.wizard",
            "type": "ir.actions.act_window",
            "target": "new",
            "context": {
                "wizard": 1,
                "default_th_ticket_id": self.id,
                "default_th_ticket_type": self.th_ticket_type,
                "default_th_support_area_id": self.th_support_area_id.id,
                "default_th_category_id": self.th_category_id.id,
                "default_th_category_characteristic_id": self.th_category_characteristic_id.id,
                "default_th_topic_id": self.th_topic_id.id,
                "default_th_team_id": self.th_team_id.id,
                "default_th_transfer_to_id": self.th_user_id.id,
                "default_th_user_groups": self.user_has_groups("th_helpdesk_ce.th_helpdesk_group_manager") or (
                    self.th_team_id and self.th_team_id.th_user_id == self.env.user
                    and self.user_has_groups("th_helpdesk_ce.th_helpdesk_group_care_team")
                ),
            },
        }

    def action_th_open_rating_wizard(self):
        self.ensure_one()
        if self.th_ticket_stage != "test":
            raise UserError(_("Chỉ được đánh giá phiếu ở giai đoạn nghiệm thu."))
        rating = self.env["th.helpdesk.rating"].search([("th_ticket_id", "=", self.id)], limit=1)
        return {
            "name": _("Bạn có hài lòng với phiếu hỗ trợ này không?"),
            "view_mode": "form",
            "res_model": "th.helpdesk.rating.wizard",
            "type": "ir.actions.act_window",
            "target": "new",
            "context": {
                "default_th_ticket_id": self.id,
                "default_th_rating_id": rating.id if rating else False,
            },
        }

    def action_th_open_close_wizard(self):
        self.ensure_one()
        return {
            "name": _("Đóng ticket"),
            "view_mode": "form",
            "res_model": "th.helpdesk.close.wizard",
            "type": "ir.actions.act_window",
            "target": "new",
            "context": {"default_th_ticket_id": self.id},
        }

    def action_th_view_transfers(self):
        self.ensure_one()
        return {
            "name": _("Transfers"),
            "type": "ir.actions.act_window",
            "res_model": "th.helpdesk.transfer",
            "view_mode": "tree,form",
            "domain": [("th_ticket_id", "=", self.id)],
            "context": {"default_th_ticket_id": self.id},
        }

    def action_th_view_ratings(self):
        self.ensure_one()
        rating = self.env["th.helpdesk.rating"].search([("th_ticket_id", "=", self.id)], limit=1)
        readonly_view = self.env.ref("th_helpdesk_ce.view_th_helpdesk_rating_readonly_form", raise_if_not_found=False)
        if rating:
            return {
                "name": _("Phiếu đánh giá"),
                "type": "ir.actions.act_window",
                "res_model": "th.helpdesk.rating",
                "view_mode": "form",
                "views": [(readonly_view.id, "form")] if readonly_view else [(False, "form")],
                "res_id": rating.id,
                "target": "new",
                "context": {"default_th_ticket_id": self.id},
            }
        return {
            "name": _("Phiếu đánh giá"),
            "type": "ir.actions.act_window",
            "res_model": "th.helpdesk.rating",
            "view_mode": "tree,form",
            "views": [(False, "tree"), (readonly_view.id, "form")] if readonly_view else [(False, "tree"), (False, "form")],
            "domain": [("th_ticket_id", "=", self.id)],
            "context": {"default_th_ticket_id": self.id},
        }

    def action_th_return_to_original_assignee(self):
        for ticket in self:
            latest = self.env["th.helpdesk.transfer"].search([
                ("th_ticket_id", "=", ticket.id),
                ("th_transfer", "=", True),
                ("th_original_assignee_id", "!=", False),
            ], order="create_date desc", limit=1)
            if latest.th_original_assignee_id:
                self.env["th.helpdesk.transfer"].create({
                    "th_reason": _("Chuyển giao về người phân công ban đầu"),
                    "th_ticket_id": ticket.id,
                    "th_transfer": False,
                    "th_transfer_to_id": latest.th_original_assignee_id.id,
                    "th_original_assignee_id": ticket.th_user_id.id,
                    "th_team_id": ticket.th_team_id.id,
                })
                ticket.write({"th_user_id": latest.th_original_assignee_id.id, "th_sla_expired": False})
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": _("Thành công"), "message": _('Đã trả %s phiếu về người phân công ban đầu') % len(self), "type": "success", "sticky": False},
        }

    def th_update_description(self):
        for ticket in self.filtered("th_description"):
            custom = Markup(
                "Tên: %s<br/>Email: %s<br/>Số điện thoại: %s<br/>Chủ đề hỗ trợ: %s<br/>" % (
                    ticket.th_partner_name or "",
                    ticket.th_partner_email or "",
                    ticket.th_partner_phone or "",
                    ticket.th_topic_id.name or "",
                )
            )
            ticket.with_context(th_skip_sync=True).write({"th_description": (ticket.th_description or "") + custom})

    @api.model
    def message_new(self, msg_dict, custom_values=None):
        values = dict(custom_values or {})
        subject = msg_dict.get("subject") or _("No Subject")
        email_from = msg_dict.get("from")
        partner = self.env["res.partner"].search([("email", "=", email_from)], limit=1) if email_from else False
        values.update({
            "name": subject,
            "th_description": msg_dict.get("body") or subject,
            "th_partner_id": partner.id if partner else False,
            "th_partner_email": email_from,
        })
        return super().message_new(msg_dict, custom_values=values)

    def message_update(self, msg_dict, update_vals=None):
        res = super().message_update(msg_dict, update_vals=update_vals)
        body = msg_dict.get("body")
        if body:
            self.message_post(body=body)
        return res

    @api.depends("th_partner_id", "th_stage_id", "th_user_id")
    def _compute_th_smart_button_counts(self):
        Ticket = self.env["th.helpdesk.ticket"].sudo()
        # Task = self.env["project.task"].sudo()

        for ticket in self:
            ticket.th_partner_ticket_count = 0
            ticket.th_partner_open_ticket_count = 0
            # ticket.th_task_count = 0

            if ticket.th_partner_id:
                partner_domain = [("th_partner_id", "=", ticket.th_partner_id.id)]

                ticket.th_partner_ticket_count = Ticket.search_count(partner_domain)
                ticket.th_partner_open_ticket_count = Ticket.search_count(
                    partner_domain + [("th_stage_closed", "=", False)]
                )
            
    def action_th_view_partner_tickets(self):
        self.ensure_one()

        domain = []
        context = {}

        if self.th_partner_id:
            domain = [("th_partner_id", "=", self.th_partner_id.id)]
            context["default_th_partner_id"] = self.th_partner_id.id

        return {
            "type": "ir.actions.act_window",
            "name": _("Phiếu"),
            "res_model": "th.helpdesk.ticket",
            "view_mode": "tree,kanban,form,pivot,graph,activity",
            "domain": domain,
            "context": context,
        }
    
    @api.depends('th_team_id', 'th_team_id.th_member_ids')
    def _compute_assigned_user(self):
        for rec in self:
            users = rec._get_assignable_users() if rec.th_team_id else self.env["res.users"]
            domain = [("id", "in", users.ids)] if users else [("id", "=", False)]
            rec.th_user_id_domain = json.dumps(domain)

    @api.depends("th_ticket_type", "th_category_characteristic_id", "th_provider_unit_id", "th_provider_unit_id.th_helpdesk_team")
    def _compute_th_topic_id_domain(self):
        for ticket in self:
            domain = []
            if ticket.th_category_characteristic_id:
                domain.append(("th_category_characteristic_id", "=", ticket.th_category_characteristic_id.id))
            if ticket.th_ticket_type:
                domain.append("|")
                domain.append(("th_ticket_type", "=", False))
                domain.append(("th_ticket_type", "=", ticket.th_ticket_type))
            if ticket.th_ticket_type == "external" and ticket.th_provider_unit_id and ticket.th_provider_unit_id.th_helpdesk_team:
                domain.append(("th_team_id", "=", ticket.th_provider_unit_id.th_helpdesk_team.id))
            ticket.th_topic_id_domain = json.dumps(domain)

    @api.depends('create_uid')
    def _compute_th_is_user_ticket(self):
        for rec in self:
            is_team_manager = self.user_has_groups('th_helpdesk_ce.th_helpdesk_group_care_team')
            is_creator = rec.create_uid and rec.create_uid == self.env.user
            rec.th_is_user_ticket =  is_team_manager or is_creator
            
    def th_action_convert_to_task(self):
        return {
            'name': 'Chuyển thành nhiệm vụ IT',
            'view_mode': 'form',
            'res_model': 'helpdesk.ticket.convert.wizard',
            'views': [(self.env.ref('th_project_helpdesk.th_helpdesk_ticket_convert_to_task_wizard_view_form').id, 'form')],
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {**self.env.context, 'to_convert': self.ids},
        }
