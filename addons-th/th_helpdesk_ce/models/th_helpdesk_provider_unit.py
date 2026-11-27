from odoo import fields, models

class ThHelpProviderUnits(models.Model):
    _name = "th.helpdesk.provider.unit"
    _description = "Phòng ban hỗ trợ"

    name = fields.Char(string="Tên")
    th_description = fields.Text(string="Mô tả")
    th_helpdesk_team = fields.Many2one(comodel_name="th.helpdesk.team.ce", domain=[('th_ticket_type', '=', 'external')], string="Nhóm hỗ trợ")
