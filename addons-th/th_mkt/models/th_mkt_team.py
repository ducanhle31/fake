from odoo import models, fields, api
import json

class MktTeam(models.Model):
    _name = "th.mkt.team"
    _description = "Mkt team"
    _rec_name = "complete_name"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên đội/nhóm', required=True, store=True)
    complete_name = fields.Char(compute="_compute_complete_name", store=True, string="Tên đội/nhóm đầy đủ", recursive=True)
    th_description = fields.Text(string="Mô tả", store=True)
    th_manager_id = fields.Many2one(comodel_name="res.users", string="Quản lý", domain=lambda self: [('id', 'in', self.env.ref("th_mkt.group_mkt_user").users.ids)], store=True)
    th_member_ids = fields.Many2many(comodel_name="res.users", string="Thành viên")
    th_parent_id = fields.Many2one(comodel_name='th.mkt.team', string='Đội/nhóm cha', domain="[('id', '!=', id)]")
    color = fields.Integer(string='Color')

    # Hàm đặt tên đội theo cấp
    @api.depends("name", "th_parent_id", "th_parent_id.complete_name")
    def _compute_complete_name(self):
        for rec in self:
            if rec.th_parent_id and rec.th_parent_id.complete_name:
                rec.complete_name = "%s / %s" % (rec.th_parent_id.complete_name, rec.name)
            else:
                 rec.complete_name = rec.name

    # Hàm tính domain lọc thành viên theo trưởng nhóm & nhóm cha
    @api.depends("th_parent_id", "th_manager_id")
    def _compute_domain_parent_members(self):
        for rec in self:
            domain = []
            if rec.th_manager_id:
                domain.append(('id', '!=', rec.th_manager_id.id))
            if rec.th_parent_id and rec.th_parent_id.th_member_ids:
                domain.append(('id', 'in', rec.th_parent_id.th_member_ids.ids))
            rec.domain_parent_members = json.dumps(domain)
    domain_parent_members = fields.Char(compute=_compute_domain_parent_members)


