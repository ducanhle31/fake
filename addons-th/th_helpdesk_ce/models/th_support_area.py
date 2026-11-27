# -*- coding: utf-8 -*-
from odoo import _, fields, models

class ThSupportArea(models.Model):
    _name = 'th.support.area.ce'
    _description = 'Khu vực hỗ trợ'
    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Tên khu vực hỗ trợ vừa tạo đã bị trùng, vui lòng đổi tên khác!')
    ]

    name = fields.Char(string='Tên khu vực hỗ trợ', required=True)
    th_description = fields.Text(string='Mô tả')
    color = fields.Integer("Color Index", default=0)

    def th_action_view_helpdesk_category(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("th_helpdesk_ce.action_th_helpdesk_category_dashboard")
        action["name"] = _("Danh mục hỗ trợ - %s") % self.display_name
        action["domain"] = [("th_support_area_id", "=", self.id)]
        action["context"] = {"default_th_support_area_id": self.id}
        action["view_mode"] = "kanban,tree,form"
        return action
