from odoo import fields, models, api

class ThLpm3Team(models.Model):
    _name = 'th.lpm3.team'


    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)

    _description = 'Cấu hình Đội nhóm'
    _rec_name = 'th_name'
    _order = 'th_name'

    def _domain_th_manager_id(self):
        group = self.env.ref('th_lpm3.group_lpm3_team_manager', raise_if_not_found=False)
        return [('groups_id', '=', group.id)] if group else []

    def _domain_th_member_ids(self):
        g_emp1 = self.env.ref('th_lpm3.group_lpm3_employee_01', raise_if_not_found=False)
        g_mgr = self.env.ref('th_lpm3.group_lpm3_team_manager', raise_if_not_found=False)
        g_ctr = self.env.ref('th_lpm3.group_lpm3_center_manager', raise_if_not_found=False)
        g_adm = self.env.ref('th_lpm3.group_lpm3_admin', raise_if_not_found=False)
        domain = []
        if g_emp1:
            domain.append(('groups_id', '=', g_emp1.id))
        if g_mgr:
            domain.append(('groups_id', '!=', g_mgr.id))
        if g_ctr:
            domain.append(('groups_id', '!=', g_ctr.id))
        if g_adm:
            domain.append(('groups_id', '!=', g_adm.id))
        return domain

    th_name = fields.Char(string='Tên đội nhóm', required=True)
    th_manager_id = fields.Many2one(
        'res.users', 
        string='Quản lý nhóm',
        domain=_domain_th_manager_id
    )
    th_member_ids = fields.Many2many(
        'res.users',
        'th_lpm3_team_users_rel',
        'team_id',
        'user_id',
        string='Thành viên',
        domain=_domain_th_member_ids
    )

class ResUsers(models.Model):
    _inherit = 'res.users'
    th_lpm3_team_ids = fields.Many2many(
        'th.lpm3.team',
        'th_lpm3_team_users_rel',
        'user_id',
        'team_id',
        string='LPM3 Teams'
    )
    th_manager_team_ids = fields.One2many(
        'th.lpm3.team',
        'th_manager_id',
        string='LPM3 Teams Managed'
    )
