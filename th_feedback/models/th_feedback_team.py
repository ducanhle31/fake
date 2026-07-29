from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThFeedbackTeam(models.Model):
    _name = 'th.feedback.team'
    _description = 'Đội'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên đội nhóm', required=True)
    description = fields.Text(string='Mô tả')
    th_company_id = fields.Many2one('res.company',
                                    string='Công ty')
    th_admin_id = fields.Many2one('res.users',
                                  string='Trưởng nhóm',
                                  tracking=True,
                                  required=True)
    th_auto_assign = fields.Boolean(string='Giao tự động',
                                    default=True,
                                    help="Automate the assignment of new tickets to the right people, and make sure all tickets are being handled")
    th_assign_method = fields.Selection([('equal_tickets', 'Mỗi người được giao một số lượng phiếu bằng nhau'),
                                         ('equal_open_tickets', 'Mỗi người được giao một số lượng phiếu mở bằng nhau')],
                                        string='Phương thức phân công',
                                        default='equal_open_tickets')
    th_user_auto_assign_ids = fields.Many2many('res.users',
                                               string='Thành viên đội',
                                               tracking=True)
    th_ticket_count = fields.Integer(string='Số lượng phiếu',
                                     default=0)
    th_is_customer_group = fields.Boolean(string='Là nhóm của khách hàng',
                                          default=False)

    def _recompute_related_tickets(self, user_ids):
        """Recompute trường th_creator_leader_ids cho tất cả ticket do các user_ids tạo."""
        user_ids = list(set(user_ids or []))
        if not user_ids:
            return

        tickets = self.env['th.feedback.ticket'].sudo().search([('uid_create', 'in', user_ids)])
        if not tickets:
            return

        # Tìm tất cả các team có chứa các user bị ảnh hưởng
        teams = self.env['th.feedback.team'].sudo().search([('th_user_auto_assign_ids', 'in', user_ids)])

        # Map user -> danh sách leader (th_admin_id) tương ứng
        leaders_by_user = {}
        for uid in user_ids:
            user_teams = teams.filtered(lambda t: uid in t.th_user_auto_assign_ids.ids)
            leaders_by_user[uid] = user_teams.mapped('th_admin_id').ids

        # Ghi lại theo từng nhóm user để tránh vòng lặp quá nhỏ
        for uid, leader_ids in leaders_by_user.items():
            user_tickets = tickets.filtered(lambda t: t.uid_create.id == uid)
            if user_tickets:
                user_tickets.write({'th_creator_leader_ids': [(6, 0, leader_ids)]})

    @api.model_create_multi
    def create(self, vals_list):
        team = super(ThFeedbackTeam, self).create(vals_list)
        # Sau khi tạo team, recompute cho các ticket của thành viên trong team (nếu có)
        user_ids = team.th_user_auto_assign_ids.ids
        if user_ids:
            team._recompute_related_tickets(user_ids)
        return team

    def write(self, vals):
        # Lưu lại thành viên trước khi ghi để tính phạm vi ảnh hưởng
        members_before = {rec.id: rec.th_user_auto_assign_ids.ids for rec in self}

        # Ghi chú log khi thay đổi thành viên
        if 'th_user_auto_assign_ids' in vals:
            for rec in self:
                old_names = ', '.join(rec.th_user_auto_assign_ids.mapped('name'))
                pass

        res = super(ThFeedbackTeam, self).write(vals)

        affected_user_ids = set()
        for rec in self:
            before = set(members_before.get(rec.id, []))
            after = set(rec.th_user_auto_assign_ids.ids)

            # Nếu thay đổi thành viên: tất cả user trước và sau đều bị ảnh hưởng
            if 'th_user_auto_assign_ids' in vals:
                affected_user_ids |= before | after

            # Nếu đổi trưởng nhóm: các thành viên hiện tại bị ảnh hưởng
            if 'th_admin_id' in vals:
                affected_user_ids |= after

            # Ghi log thay đổi thành viên sau khi đã có dữ liệu mới
            if 'th_user_auto_assign_ids' in vals:
                old_names = ', '.join(self.env['res.users'].browse(list(before)).mapped('name'))
                new_names = ', '.join(self.env['res.users'].browse(list(after)).mapped('name'))
                if old_names != new_names:
                    rec.message_post(body=_("Thành viên đội thay đổi: %(old_value)s --> %(new_value)s",
                                            old_value=old_names or '-',
                                            new_value=new_names or '-'))

        if affected_user_ids:
            self._recompute_related_tickets(list(affected_user_ids))

        return res

    def unlink(self):
        # Thu thập các user là thành viên của những team sắp bị xóa
        affected_user_ids = set()
        for rec in self:
            affected_user_ids.update(rec.th_user_auto_assign_ids.ids)

        res = super(ThFeedbackTeam, self).unlink()

        # Sau khi xóa team, recompute lại ticket của các user bị ảnh hưởng
        if affected_user_ids:
            # Gọi qua môi trường vì bản thân record đã bị xóa
            self.env['th.feedback.team']._recompute_related_tickets(list(affected_user_ids))

        return res

    # Check điều kiện trưởng nhóm không được làm thành viên của đội nhóm hiện tại
    @api.constrains('th_admin_id', 'th_user_auto_assign_ids')
    def _th_check_manager_not_member(self):
        for rec in self:
            if rec.th_admin_id and rec.th_admin_id in rec.th_user_auto_assign_ids:
                raise ValidationError("Trưởng nhóm không được chọn làm thành viên dự án.")

    # Check không cho trùng tên đội nhóm
    @api.constrains('name')
    def _th_check_unique_team_name(self):
        for rec in self:
            if self.search_count([('name', '=', rec.name)]) > 1:
                raise ValidationError("Tên đội nhóm phải là duy nhất.")
