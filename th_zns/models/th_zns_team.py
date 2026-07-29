from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ZnsTeam(models.Model):
    _name = 'th.zns.team'
    _description = 'ZNS Team'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Tên đội
    name = fields.Char('Tên đội', required=True)
    # Trưởng nhóm
    th_leader_id = fields.Many2one(comodel_name='res.users', string='Trưởng nhóm', store=True)
    # Thành viên
    th_member_ids = fields.Many2many(comodel_name='res.users', string='Thành viên')
    # Tài khoản OAs
    th_oa_ids = fields.Many2many(comodel_name='th.zalo.account', string='Tài khoản OA')
    th_zns_wallet_ids = fields.One2many(
        comodel_name="th.zns.wallet",
        inverse_name="th_zns_team_id",
        string="Danh sách ví",
    )

    @api.onchange("th_zns_wallet_ids")
    def _onchange_th_zns_wallet_ids(self):
        self.ensure_one()
        rs = set()
        for wallet in self.th_zns_wallet_ids:
            if wallet.th_oa_id.id in rs:
                raise ValidationError("Chỉ được chọn một ví duy nhất tương ứng với một tài khoản OA")
            rs.add(wallet.th_oa_id.id)