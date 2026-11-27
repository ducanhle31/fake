from odoo import api, fields, models

class ResUsers(models.Model):
    _inherit = 'res.users'


    th_manager_crm_ids = fields.Many2many(comodel_name='res.users', relation="th_manager_users_crm_ref",
                                      column1="th_user_crm_id", column2="th_team_crm_id", string="Quản lý CRM")

    # PERF-01 / searchpanel: 2 field tính sẵn để LÀM PHẲNG record rule
    # th_group_crm_cskh_rule (+ _archive). Thay subquery chain
    # (crm_lead -> th_ownership_unit -> crm_team -> member_ids) bằng danh sách id
    # phẳng, giúp read_group counter của searchpanel + select crm_lead đi index
    # thay vì subquery lồng nhau. Non-stored -> luôn tươi theo cấu hình team hiện tại.
    th_cskh_ownership_ids = fields.Many2many(
        comodel_name='th.ownership.unit', string="Đơn vị sở hữu (giám sát/CSKH)",
        compute='_compute_th_cskh_scope', compute_sudo=True)
    th_managed_crm_user_ids = fields.Many2many(
        comodel_name='res.users', string="Nhân sự CRM dưới quyền",
        compute='_compute_th_cskh_scope', compute_sudo=True)

    def _compute_th_cskh_scope(self):
        Team = self.env['crm.team'].sudo()
        Ownership = self.env['th.ownership.unit'].sudo()
        Users = self.env['res.users'].sudo()
        for user in self:
            # Các team mà user là thành viên hoặc trưởng nhóm
            my_teams = Team.search(['|', ('member_ids', 'in', user.ids), ('user_id', '=', user.id)])
            # Đơn vị sở hữu có team của user ở vị trí đội giám sát HOẶC đội CSKH
            # (gộp 4 nhánh active_team/customer_care_team x member/leader của rule cũ)
            user.th_cskh_ownership_ids = Ownership.search(['|', ('th_active_team', 'in', my_teams.ids), ('th_customer_care_team', 'in', my_teams.ids)])
            # Nhân sự có user này trong danh sách "Quản lý CRM" của họ
            # (thay nhánh user_id.th_manager_crm_ids của rule cũ)
            user.th_managed_crm_user_ids = Users.search([('th_manager_crm_ids', 'in', user.ids)])
