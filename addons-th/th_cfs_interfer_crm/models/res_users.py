from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = 'res.users'

    cskh_collaborator_ids = fields.Many2many(
        'res.users', compute='_compute_cskh_collaborator_ids', string='CTV mình quản lý', store=False
    )
    cskh_team_member_ids = fields.Many2many(
        'res.users', compute='_compute_cskh_team_member_ids', string='Thành viên nhóm CSKH', store=False
    )
    th_lead_ids = fields.One2many(
        'crm.lead',
        'user_id',
        string='CRM Lead'
    )

    def _compute_cskh_collaborator_ids(self):
        for user in self:
            teams = self.env['crm.team'].search([('user_id', '=', user.id)])
            ctv_group = self.env.ref('th_cfs_interfer_crm.th_cskh_collaborator')
            ctv_members = teams.mapped('member_ids').filtered(
                lambda u: ctv_group in u.groups_id
            )
            user.cskh_collaborator_ids = ctv_members

    def _compute_cskh_team_member_ids(self):
        for user in self:
            teams = self.env['crm.team'].search([('user_id', '=', user.id)])
            user.cskh_team_member_ids = teams.mapped('member_ids')
