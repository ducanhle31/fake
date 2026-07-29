from lxml import html

from odoo import fields, models, api
from odoo.exceptions import UserError
from odoo.http import request
import json

class ThCheckInteractWizardSRM(models.TransientModel):
    _name = "th.check.interact.wizard"
    _description = "Kiểm tra tương tác của nhân sự"

class ThCheckInteractWizard(models.TransientModel):
    _inherit = "th.check.all.interact.wizard"
    _description = "Kiểm tra tương tác của nhân sự"

    def _domain_th_srm_user_ids(self):
        team = self.env['th.srm.team'].sudo().search([]).filtered(lambda t: self.env.uid in t.th_leader_ids.ids)
        if team:
            return ['|', ('id', 'in', team.mapped('member_ids').ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    def _domain_th_srm_team_ids(self):
        team = self.env['th.srm.team'].sudo().search([]).filtered(lambda t: self.env.uid in t.th_leader_ids.ids)
        if team:
            return ['|', ('id', 'in', team.ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    th_team_user = fields.Selection(string="Kiểm tra theo", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')],
                                    default="team")
    th_srm_user_id = fields.Many2one('res.users', string='Nhân sự', domain=_domain_th_srm_user_ids)
    th_srm_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm", domain=_domain_th_srm_team_ids)
    # th_mail_mess_ids = fields.Many2many(comodel_name='mail.message', string='Ghi chú')
    th_member_domain = fields.Char(compute="_compute_member_ids_domain")
    th_keyword = fields.Char(string="Từ khóa")

    def action_open_srm_lognote_list(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Danh sách Lognote',
            'view_mode': 'tree,pivot',
            'res_model': 'th.staff.interact.log',
            'domain': self._get_domain_for_srm_lognote(),
            'context': {'create': False, 'edit': False, 'delete': False},
            'views': [
                (self.env.ref('th_srm.view_th_srm_staff_interact_log_tree').id, 'tree'),
                (self.env.ref('th_setup_parameters.th_staff_interact_log_view_pivot').id, 'pivot'),
            ],
        }

    def _get_domain_for_srm_lognote(self):
        domain = [
            ('model', '=', 'th.student'),
        ]
        if self.th_keyword:
            domain.append(('body_text', 'ilike', self.th_keyword))

        if self.th_team_user == 'individual' and self.th_srm_user_id:
            domain.append(('user_id', '=', self.th_srm_user_id.id))
        elif self.th_team_user == 'team' and self.th_srm_team_id:
            user_ids = self.th_srm_team_id.member_ids.ids + self.th_srm_team_id.user_id.ids
            domain.append(('user_id', 'in', user_ids))

        return domain


class ThMessageWizard(models.TransientModel):
    _inherit = "th.all.message.wizard"
    _description = "Lịch sử"

    short_description = fields.Char(string="Mô tả Ngắn", compute="_compute_short_description")
    th_log_note_id = fields.Many2one('mail.message', string="Log Note")
    th_student_id = fields.Many2one('th.student', string='Sinh Viên')
    th_student_display_url = fields.Char(string="Sinh viên", compute="_compute_th_student_display_url")

    @api.depends('th_student_id')
    def _compute_th_student_display_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        for record in self:
            if record.th_student_id:
                student_name = record.sudo().th_student_id.display_name
                student_url = f"{base_url}/web#id={record.th_student_id.id}&model=th.student&view_type=form"
                record.th_student_display_url = f'<a href="{student_url}" target="_blank">{student_name}</a>'
            else:
                record.th_student_display_url = ""

    @api.depends('th_description')
    def _compute_short_description(self):
        for record in self:
            record.short_description = (record.th_description[:50] + '...') if len(
                record.th_description) > 50 else record.th_description

    @api.model_create_multi
    def create(self, vals_list):
        # Add code here
        return super(ThMessageWizard, self).create(vals_list)

