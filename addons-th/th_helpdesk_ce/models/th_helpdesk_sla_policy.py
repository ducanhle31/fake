import ast
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ThHelpdeskSlaPolicy(models.Model):
    _name = "th.helpdesk.sla.policy"
    _description = "Chính sách SLA phiếu hỗ trợ"
    _order = "name"

    name = fields.Char(string="Tên", required=True, index=True, translate=True)
    th_team_id = fields.Many2one('th.helpdesk.team.ce',string="Nhóm hỗ trợ")
    th_support_area_id = fields.Many2one("th.support.area.ce", string="Khu vực hỗ trợ")
    th_category_characteristic_id = fields.Many2one(
        "th.category.characteristic.ce",
        string="Đặc điểm danh mục",
    )
    th_category_ids = fields.Many2many(
        "th.helpdesk.category.ce",
        "th_helpdesk_sla_category_rel",
        "th_sla_id",
        "th_category_id",
        string="Danh mục hỗ trợ",
    )
    th_topic_ids = fields.Many2many(
        "th.helpdesk.topic",
        "th_helpdesk_sla_topic_rel",
        "th_sla_id",
        "th_topic_id",
        string="Chủ đề hỗ trợ",
    )
    th_ticket_type = fields.Selection(
        [("external", "Phiếu hỗ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")],
        string="Loại phiếu hỗ trợ",
    )
    th_stage_ids = fields.Many2many(
        "th.helpdesk.stage",
        "th_helpdesk_sla_stage_rel",
        "th_sla_id",
        "th_stage_id",
        string="Áp dụng đến giai đoạn",
    )
    th_days = fields.Integer(string="Ngày", default=0)
    th_hours = fields.Float(string="Giờ", default=0.0)
    th_resource_calendar_id = fields.Many2one("resource.calendar", string="Lịch làm việc")
    th_domain = fields.Char(string="Domain bổ sung")
    th_description = fields.Html(string="Mô tả")
    th_company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company)
    active = fields.Boolean(default=True)

    @api.onchange("th_support_area_id")
    def _onchange_th_support_area_id(self):
        for policy in self:
            if policy.th_support_area_id:
                policy.th_category_ids = policy.th_category_ids.filtered(
                    lambda category: category.th_support_area_id == policy.th_support_area_id
                )
            policy.th_topic_ids = False

    @api.onchange("th_category_ids", "th_category_characteristic_id")
    def _onchange_th_category_id(self):
        for policy in self:
            if policy.th_category_ids and len(policy.th_category_ids) == 1:
                category = policy.th_category_ids[:1]
                policy.th_support_area_id = category.th_support_area_id
                if category.th_team_id:
                    policy.th_team_id = category.th_team_id
            if policy.th_category_characteristic_id:
                policy.th_topic_ids = policy.th_topic_ids.filtered(
                    lambda topic: topic.th_category_characteristic_id == policy.th_category_characteristic_id
                )

    @api.onchange("th_topic_ids")
    def _onchange_th_topic_id(self):
        for policy in self:
            if not policy.th_topic_ids:
                continue
            topic = policy.th_topic_ids[:1]
            if topic.th_category_characteristic_id:
                policy.th_category_characteristic_id = topic.th_category_characteristic_id
            category = topic.th_category_id or topic.th_category_characteristic_id.th_category_id
            if category:
                policy.th_category_ids |= category
                policy.th_support_area_id = category.th_support_area_id
            if topic.th_team_id:
                policy.th_team_id = topic.th_team_id

    def _get_extra_domain(self):
        self.ensure_one()
        if not self.th_domain:
            return []
        try:
            domain = ast.literal_eval(self.th_domain)
        except Exception as exc:
            raise UserError(_("Domain SLA không hợp lệ: %s") % exc) from exc
        return domain if isinstance(domain, list) else []

    def _compute_deadline(self, start_dt):
        self.ensure_one()
        if not start_dt:
            start_dt = fields.Datetime.now()
        hours = self.th_days * 24.0 + self.th_hours
        calendar = self.th_resource_calendar_id
        if calendar and hours:
            try:
                return calendar.plan_hours(hours, start_dt, compute_leaves=True)
            except Exception:
                pass
        return start_dt + timedelta(days=self.th_days, hours=self.th_hours)
