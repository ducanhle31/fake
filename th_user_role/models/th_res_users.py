from odoo import models, fields, api


class ResUsers(models.Model):
    _inherit = 'res.users'

    # Trường phân loại người dùng
    th_user_rule = fields.Selection([
        ('th_user_base', 'Người dùng nội bộ')
    ], string="Role Group", default='th_user_base', help="Phân loại người dùng theo role.")
    th_group_user_role_id = fields.Many2one('res.groups', string="Chức vụ", domain="[('th_group_type', '=', 'aum')]")

# nút ấn reset group quyền
    def action_remove_all_groups(self):
        # Xóa tất cả quyền của người dùng
        self.groups_id = [(5, 0, 0)]
        # thêm lại quyền user cơ bản
        self.groups_id = [(4, self.env.ref('th_user_role.th_template_user_base').id)]
        self.th_group_user_role_id = False

    @api.model
    def create(self, vals):
        if vals.get('th_group_user_role_id'):
            # Gán đúng group role
            vals['groups_id'] = [(5, 0, 0), (4, vals['th_group_user_role_id'])]
        else:
            # Gán group mặc định nếu không có role
            base_group = self.env.ref('th_user_role.th_template_user_base').id
            vals['groups_id'] = [(5, 0, 0), (4, base_group)]
        return super().create(vals)

    def write(self, vals):
        if vals.get('th_group_user_role_id',False):
            for rec in self:
                rec.groups_id = [(5, 0, 0)]
                rec.groups_id = [(4, vals.get('th_group_user_role_id'))]
        # Add code here
        return super(ResUsers, self).write(vals)
