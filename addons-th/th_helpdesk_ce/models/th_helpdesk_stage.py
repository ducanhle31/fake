from odoo import api, fields, models


class ThHelpdeskStage(models.Model):
    _name = "th.helpdesk.stage"
    _description = "Giai đoạn phiếu hỗ trợ"
    _order = "th_sequence, id"

    name = fields.Char(string="Tên", required=True, translate=True)
    th_description = fields.Text(string="Mô tả")
    th_fold = fields.Boolean(string="Đóng trong Kanban")
    th_closed = fields.Boolean(string="Giai đoạn đóng", tracking=True)
    th_unattended = fields.Boolean(string="Chưa xử lý")
    th_close_from_portal = fields.Boolean(string="Cho phép đóng từ Portal")
    th_mail_template_id = fields.Many2one("mail.template", string="Mẫu email")
    th_sms_template_id = fields.Many2one("sms.template", string="Mẫu SMS")
    th_sequence = fields.Integer(string="Trình tự")
    th_team_ids = fields.Many2many(
        "th.helpdesk.team.ce",
        "th_helpdesk_stage_team_rel",
        "th_stage_id",
        "th_team_id",
        string="Các nhóm hỗ trợ",
    )
    th_company_id = fields.Many2one("res.company", string="Công ty", default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
    th_ticket_stage = fields.Selection(
        [
            ("new", "Mới"),
            ("in_progress", "Đang thực hiện"),
            ("solved", "Đã giải quyết"),
            ("test", "Nghiệm thu"),
            ("close", "Đã đóng"),
        ],
        string="Giai đoạn phiếu",
        default="new",
    )
    th_is_new_stage = fields.Boolean(string="Là giai đoạn mới")
    th_is_done_stage = fields.Boolean(string="Là giai đoạn đã giải quyết")

    @api.onchange("th_is_done_stage")
    def _onchange_th_is_done_stage(self):
        for record in self:
            if record.th_is_done_stage:
                record.th_closed = True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("th_is_done_stage"):
                vals["th_closed"] = True
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("th_is_done_stage"):
            vals["th_closed"] = True
        return super().write(vals)
