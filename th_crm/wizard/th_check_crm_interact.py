from odoo import fields, models, api
from odoo.http import request
import json
from lxml import html

class ThCheckAllInteractWizard(models.TransientModel):
    _inherit = "th.check.all.interact.wizard"

    th_team_user = fields.Selection(string="Kiểm tra theo", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')],
                                    default="team", required=True)
    th_crm_team_id = fields.Many2one('crm.team', string="Đội nhóm", domain=lambda self: self._domain_th_team_ids(), required=False)
    th_crm_user_id = fields.Many2one('res.users', string='Nhân sự', domain=lambda self: self._domain_crm_th_user_ids(),
                                     required=False)

    def _domain_crm_th_user_ids(self):
        """ Domain lấy danh sách nhân sự trong đội nhóm """
        team = self.env['crm.team'].sudo().search([]).filtered(
            lambda t: self.env.uid in t.th_leader_ids.ids or self.env.uid in t.user_id.ids)
        if team:
            return ['|', '|', ('id', 'in', team.mapped('member_ids').ids), ('id', 'in', team.mapped('user_id').ids),
                    ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    def _domain_th_team_ids(self):
        """ Domain lấy danh sách đội nhóm của user """
        team = self.env['crm.team'].sudo().search([]).filtered(
            lambda t: self.env.uid in t.th_leader_ids.ids or self.env.uid in t.user_id.ids)
        if team:
            return ['|', ('id', 'in', team.ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    def action_open_lognote_list(self):
        """ Mở list view lognote CRM từ bảng tối ưu theo điều kiện đã chọn"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách Lognote',
            'view_mode': 'tree',
            'res_model': 'th.staff.interact.log',
            'domain': self._get_domain_for_lognote(),
            'context': {'create': False, 'edit': False, 'delete': False},
            'view_id': self.env.ref('th_setup_parameters.th_staff_interact_log_view_tree').id,
        }

    def _get_domain_for_lognote(self):
        """ Lấy domain cho list view (bỏ lọc theo ngày) """
        domain = [('model', '=', 'crm.lead')]
        if self.th_team_user == 'individual' and self.th_crm_user_id:
            domain.append(('user_id', '=', self.th_crm_user_id.id))
        elif self.th_team_user == 'team' and self.th_crm_team_id:
            team_user_ids = self.th_crm_team_id.member_ids.ids + self.th_crm_team_id.user_id.ids
            if team_user_ids:
                domain.append(('user_id', 'in', team_user_ids))
        return domain

class ThMessageWizardCRM(models.TransientModel):
    _inherit = "th.all.message.wizard"

    name = fields.Char(string="Cơ hội")
    th_description = fields.Char(string="Mô tả")
    th_date = fields.Datetime('Ngày')
    th_lognote_creator = fields.Many2one('res.users', string='Người Lognote')

    @api.model_create_multi
    def create(self, vals_list):
        # Add code here
        return super(ThMessageWizardCRM, self).create(vals_list)
