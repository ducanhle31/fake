from odoo import fields, models, _, api, exceptions, Command
from odoo.exceptions import ValidationError
import json


class CcsTeam(models.Model):
    _name = "ccs.team"
    _description = "Đội/Nhóm"

    name = fields.Char('Tên đội/nhóm', required=True)
    user_id = fields.Many2one(comodel_name="res.users", string="Trưởng nhóm")
    member_ids = fields.Many2many(comodel_name="res.users", string="Thành viên")
    active = fields.Boolean(string="Kích hoạt", default=True)
    company_id = fields.Many2one(comodel_name="res.company", string="Công ty")
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường học")
    th_is_ccs = fields.Boolean(string="Chăm sóc khách hàng", help="Là đội chăm sóc khách hàng")
    th_parent_id = fields.Many2one(comodel_name="ccs.team", string="Nhóm cha", domain="[('id', '!=', id)]")
    th_leader_ids = fields.Many2many(comodel_name="res.users", relation="ccs_team_leader_rel",
                                     string="Danh sách quản lý", compute='_compute_th_leader_ids', store=True,
                                     recursive=True)
    th_parent_user_id = fields.Many2one(comodel_name="res.users", string="Trưởng nhóm của nhóm cha",
                                        related="th_parent_id.user_id", readonly=True)
    th_parent_member_ids = fields.Many2many(comodel_name="res.users", relation='th_parent_member_ref',
                                            column1="th_team_id", column2="th_user_id",
                                            string="Thành viên của nhóm cha", related="th_parent_id.member_ids",
                                            readonly=True)
    domain_manager_id = fields.Char(string="Quản lý", compute="_compute_domain_manager_id")
    domain_member_ids = fields.Char(string="Thành viên của đội cha", compute="_compute_domain_manager_id")

    @api.depends('user_id', 'th_parent_id', 'th_parent_id.th_leader_ids')
    def _compute_th_leader_ids(self):
        for rec in self:
            rec.th_leader_ids = False
            if rec.user_id:
                rec.th_leader_ids = [Command.link(leader_id.id) for leader_id in rec.th_parent_id.th_leader_ids] + [
                    Command.link(rec.user_id.id)] if rec.th_parent_id and rec.user_id else [
                    Command.set([rec.user_id.id])] if rec.user_id else False

    @api.depends('th_parent_id')
    def _compute_domain_manager_id(self):
        for rec in self:
            domain_user = [('groups_id', 'in', rec.env.ref('th_cfs_interfer_crm.th_cskh_leader').ids), ('share', '=', False)]
            domain_member = [('groups_id', 'in', rec.env.ref('th_cfs_interfer_crm.th_cskh_collaborator').ids), ('share', '=', False)]
            if rec.th_parent_id:
                domain_user = ['|', ('id', '=', rec.th_parent_user_id.id), ('id', 'in', rec.th_parent_member_ids.ids),
                               ('groups_id', 'in', rec.env.ref('th_cfs_interfer_crm.th_cskh_leader').ids),
                               ('share', '=', False)]
                domain_member = [('id', 'in', rec.th_parent_member_ids.ids)]
            rec.domain_manager_id = json.dumps(domain_user)
            rec.domain_member_ids = json.dumps(domain_member)
