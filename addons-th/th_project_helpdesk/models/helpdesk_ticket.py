from odoo import _, api, fields, models
from odoo.exceptions import UserError


class HelpdeskTicket(models.Model):
    _inherit = "th.helpdesk.ticket"

    th_task_ids = fields.Many2many(
        comodel_name="project.task",
        relation="th_project_ticket_ref",
        string="Nhiệm vụ",
    )
    th_task_itc_ids = fields.Many2many(
        comodel_name="th.project.task",
        relation="th_project_ticket_itc_ref",
        string="Nhiệm vụ ITC",
    )
    th_task_count = fields.Integer(string="Số nhiệm vụ", compute="_compute_th_task_count")
    th_task_itc_count = fields.Integer(string="Số nhiệm vụ IT", compute="_compute_th_task_count")

    @api.depends("th_task_ids", "th_task_itc_ids")
    def _compute_th_task_count(self):
        for ticket in self:
            ticket.th_task_count = len(ticket.th_task_ids)
            ticket.th_task_itc_count = len(ticket.th_task_itc_ids)

    def _can_create_additional_tasks(self):
        self.ensure_one()
        return self.env.user.has_group("th_helpdesk_ce.th_helpdesk_group_manager")

    def action_convert_to_project_task(self):
        if self.filtered("th_task_ids") and not self[:1]._can_create_additional_tasks():
            raise UserError(
                _(
                    "Một số phiếu hỗ trợ đã được liên kết với nhiệm vụ. "
                    "Chỉ quản trị viên mới được tạo thêm nhiệm vụ liên quan."
                )
            )
        return {
            "name": _("Chuyển thành nhiệm vụ"),
            "view_mode": "form",
            "res_model": "th.helpdesk.ticket.convert.wizard",
            "views": [(self.env.ref("th_project_helpdesk.helpdesk_ticket_convert_to_project_task_wizard_view_form").id, "form")],
            "type": "ir.actions.act_window",
            "target": "new",
            "context": {**self.env.context, "default_th_ticket_ids": [(6, 0, self.ids)]},
        }

    def th_action_convert_to_task(self):
        if self.filtered("th_task_itc_ids") and not self[:1]._can_create_additional_tasks():
            raise UserError(
                _(
                    "Một số phiếu hỗ trợ đã được liên kết với nhiệm vụ. "
                    "Chỉ quản trị viên mới được tạo thêm nhiệm vụ liên quan."
                )
            )
        return {
            "name": _("Chuyển thành nhiệm vụ IT"),
            "view_mode": "form",
            "res_model": "th.helpdesk.ticket.convert.wizard",
            "views": [(self.env.ref("th_project_helpdesk.th_helpdesk_ticket_convert_to_task_wizard_view_form").id, "form")],
            "type": "ir.actions.act_window",
            "target": "new",
            "context": {**self.env.context, "default_th_ticket_ids": [(6, 0, self.ids)]},
        }

    def th_open_project_task(self):
        if len(self.th_task_ids) == 1:
            return {
                "view_mode": "form",
                "res_model": "project.task",
                "res_id": self.th_task_ids.id,
                "views": [(self.env.ref("project.view_task_form2").id, "form")],
                "type": "ir.actions.act_window",
            }
        return {
            "name": _("Nhiệm vụ đã chuyển đổi"),
            "view_mode": "tree,form",
            "res_model": "project.task",
            "views": [
                (self.env.ref("project.view_task_tree2").id, "tree"),
                (self.env.ref("project.view_task_form2").id, "form"),
            ],
            "type": "ir.actions.act_window",
            "domain": [("id", "in", self.th_task_ids.ids)],
            "context": {"create": 0},
        }

    def th_open_task(self):
        if len(self.th_task_itc_ids) == 1:
            return {
                "view_mode": "form",
                "res_model": "th.project.task",
                "res_id": self.th_task_itc_ids.id,
                "views": [(self.env.ref("th_project_itc.th_view_task_form2").id, "form")],
                "type": "ir.actions.act_window",
            }
        return {
            "name": _("Nhiệm vụ đã chuyển đổi"),
            "view_mode": "tree,form",
            "res_model": "th.project.task",
            "views": [
                (self.env.ref("th_project_itc.th_view_task_tree2").id, "tree"),
                (self.env.ref("th_project_itc.th_view_task_form2").id, "form"),
            ],
            "type": "ir.actions.act_window",
            "domain": [("id", "in", self.th_task_itc_ids.ids)],
            "context": {"create": 0},
        }
