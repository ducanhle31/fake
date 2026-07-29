# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ThFeedbackCategory(models.Model):
    _name = "th.feedback.category"
    _description = "Danh mục feedback"

    name = fields.Char(string="Tên danh mục", required=True)
    th_description = fields.Text(string="Mô tả")
    color = fields.Integer(string="Màu sắc")
    th_unassigned_tickets = fields.Integer(
        string="Số phiếu chưa phân loại", compute="_compute_th_unassigned_tickets"
    )
    th_topic_ids = fields.One2many(
        "th.feedback.topic", "th_category_id", string="Chủ đề"
    )
    th_ticket_count = fields.Integer(string="Số lượng phiếu")
    
    @api.constrains("name")
    def check_duplicate_category(self):
        for rec in self:
            if self.env["th.feedback.category"].search(
                [("name", "=", rec.name), ("id", "!=", rec.id)]
            ):
                raise ValidationError(f"Danh mục {rec.name} đã tồn tại")

    @api.depends("th_topic_ids")
    def _compute_th_unassigned_tickets(self):
        for rec in self:
            rec.th_unassigned_tickets = self.env["th.feedback.ticket"].search_count(
                [("th_category_id", "=", rec.id), ("th_error_id", "=", False)]
            )

    def th_action_create_ticket(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Tạo phiếu feedback",
            "res_model": "th.feedback.ticket",
            "view_mode": "form",
            "target": "current",
            "context": {
                "default_th_category_id": self.id,
            },
        }

    def th_action_view_ticket_feedback(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Danh sách phiếu feedback",
            "res_model": "th.feedback.ticket",
            "view_mode": "kanban,form",
            "target": "current",
            "context": {
                "records_draggable": False,
                "group_create": False,
                "group_delete": False,
                "group_edit": False,
            },
            "domain": [("th_category_id", "=", self.id)],
        }

    def th_action_view_unassigned_ticket_feedback(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Danh sách phiếu feedback chưa phân loại",
            "res_model": "th.feedback.ticket",
            "view_mode": "kanban,form",
            "target": "current",
            "context": {
                "records_draggable": False,
            },
            "domain": [("th_category_id", "=", self.id), ("th_error_id", "=", False) ],
        }


class ThFeedbackTopic(models.Model):
    _name = "th.feedback.topic"
    _description = "Chủ đề feedback"

    name = fields.Char(string="Tên chủ đề", required=True)
    th_description = fields.Text(string="Mô tả")
    th_team_ids = fields.Many2many("th.feedback.team", string="Nhóm hỗ trợ")

    th_category_id = fields.Many2one(
        "th.feedback.category", string="Danh mục", ondelete="cascade"
    )

    @api.onchange("name")
    def check_duplicate_topic(self):
        for rec in self:
            if self.env["th.feedback.topic"].search([("name", "=", rec.name)]):
                raise ValidationError(f"Chủ đề {rec.name} đã tồn tại")
