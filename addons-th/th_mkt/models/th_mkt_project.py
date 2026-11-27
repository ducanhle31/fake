from lxml import etree

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class MktProject(models.Model):
    _name = "th.mkt.project"
    _description = "Mkt project"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên dự án", required=True, store=True)
    th_description = fields.Text(string="Mô tả dự án", store=True)
    th_start_date = fields.Date(string="Ngày bắt đầu dự án", required=True, store=True)
    th_end_date = fields.Date(string="Ngày kết thúc dự án", required=True, store=True)
    th_mkt_channel_ids = fields.Many2many(
        comodel_name="th.info.channel", string="Các kênh triển khai", required=True
    )
    th_mkt_leader_ids = fields.Many2many(
        comodel_name="res.users",
        relation="th_mkt_leader_ref",
        column1="th_mkt_id",
        column2="user_id",
        string="Người phụ trách dự án",
        required=True,
    )
    th_mkt_member_ids = fields.Many2many(
        comodel_name="res.users",
        relation="th_mkt_member_ref",
        column1="th_mkt_id",
        column2="user_id",
        string="Nhân sự tham gia dự án",
    )
    th_l0_target = fields.Integer(string="Tổng chỉ tiêu L0", default=0, required=True, store=True)
    th_l8_target = fields.Integer(string="Tổng chỉ tiêu L8", default=0, required=True, store=True)
    th_total_target = fields.Integer(string="Tổng chi tiêu", default=0, required=True, store=True)
    th_project_total = fields.Float(
        string="Chi phí tổng cho dự án", default=0.0, required=True, store=True
    )
    th_incurred_cost = fields.Float(string="Chi phí phát sinh", default=0.0, required=True, store=True)
    th_mkt_project_stage_id = fields.Many2one(
        comodel_name="th.mkt.project.stage",
        string="Giai đoạn",
        group_expand="_group_expand_states",
    )
    th_module_ids = fields.Many2many(comodel_name="therp.module", string="Module")

    @api.model
    def _group_expand_states(self, states, domain, order):
        return self.env["th.mkt.project.stage"].search([], order=order)

    @api.constrains(
        "th_l0_target",
        "th_l8_target",
        "th_total_target",
        "th_project_total",
        "th_incurred_cost",
    )
    def _check_non_negative_numeric_fields(self):
        field_labels = {
            "th_l0_target": self._fields["th_l0_target"].string,
            "th_l8_target": self._fields["th_l8_target"].string,
            "th_total_target": self._fields["th_total_target"].string,
            "th_project_total": self._fields["th_project_total"].string,
            "th_incurred_cost": self._fields["th_incurred_cost"].string,
        }
        for rec in self:
            for field_name, label in field_labels.items():
                if rec[field_name] < 0:
                    raise ValidationError(_("Trường '%s' không được nhập số âm.") % label)

    def _ensure_project_admin_access(self, action_name):
        if not self.user_has_groups("th_mkt.group_mkt_admin"):
            raise AccessError(_("Bạn không có quyền %s dự án.") % action_name)

    @api.model_create_multi
    def create(self, vals_list):
        self._ensure_project_admin_access(_("tạo"))
        return super().create(vals_list)

    def write(self, values):
        self._ensure_project_admin_access(_("cập nhật"))
        return super().write(values)

    def unlink(self):
        self._ensure_project_admin_access(_("xóa"))
        return super().unlink()

    def fields_view_get(self, view_id=None, view_type="form", toolbar=False, submenu=False):
        res = super().fields_view_get(
            view_id=view_id, view_type=view_type, toolbar=toolbar, submenu=submenu
        )
        if self.user_has_groups("th_mkt.group_mkt_leader") and not self.user_has_groups(
            "th_mkt.group_mkt_admin"
        ):
            arch = etree.XML(res["arch"])
            if view_type in ("tree", "form"):
                arch.set("create", "false")
                arch.set("edit", "false")
                arch.set("delete", "false")
            elif view_type == "kanban":
                arch.set("quick_create", "false")
                arch.set("group_create", "false")
                arch.set("group_delete", "false")
                arch.set("records_draggable", "false")
            res["arch"] = etree.tostring(arch, encoding="unicode")
        return res

    def action_mkt_project_show_task(self):
        self.ensure_one()
        return {
            "name": f"Task dự án {self.name}",
            "type": "ir.actions.act_window",
            "res_model": "th.mkt.project.task",
            "view_mode": "kanban,tree,form",
            "context": {"search_default_groupby_task_stage": 1},
            "domain": [("th_mkt_project_id", "=", self.id)],
        }
