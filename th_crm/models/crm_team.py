from uuid import uuid4

from odoo import models, fields, api, _, exceptions, Command
import json

from odoo.exceptions import ValidationError


class CrmTeam(models.Model):
    _inherit = 'crm.team'

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    th_flag = fields.Char(string="Cờ")
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường học")
    th_is_ccs = fields.Boolean(string="Chăm sóc khách hàng", help="Là đội chăm sóc khách hàng")
    th_parent_id = fields.Many2one(comodel_name="crm.team", string="Nhóm cha", domain="[('id', '!=', id)]")
    th_leader_ids = fields.Many2many(comodel_name="res.users", relation="crm_team_leader_rel", string="Danh sách quản lý", compute='_compute_th_leader_ids', store=True, recursive=True)
    th_parent_user_id = fields.Many2one(comodel_name="res.users", string="Trưởng nhóm của nhóm cha", related="th_parent_id.user_id", readonly=True)
    th_parent_member_ids = fields.Many2many(comodel_name="res.users", relation='th_parent_member_ref',
                                            column1="th_team_id", column2="th_user_id",
                                            string="Thành viên của nhóm cha", related="th_parent_id.member_ids",
                                            readonly=True)
    domain_manager_id = fields.Char(string="Quản lý", compute="_compute_domain_manager_id")
    domain_member_ids = fields.Char(string="Thành viên của đội cha", compute="_compute_domain_manager_id")
    th_team_b2b_id = fields.Integer('Id team B2B')
    th_uuid = fields.Char(string="UUID", copy=False, index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        res = super().create(vals_list)
        flag = 0
        manager = False
        for team in res:
            (team.member_ids + team.user_id).write({'th_manager_crm_ids': [(4, man.id) for man in team.th_leader_ids + team.user_id]})
            team.th_flag = json.dumps({'unknown': [flag, False]})
        
        # Lấy danh sách thành viên + trưởng nhóm
        affected_user_ids = (
            res.mapped('user_id').ids
            + res.mapped('member_ids').ids
        )
        # Logic cập nhật đội nhóm trong lead nếu thay đổi thành viên + leader trong nhóm
        # Áp dụng Queue Job để cập nhật đội nhóm trong lead
        for user_id in affected_user_ids:
            self.env['crm.lead'].with_delay(
                channel='root.operation',
                description=f'Cập nhật đội CRM trên cơ hội của user {user_id}'
            ).th_sync_team_crm_user_ids_by_users([user_id])

        return res

    def write(self, vals):
        # Lấy danh sách thành viên + trưởng nhóm trước đó
        old_user_ids = self.mapped('user_id').ids if 'user_id' in vals else []
        old_member_ids = self.mapped('member_ids').ids if 'member_ids' in vals else []

        for rec in self:
            user_id = rec.user_id
            member_ids = rec.member_ids
        res = super().write(vals)
        if vals.get('member_ids'):
            members_ids = self.member_ids.ids
            members_ids.sort()
            th_flag_dict = json.loads(self.th_flag) if self.th_flag else {'unknown': [0, False]}
            for th_flag in th_flag_dict:
                member_id = th_flag_dict.get(f'{th_flag}')[1] if th_flag_dict else False
                if not member_id:
                    continue
                if member_id in members_ids:
                    th_flag_dict[f'{th_flag}'] = [members_ids.index(member_id), member_id]
                    continue
                if len(members_ids) == 0 or max(members_ids) < member_id:
                    flag = 0
                    th_flag_dict[f'{th_flag}'] = [flag, False]
                    continue
                for index, member in enumerate(members_ids):
                    if member > member_id:
                        th_flag_dict[f'{th_flag}'] = [index, member]
                        break
            self.th_flag = json.dumps(th_flag_dict)
        if 'member_ids' in vals or 'user_id' in vals:
            for rec in self:
                rec.member_ids.write({'th_manager_crm_ids': [(4, man.id) for man in rec.th_leader_ids + rec.user_id]})
                rec.user_id.write({'th_manager_crm_ids': [(4, man.id) for man in rec.th_leader_ids]})
                if rec.user_id != user_id:
                    rec.member_ids.write({'th_manager_crm_ids': [(3, user_id.id)] + [(4, man.id) for man in rec.th_leader_ids + rec.user_id]})
                if (member_ids - rec.member_ids):
                    (member_ids - rec.member_ids).write({'th_manager_crm_ids': [(3, user_id.id)]})

            # Lấy danh sách thành viên + leader trước và sau thay đổi
            affected_user_ids = list(set(
                old_user_ids
                + old_member_ids
                + self.mapped('user_id').ids
                + self.mapped('member_ids').ids
            ))
            # Logic cập nhật đội nhóm trong lead nếu thay đổi thành viên + leader trong nhóm
            # Áp dụng Queue Job để cập nhật đội nhóm trong lead
            for user_id in affected_user_ids:
                self.env['crm.lead'].with_delay(
                    channel='root.operation',
                    description=f'Cập nhật đội CRM trên cơ hội của user {user_id}'
                ).th_sync_team_crm_user_ids_by_users([user_id])
        
        return res

    def unlink(self):
        # Lấy danh sách thành viên + leader
        affected_user_ids = list(set(
            self.mapped('user_id').ids
            + self.mapped('member_ids').ids
        ))
        for rec in self:
            (rec.member_ids + rec.user_id).write({'th_manager_crm_ids': [(3, man.id) for man in rec.th_leader_ids + rec.user_id]})
        res = super().unlink()

        # Logic cập nhật đội nhóm trong lead nếu thay đổi thành viên + leader trong nhóm
        # Áp dụng Queue Job để cập nhật đội nhóm trong lead
        for user_id in affected_user_ids:
            self.env['crm.lead'].with_delay(
                channel='root.operation',
                description=f'Cập nhật đội CRM trên cơ hội của user {user_id}'
            ).th_sync_team_crm_user_ids_by_users([user_id])
        return res

    def action_assign_leads(self, lead_id):
        for rec in self:
            result = dict.fromkeys(self.ids, self.env['res.users'])
            member_ids = self.member_ids.ids
            member_ids.sort()
            if len(member_ids) == 0:
                raise exceptions.UserError(_("Đội/Nhóm '%s' chưa có thành viên. Vui lòng thêm thành viên vào nhóm để thực hiện chức năng này", self.name))
            flag = 0
            th_flag = json.loads(self.th_flag) if self.th_flag else {'unknown': [0, False]}
            if not lead_id.th_channel_id:
                flag = th_flag.get('unknown')[0]
            else:
                if not th_flag.get(f'{lead_id.th_channel_id.id}'):
                    th_flag[f'{lead_id.th_channel_id.id}'] = [flag, False]
                flag = th_flag.get(f'{lead_id.th_channel_id.id}')[0]
            result[self.id] = self.env['res.users'].browse(member_ids[flag])
            flag = (flag + 1) % len(member_ids)
            if not lead_id.th_channel_id:
                th_flag['unknown'] = [flag, member_ids[flag]]
            else:
                th_flag[f'{lead_id.th_channel_id.id}'] = [flag, member_ids[flag]]
            self.th_flag = json.dumps(th_flag)
            return result

    @api.depends('user_id', 'th_parent_id', 'th_parent_id.th_leader_ids')
    def _compute_th_leader_ids(self):
        for rec in self:
            rec.th_leader_ids = False
            if rec.user_id:
                rec.th_leader_ids = [Command.link(leader_id.id) for leader_id in rec.th_parent_id.th_leader_ids] + [Command.link(rec.user_id.id)] if rec.th_parent_id and rec.user_id else [Command.set([rec.user_id.id])] if rec.user_id else False

    @api.depends('th_parent_id')
    def _compute_domain_manager_id(self):
        for rec in self:
            domain_user = [('groups_id', 'in', rec.env.ref('th_crm.th_group_leader_crm').ids), ('share', '=', False)]
            domain_member = [('groups_id', 'in', rec.env.ref('th_crm.th_group_user_crm').ids), ('share', '=', False)]
            if rec.th_parent_id:
                domain_user = ['|', ('id', '=', rec.th_parent_user_id.id), ('id', 'in', rec.th_parent_member_ids.ids),
                          ('groups_id', 'in', rec.env.ref('th_crm.th_group_leader_crm').ids),
                          ('share', '=', False)]
                domain_member = [('id', 'in', rec.th_parent_member_ids.ids)]
            rec.domain_manager_id = json.dumps(domain_user)
            rec.domain_member_ids = json.dumps(domain_member)
