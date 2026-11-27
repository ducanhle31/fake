# -*- coding: utf-8 -*-

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class HelpdeskTicketConvertWizard(models.TransientModel):
    _name = "th.helpdesk.ticket.convert.wizard"
    _description = "Convert TH Helpdesk Tickets to Tasks"

    th_ticket_ids = fields.Many2many(
        comodel_name="th.helpdesk.ticket",
        relation="th_helpdesk_ticket_convert_wizard_rel",
        column1="wizard_id",
        column2="ticket_id",
        string="Phiếu hỗ trợ",
        required=True,
    )
    th_project_id = fields.Many2one("th.project.project", string="Project")
    th_stage_id = fields.Many2one(
        "th.project.task.type",
        string="Stage",
        domain="[('th_project_ids', 'in', th_project_id)]",
        compute="_compute_default_th_stage_id",
        readonly=False,
        store=True,
    )
    project_id = fields.Many2one("project.project", string="Project")
    stage_id = fields.Many2one(
        "project.task.type",
        string="Stage",
        domain="[('project_ids', 'in', project_id)]",
        compute="_compute_default_stage_id",
        readonly=False,
        store=True,
    )
    date_deadline = fields.Date(string="Hạn hoàn thành")
    note = fields.Html(string="Ghi chú chuyển nhiệm vụ")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ticket_ids = self.env.context.get("default_th_ticket_ids", [])
        if ticket_ids and isinstance(ticket_ids, list) and ticket_ids[0] and ticket_ids[0][0] == 6:
            res.setdefault("th_ticket_ids", ticket_ids)
        return res

    @api.depends("th_project_id")
    def _compute_default_th_stage_id(self):
        for wizard in self:
            wizard.th_stage_id = wizard.th_project_id.type_ids[:1].id if wizard.th_project_id.type_ids else False

    @api.depends("project_id")
    def _compute_default_stage_id(self):
        for wizard in self:
            wizard.stage_id = wizard.project_id.type_ids[:1].id if wizard.project_id.type_ids else False

    def _get_description(self, ticket):
        description = ticket.th_description or ""
        if self.note:
            note = "<strong>%s</strong><br/>%s" % (_("Ghi chú chuyển nhiệm vụ"), self.note)
            description = "%s<br/><br/>%s" % (description, note) if description else note
        return description

    def _copy_ticket_attachments(self, ticket, task):
        copied_attachment_ids = []
        for attachment in ticket.th_attachment_ids:
            copied_attachment = attachment.copy({"res_model": task._name, "res_id": task.id})
            copied_attachment_ids.append(copied_attachment.id)
        if copied_attachment_ids and "attachment_ids" in task._fields:
            task.write({"attachment_ids": [(4, attachment_id) for attachment_id in copied_attachment_ids]})

    def _send_acknowledgment_mail(self, template_xmlid, ticket, task):
        template = self.env.ref(template_xmlid, raise_if_not_found=False)
        if template and ticket.th_partner_email:
            template.with_context(
                lang=task.partner_id.lang or self.env.user.lang,
                object=task,
            ).send_mail(task.id, force_send=True, email_values={"email_from": self.env.user.email_formatted})

    def _get_project_task_values(self, ticket):
        return {
            "name": ticket.name,
            "description": self._get_description(ticket),
            "project_id": self.project_id.id,
            "stage_id": self.stage_id.id,
            "partner_id": ticket.th_partner_id.id,
            "date_deadline": self.date_deadline,
        }

    def _th_get_task_values(self, ticket):
        return {
            "name": ticket.name,
            "description": self._get_description(ticket),
            "project_id": self.th_project_id.id,
            "stage_id": self.th_stage_id.id,
            "partner_id": ticket.th_partner_id.id,
            "date_deadline": self.date_deadline,
        }

    def action_convert(self):
        self.ensure_one()
        if not self.project_id or not self.stage_id:
            raise UserError(_("Vui lòng chọn Dự án và Giai đoạn."))
        tickets_to_convert = self.th_ticket_ids
        for ticket in tickets_to_convert:
            if ticket.th_task_ids and not ticket._can_create_additional_tasks():
                raise UserError(_("Phiếu hỗ trợ '%s' đã được liên kết với nhiệm vụ.") % ticket.name)

        created_tasks = self.env["project.task"].with_context(mail_create_nolog=True).create(
            [self._get_project_task_values(ticket) for ticket in tickets_to_convert]
        )

        for ticket, task in zip(tickets_to_convert, created_tasks):
            ticket.sudo().message_post(
                body=_(
                    "Vé được chuyển đổi thành nhiệm vụ %s",
                    f"<a href='#' data-oe-model='project.task' data-oe-id='{task.id}'>{task.name}</a>",
                )
            )
            ticket.sudo().th_task_ids = [(4, task.id)]
            task.sudo().message_post(
                body=_(
                    "Nhiệm vụ được tạo từ vé %s",
                    f"<a href='#' data-oe-model='th.helpdesk.ticket' data-oe-id='{ticket.id}'>{ticket.name}</a>",
                ),
                is_internal=True,
            )
            self._copy_ticket_attachments(ticket, task)
            self._send_acknowledgment_mail("th_project_helpdesk.th_ticket_request_email_template1", ticket, task)

        if len(created_tasks) == 1:
            return {
                "view_mode": "form",
                "res_model": "project.task",
                "res_id": created_tasks.id,
                "views": [(self.env.ref("project.view_task_form2").id, "form")],
                "type": "ir.actions.act_window",
            }
        return {
            "name": _("Converted Tasks"),
            "view_mode": "tree,form",
            "res_model": "project.task",
            "views": [
                (self.env.ref("project.view_task_tree2").id, "tree"),
                (self.env.ref("project.view_task_form2").id, "form"),
            ],
            "type": "ir.actions.act_window",
            "domain": [("id", "in", created_tasks.ids)],
            "context": {"create": 0},
        }

    def th_action_convert(self):
        self.ensure_one()
        if not self.th_project_id or not self.th_stage_id:
            raise UserError(_("Vui lòng chọn Dự án và Giai đoạn."))
        tickets_to_convert = self.th_ticket_ids
        for ticket in tickets_to_convert:
            if ticket.th_task_itc_ids and not ticket._can_create_additional_tasks():
                raise UserError(_("Phiếu hỗ trợ '%s' đã được liên kết với nhiệm vụ.") % ticket.name)

        created_tasks = self.env["th.project.task"].with_context(mail_create_nolog=True).create(
            [self._th_get_task_values(ticket) for ticket in tickets_to_convert]
        )

        subtype_id = self.env["ir.model.data"]._xmlid_to_res_id("th_project_itc.th_mt_task_new")
        for ticket, task in zip(tickets_to_convert, created_tasks):
            ticket.sudo().message_post(
                body=_(
                    "Vé được chuyển đổi thành nhiệm vụ %s",
                    f"<a href='#' data-oe-model='th.project.task' data-oe-id='{task.id}'>{task.name}</a>",
                )
            )
            ticket.sudo().th_task_itc_ids = [(4, task.id)]
            task.sudo().message_post(
                body=_(
                    "Nhiệm vụ được tạo từ vé %s",
                    f"<a href='#' data-oe-model='th.helpdesk.ticket' data-oe-id='{ticket.id}'>{ticket.name}</a>",
                ),
                is_internal=True,
                subtype_id=subtype_id,
            )
            task.user_ids = False

            self._copy_ticket_attachments(ticket, task)
            self._send_acknowledgment_mail("th_project_helpdesk.th_ticket_request_email_template2", ticket, task)

        if len(created_tasks) == 1:
            return {
                "view_mode": "form",
                "res_model": "th.project.task",
                "res_id": created_tasks.id,
                "views": [(self.env.ref("th_project_itc.th_view_task_form2").id, "form")],
                "type": "ir.actions.act_window",
            }
        return {
            "name": _("Converted Tasks"),
            "view_mode": "tree,form",
            "res_model": "th.project.task",
            "views": [
                (self.env.ref("th_project_itc.th_view_task_tree2").id, "tree"),
                (self.env.ref("th_project_itc.th_view_task_form2").id, "form"),
            ],
            "type": "ir.actions.act_window",
            "domain": [("id", "in", created_tasks.ids)],
            "context": {"create": 0},
        }
