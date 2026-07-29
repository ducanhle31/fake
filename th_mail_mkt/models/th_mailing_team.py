from odoo import fields, models, api
from odoo.exceptions import UserError


class THMailingTeam(models.Model):
    _name = 'th.mailing.team'
    _description = 'Mailing Team'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên nhóm')
    th_mail_server_id = fields.Many2one(
        'ir.mail_server',
        string='Máy chủ gửi mail'
    )
    th_team_leader_id = fields.Many2one(
        'res.users',
        string='Trưởng nhóm'
    )
    th_member_ids = fields.Many2many(
        'res.users',
        string='Danh sách thành viên'
    )
    th_ownership_unit_id = fields.Many2one(
        'th.ownership.unit',
        string='Đơn vị sở hữu'
    )

    # check không cho 2 nhóm trùng tên
    @api.constrains('name')
    def _th_check_unique_team_name(self):
        for record in self:
            existing_team = self.search([
                ('name', '=', record.name),
                ('id', '!=', record.id)
            ])
            if existing_team:
                raise UserError(f'Nhóm "{record.name}" đã tồn tại. Vui lòng chọn tên khác.')
