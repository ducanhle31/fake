import json

from odoo import models, fields, api, _, Command
from odoo.exceptions import ValidationError


class SrmTeam(models.Model):
    _name = "th.srm.team"
    _description = "Đội chăm sóc"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Tên', required=1)
    user_id = fields.Many2one('res.users', string='Nhóm trưởng', domain=lambda self: [('groups_id', '=', self.env.ref('th_srm.group_srm_manager').id)])
    member_ids = fields.Many2many('res.users', string='Thành viên')
    th_flag = fields.Char(string="Cờ")
    th_parent_id = fields.Many2one('th.srm.team', string='Nhóm cha', domain="[('id', '!=', id)]")
    th_leader_ids = fields.Many2many(comodel_name="res.users", relation="srm_team_leader_rel", string="Danh sách quản lý", compute='_compute_th_leader_ids', store=True, recursive=True)
    domain_member_ids = fields.Char(compute="_compute_domain_member_ids")

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        flag = 0
        for team in res:
            team.th_flag = json.dumps([flag, False])
            team.user_id.sudo().th_manager_of_user_ids = team.user_id.th_manager_of_user_ids + team.th_leader_ids if team.user_id.th_manager_of_user_ids else team.th_leader_ids
            for rec in team.member_ids:
                rec.sudo().th_manager_of_user_ids = rec.th_manager_of_user_ids + team.th_leader_ids if rec.th_manager_of_user_ids else team.th_leader_ids
        return res

    def write(self, vals):
        old_members = self.member_ids
        old_manager = self.user_id
        res = super().write(vals)
        new_members = self.member_ids
        new_manager = self.user_id
        if vals.get('member_ids'):
            # Cho trường hợp thêm thành viên
            if len(new_members) > len(old_members):
                added_member = new_members - old_members
                for rec in added_member:
                    rec.sudo().th_manager_of_user_ids = rec.th_manager_of_user_ids + self.th_leader_ids if rec.th_manager_of_user_ids else self.th_leader_ids
            # Cho trường hợp xóa thành viên
            if len(new_members) < len(old_members):
                removed_members = old_members - new_members
                for member in removed_members:
                    member.sudo().write({'th_manager_of_user_ids': [(3, self.user_id.id)]})

            members_ids = self.member_ids.ids
            members_ids.sort()
            th_flag_dict = json.loads(self.th_flag) if self.th_flag else False
            for th_flag in th_flag_dict:
                member_id = th_flag_dict[1] if th_flag_dict else False
                if not member_id:
                    continue
                if member_id in members_ids:
                    th_flag_dict= [members_ids.index(member_id), member_id]
                    continue
                if len(members_ids) == 0 or max(members_ids) < member_id:
                    flag = 0
                    th_flag_dict = [flag, False]
                    continue
                for index, member in enumerate(members_ids):
                    if member > member_id:
                        th_flag_dict = [index, member]
                        break
            self.th_flag = json.dumps(th_flag_dict)
        # self._compute_again_manager_of_user_id()
        # Cho trường hợp thay đổi đội trưởng
        if vals.get('user_id'):
            for member in self.member_ids:
                member.sudo().write({'th_manager_of_user_ids': [(3, old_manager.id)]})
                member.sudo().write({'th_manager_of_user_ids': [(4, new_manager.id)]})
        return res

    @api.depends('th_parent_id.th_leader_ids', 'user_id', 'member_ids')
    def _compute_th_leader_ids(self):
        for rec in self:
            rec.th_leader_ids = [(5, 0, 0)]
            if rec.user_id:
                rec.th_leader_ids = [Command.link(rec.user_id.id)]
            if rec.th_parent_id:
                rec.th_leader_ids = [Command.link(leader_id.id) for leader_id in rec.th_parent_id.th_leader_ids]

    @api.depends('th_parent_id')
    def _compute_domain_member_ids(self):
        for rec in self:
            domain = []
            if rec.th_parent_id:
                member_of_parent_team = self.env['res.users'].search([('th_manager_of_user_ids', 'in', rec.th_parent_id.user_id.id)])
                domain.append(('id', '=', member_of_parent_team.ids))
            else:
                domain.append(('groups_id', '=', self.env.ref('th_srm.group_srm_user').id))
            rec.domain_member_ids = json.dumps(domain)


    # @api.depends('th_user_id')
    # def _compute_again_manager_of_user_id(self):
    #     for rec in self.env['th.student'].sudo().search([]):
    #         rec.th_manager_of_user_ids = False
    #         if rec.th_user_id:
    #             parent_team = self.env['th.srm.team'].sudo().search([('member_ids', 'in', rec.th_user_id.ids)])
    #             rec.srm_team_id = parent_team.id if parent_team else False
    #             rec.th_manager_of_user_ids = parent_team.mapped('user_id').id
    #     for rec in self.env['th.learning.ticket'].sudo().search([]):
    #         rec.th_manager_of_user_id_learning = False
    #         rec.th_manager_of_create_period_learning = False
    #         if rec.th_user_id:
    #             parent_team_user_id = self.env['th.srm.team'].search(
    #                 ['|', ('member_ids', 'in', rec.th_user_id.ids), ('user_id', '=', rec.th_user_id.id)])
    #             parent_team_create_period = self.env['th.srm.team'].search(
    #                 ['|', ('member_ids', 'in', rec.th_create_period.ids), ('user_id', '=', rec.th_create_period.id)])
    #
    #             rec.th_manager_of_user_id_learning = parent_team_user_id.user_id.id
    #             rec.th_manager_of_create_period_learning = parent_team_create_period.user_id.id
    #     for rec in self.env['th.tuition.ticket'].sudo().search([]):
    #         rec.th_manager_of_user_id = False
    #         rec.th_manager_of_create_period = False
    #         if rec.th_user_id:
    #             parent_team_user_id = self.env['th.srm.team'].search(
    #                 ['|', ('member_ids', 'in', rec.th_user_id.ids), ('user_id', '=', rec.th_user_id.id)])
    #             parent_team_create_period = self.env['th.srm.team'].search(
    #                 ['|', ('member_ids', 'in', rec.th_create_period.ids), ('user_id', '=', rec.th_create_period.id)])
    #             rec.th_manager_of_user_id = parent_team_user_id.user_id.id
    #             rec.th_manager_of_create_period = parent_team_create_period.user_id.id

