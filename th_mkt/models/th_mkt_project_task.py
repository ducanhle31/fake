from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class MktProjectTask(models.Model):
    _name = "th.mkt.project.task"
    _description = "Mkt project task"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên nhiệm vụ", required=True, store=True)
    th_mkt_project_id = fields.Many2one(
        comodel_name="th.mkt.project", string="Dự án", required=True, store=True
    )
    th_description = fields.Text(string="Mô tả nhiệm vụ", store=True)
    th_leader_ids = fields.Many2many(
        comodel_name="res.users",
        string="Người phụ trách dự án",
        related="th_mkt_project_id.th_mkt_leader_ids",
    )
    th_mkt_member_ids = fields.Many2many(
        comodel_name="res.users",
        string="Nhân sự tham gia dự án",
        related="th_mkt_project_id.th_mkt_member_ids",
    )
    th_user_ids = fields.Many2many(
        comodel_name="res.users", string="Người phụ trách công việc", required=True
    )
    th_l0_target = fields.Integer(string="Chỉ tiêu L0", default=0, required=True, store=True)
    th_l2_target = fields.Integer(string="Chỉ tiêu L2", default=0, required=True, store=True)
    th_l5b_new_target = fields.Integer(string="Chỉ tiêu L5B mới", default=0, store=True)
    th_l5b_cum_target = fields.Integer(
        string="Chỉ tiêu L5B lũy kế", default=0, store=True
    )
    th_l8_target = fields.Integer(string="Chỉ tiêu L8", default=0, required=True, store=True)
    th_task_cost = fields.Float(string="Chi phí cho dự án", store=True, default=0.0, required=True)
    th_l0_target_cost = fields.Float(
        string="Chi phí chỉ tiêu L0", store=True, default=0.0
    )
    th_l2_target_cost = fields.Float(
        string="Chi phí chỉ tiêu L2", store=True, default=0.0
    )
    th_l5b_new_target_cost = fields.Float(
        string="Chi phí chỉ tiêu L5B mới", store=True, default=0.0
    )
    th_l5b_cum_target_cost = fields.Float(
        string="Chi phí chỉ tiêu L5B lũy kế", store=True, default=0.0
    )
    th_l8_target_cost = fields.Float(
        string="Chi phí chỉ tiêu L8", store=True, default=0.0
    )
    th_mkt_target_expense_ids = fields.One2many(
        comodel_name="th.mkt.target.expense",
        inverse_name="th_project_task_id",
        string="Bảng ghi nhận chi phí chi tiêu của nhân sự",
    )
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True, store=True)
    th_deadline = fields.Date(string="Ngày kết thúc", required=True, store=True)
    th_completed_date = fields.Date(string="Ngày hoàn thành", store=True)
    th_task_parent_id = fields.Many2one(
        comodel_name="th.mkt.project.task", string="Nhiệm vụ cha"
    )
    th_mkt_project_task_type_id = fields.Many2one(
        comodel_name="th.mkt.project.task.type",
        string="Giai đoạn nhiệm vụ",
        store=True,
        group_expand="_group_expand_states",
    )
    color = fields.Integer(string="Color")
    th_child_task_ids = fields.One2many(
        "th.mkt.project.task", "th_task_parent_id", string="Công việc con"
    )
    th_start_time = fields.Datetime(
        string="Thời gian bắt đầu", readonly=True, copy=False
    )
    th_origin_id = fields.Many2one("th.origin", "Trường")
    th_task_channel_ids = fields.One2many(
        comodel_name="th.mkt.task.channel",
        inverse_name="th_project_task_id",
        string="Kênh triển khai",
    )

    @api.model
    def _group_expand_states(self, states, domain, order):
        return self.env["th.mkt.project.task.type"].search([], order=order)

    @api.constrains("name")
    def _check_name_required(self):
        for rec in self:
            if not rec.name or not rec.name.strip():
                raise ValidationError(_("Tên nhiệm vụ không được để trống."))

    @api.constrains(
        "th_l0_target",
        "th_l2_target",
        "th_l5b_new_target",
        "th_l5b_cum_target",
        "th_l8_target",
        "th_task_cost",
        "th_l0_target_cost",
        "th_l2_target_cost",
        "th_l5b_new_target_cost",
        "th_l5b_cum_target_cost",
        "th_l8_target_cost",
    )
    def _check_non_negative_numeric_fields(self):
        field_labels = {
            "th_l0_target": self._fields["th_l0_target"].string,
            "th_l2_target": self._fields["th_l2_target"].string,
            "th_l5b_new_target": self._fields["th_l5b_new_target"].string,
            "th_l5b_cum_target": self._fields["th_l5b_cum_target"].string,
            "th_l8_target": self._fields["th_l8_target"].string,
            "th_task_cost": self._fields["th_task_cost"].string,
            "th_l0_target_cost": self._fields["th_l0_target_cost"].string,
            "th_l2_target_cost": self._fields["th_l2_target_cost"].string,
            "th_l5b_new_target_cost": self._fields["th_l5b_new_target_cost"].string,
            "th_l5b_cum_target_cost": self._fields["th_l5b_cum_target_cost"].string,
            "th_l8_target_cost": self._fields["th_l8_target_cost"].string,
        }
        for rec in self:
            for field_name, label in field_labels.items():
                if rec[field_name] < 0:
                    raise ValidationError(_("Trường '%s' không được nhập số âm.") % label)

    def _validate_project_date_range(self):
        for rec in self:
            project = rec.th_mkt_project_id
            if not project:
                continue

            if (
                    rec.th_start_date
                    and project.th_start_date
                    and rec.th_start_date < project.th_start_date
            ):
                raise ValidationError(
                    _("Ngày bắt đầu nhiệm vụ phải nằm trong khoảng thời gian của dự án.")
                )

            if (
                    rec.th_start_date
                    and project.th_end_date
                    and rec.th_start_date > project.th_end_date
            ):
                raise ValidationError(
                    _("Ngày bắt đầu nhiệm vụ phải nằm trong khoảng thời gian của dự án.")
                )

            if (
                    rec.th_deadline
                    and project.th_start_date
                    and rec.th_deadline < project.th_start_date
            ):
                raise ValidationError(
                    _("Ngày kết thúc nhiệm vụ phải nằm trong khoảng thời gian của dự án.")
                )

            if (
                    rec.th_deadline
                    and project.th_end_date
                    and rec.th_deadline > project.th_end_date
            ):
                raise ValidationError(
                    _("Ngày kết thúc nhiệm vụ phải nằm trong khoảng thời gian của dự án.")
                )

    def _validate_completed_date(self):
        for rec in self:
            start_date = rec.th_start_time.date() if rec.th_start_time else rec.th_start_date
            if start_date and rec.th_completed_date and rec.th_completed_date < start_date:
                raise ValidationError(_("Ngày hoàn thành không được trước ngày bắt đầu."))

    @api.constrains(
        "th_mkt_project_id",
        "th_start_date",
        "th_deadline",
        "th_start_time",
        "th_completed_date",
    )
    def _check_project_date_range(self):
        self._validate_project_date_range()
        self._validate_completed_date()

    def write(self, values):
        th_stage_l5 = self.env.ref("th_mkt.th_stage_L5", raise_if_not_found=False)
        th_stage_l2b = self.env.ref("th_mkt.th_stage_L2B", raise_if_not_found=False)
        th_manager_group = self.env.ref("th_mkt.group_mkt_leader")
        th_is_user_manager = th_manager_group in self.env.user.groups_id
        th_old_stage = self._origin.th_mkt_project_task_type_id

        if not self.user_has_groups("th_mkt.group_mkt_leader"):
            allowed = {"th_mkt_project_task_type_id", "th_mkt_target_expense_ids"}
            invalid = set(values.keys()) - allowed

            if invalid:
                raise AccessError("Bạn không được phép sửa trường thông tin này")

        res = super().write(values)
        if values.get("th_mkt_project_task_type_id", False):
            for rec in self:
                if self.user_has_groups("th_mkt.group_mkt_leader"):
                    allowed = {"th_mkt_project_task_type_id", "th_mkt_target_expense_ids"}
                    invalid = set(values.keys()) - allowed

                    if invalid:
                        raise AccessError("Bạn không được phép sửa trường thông tin này")

                if (
                        th_stage_l5
                        and th_stage_l2b
                        and th_old_stage == th_stage_l5
                        and values["th_mkt_project_task_type_id"] == th_stage_l2b.id
                        and not th_is_user_manager
                ):
                    raise ValidationError(
                        "Chỉ người Quản lý mới được phép chuyển từ 'Không đạt yêu cầu' về 'Đang xử lý'!"
                    )

                task_parent = rec.th_task_parent_id
                task_stage = rec.th_mkt_project_task_type_id
                if task_parent and task_parent.th_user_ids and task_stage and task_stage.th_is_send_email:
                    rec.action_send_email()

                if task_stage and task_stage.th_is_manager_only_stage and not th_is_user_manager:
                    raise ValidationError(
                        "Trạng thái này chỉ Quản lý mới được phép chuyển!"
                    )

        return res

    def action_send_email(self):
        self.ensure_one()
        subject = "Nhiệm vụ con chuyển giai đoạn"
        template_id = self.env.ref("th_mkt.th_template_send_stage_reached")
        receives_email = self.th_task_parent_id.th_user_ids.filtered(lambda x: x.email)
        ctx = {
            "subject": subject,
            "email_from": self.env.user.email,
            "email_to": ",".join(receives_email.mapped("email")),
            "receives_name": ", ".join(receives_email.mapped("name")),
            "task_name": self.name,
            "project_name": self.th_mkt_project_id.name,
            "stage_name": self.th_mkt_project_task_type_id.name,
        }
        template_id.with_context(ctx).send_mail(self.id, force_send=True)

    @api.onchange("th_mkt_project_id")
    def _onchange_th_mkt_project_id(self):
        self._validate_project_date_range()
        if self.th_mkt_project_id:
            return {
                "domain": {
                    "th_user_ids": [("id", "in", self.th_mkt_project_id.th_mkt_member_ids.ids)]
                }
            }
        return {"domain": {"th_user_ids": []}}

    @api.onchange("th_start_date", "th_deadline")
    def _onchange_project_plan_dates(self):
        self._validate_project_date_range()

    @api.onchange("th_start_time", "th_completed_date")
    def _onchange_completed_date(self):
        self._validate_completed_date()

    def action_start_task(self):
        for rec in self:
            if not rec.th_start_time:
                rec.th_start_time = fields.Datetime.now()
