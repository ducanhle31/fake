from odoo import fields, models


class ThHelpdeskTopic(models.Model):
    _name = "th.helpdesk.topic"
    _description = "Chủ đề hỗ trợ"
    _order = "th_category_id, name"

    name = fields.Char(string="Tên chủ đề", required=True, translate=True)
    th_category_id = fields.Many2one("th.helpdesk.category.ce", string="Danh mục hỗ trợ", ondelete="cascade")
    th_category_characteristic_id = fields.Many2one("th.category.characteristic.ce", string="Đặc điểm danh mục")
    th_description = fields.Text(string="Mô tả")
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Nhóm hỗ trợ")
    th_provider_unit_id = fields.Many2one("th.helpdesk.provider.unit", string="Phòng ban chức năng")
    th_user_id = fields.Many2one("res.users", string="Người phụ trách")
    th_ticket_type = fields.Selection(
        [("external", "Phiếu hỗ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")],
        string="Loại phiếu áp dụng",    
    )
    th_company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
