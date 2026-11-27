from odoo import models, fields


class UserActivityResult(models.TransientModel):
    _name = 'th.user.activity.result'
    _description = 'User Activity Result'

    wizard_id = fields.Many2one('th.user.activity.wizard', string="Wizard", ondelete='cascade', readonly=True)
    username = fields.Char(string="User", readonly=True)
    action_type = fields.Selection([
        ('create', 'Create'),
        ('write', 'Write'),
        ('delete', 'Delete')
    ], string="Action Type", readonly=True)
    total_users = fields.Char(string="Tổng Số Người Dùng", readonly=True)
    total_actions = fields.Integer(string="Số Lần Hành Động", readonly=True)
    last_action_time = fields.Datetime(string="Lần Hoạt Động Cuối Cùng", readonly=True)
    total_logins = fields.Integer(string="Số Lần Đăng Nhập")
    last_login_time = fields.Datetime(string="Lần Đăng Nhập Gần Nhất")