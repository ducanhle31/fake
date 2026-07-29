from odoo import _, fields, models, api, exceptions
import json

class SRMAssignLeadsToTeam(models.TransientModel):
    _name = "srm.assign.leads"
    _description = 'Chia cơ hội'

    th_team_user = fields.Selection(string="Chia cơ hội", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')], default="team")
    th_user_id = fields.Many2many(comodel_name="res.users", string="Cá nhân")
    th_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm")
    th_domain_person_in_charge_wizard = fields.Char(compute="action_domain_th_user_id_wizard")

    @api.onchange('th_team_user')
    def _onchange_team_or_user(self):
        if self.th_team_user == 'team':
            self.th_user_id = False
        if self.th_team_user == 'individual':
            self.th_team_id = False

    def action_share_the_chance(self):
        active_ids = self._context.get('active_ids')
        active_model = self._context.get('active_model')
        records = self.env[active_model].sudo().browse(active_ids)
        th_team_user = self._context.get('th_team_user') or self.th_team_user
        if th_team_user == 'team':
            th_team_id = self._context.get('th_team_id') or self.th_team_id
            member_ids = th_team_id.member_ids.ids
            member_ids.sort()
            index = 0
            if len(member_ids) == 0:
                raise exceptions.UserError(_("Đội/Nhóm '%s' chưa có thành viên. Vui lòng thêm thành viên vào nhóm để thực hiện chức năng này", self.th_team_id.name))
            for active_id in records:
                active_id.write({'th_user_id': member_ids[index]})
                index = (index + 1) % len(member_ids)
        if th_team_user == 'individual':
            user_id = self._context.get('user_id') or self.th_user_id
            index = 0
            for active_id in records:
                active_id.write({'th_user_id': user_id[index]})
                index = (index + 1) % len(user_id)
        if self._context.get('active_model') == 'th.student':
            students = self.env['th.student'].sudo().browse(active_ids)
            if False in students.mapped('th_semester'):
                students.write({'th_semester': '0'})
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    @api.depends('th_user_id')
    def action_domain_th_user_id_wizard(self):
        for rec in self:
            domain = []
            all_members = self.env['th.srm.team'].search([]).mapped('member_ids').ids
            all_leader = self.env['th.srm.team'].search([]).mapped('user_id').ids
            domain.append(('id', 'in', all_members + all_leader))
            rec.th_domain_person_in_charge_wizard = json.dumps(domain)
