from odoo import fields, models, api
from odoo.http import request
import json


class ThCheckInteractWizardCRM(models.TransientModel):
    _name = "th.check.interact.wizard.crm"
    _description = "Kiểm tra tương tác của nhân sự CRM"

    def _domain_crm_th_user_ids(self):
        team = self.env['crm.team'].sudo().search([]).filtered(lambda t: self.env.uid in t.th_leader_ids.ids or self.env.uid in t.user_id.ids)
        if team:
            return ['|','|', ('id', 'in', team.mapped('member_ids').ids),('id', 'in', team.mapped('user_id').ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    def _domain_th_team_ids(self):
        team = self.env['crm.team'].sudo().search([]).filtered(lambda t: self.env.uid in t.th_leader_ids.ids or self.env.uid in t.user_id.ids)
        if team:
            return ['|', ('id', 'in', team.ids), ('id', '=', self.env.uid)]
        else:
            return [('id', '=', self.env.uid)]

    th_team_user = fields.Selection(string="Kiểm tra theo", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')],
                                    default="team")
    th_crm_team_id = fields.Many2one(comodel_name="crm.team", string="Đội nhóm", domain=_domain_th_team_ids)
    th_crm_user_id = fields.Many2one('res.users', string='Nhân sự', domain=_domain_crm_th_user_ids)
    th_start_date = fields.Date('Ngày Bắt Đầu', required=True)
    th_end_date = fields.Date('Ngày Kết Thúc')
    # th_mail_mess_ids = fields.Many2many(comodel_name='mail.message', string='Ghi chú')
    th_message_ids = fields.One2many(comodel_name="th.message.wizard.crm", inverse_name="th_check_interact_id", string="Lịch sử")
    th_number_of_interactive = fields.Integer('Số lượng tương tác')

    @api.onchange('th_start_date','th_end_date','th_crm_user_id', 'th_crm_team_id')
    def get_user_notifications(self):
        domain_custom = [
            ('is_internal', '=', False),
            ('message_type', '=', 'comment'),
            ('create_uid', '=', self.th_crm_user_id.id),
            ('model', '=', 'crm.lead'),
        ]
        if self.th_start_date and self.th_end_date:
            if self.th_crm_user_id:
                mail_message = self.env['mail.message'].sudo().search(domain_custom)
                datas = mail_message.sudo().filtered(lambda rec: rec.create_date.date() >= self.th_start_date and rec.create_date.date() <= self.th_end_date)
                self.th_message_ids = False
                vals = [{'th_check_interact_id': self.id, 'th_date': item.create_date, 'name': item.display_name,
                         'th_description': item.description, 'th_lognote_creator': item.create_uid.id} for item in datas]
                self.env['th.message.wizard.crm'].sudo().create(vals)
                self.th_number_of_interactive = len(datas)
                # self.write({"th_mail_mess_ids": [(6, 0, datas.ids)]})
            elif self.th_crm_team_id:
                mail_message = self.env['mail.message'].sudo().search(
                    [('is_internal', '=', False), ('message_type', '=', 'comment'),
                     '|', ('create_uid', 'in', self.th_crm_team_id.member_ids.ids), ('create_uid', 'in', self.th_crm_team_id.user_id.ids), ('model', '=', 'crm.lead')])
                datas = mail_message.sudo().filtered(lambda
                                                         rec: rec.create_date.date() >= self.th_start_date and rec.create_date.date() <= self.th_end_date)
                self.th_message_ids = False
                vals = [{'th_check_interact_id': self.id, 'th_date': item.create_date, 'name': item.display_name,
                         'th_description': item.description, 'th_lognote_creator': item.create_uid.id} for item in datas]
                self.env['th.message.wizard.crm'].sudo().create(vals)
                self.th_number_of_interactive = len(datas)

    @api.onchange('th_team_user')
    def _onchange_team_or_user(self):
        if self.th_team_user == 'team':
            self.th_crm_user_id = False
        if self.th_team_user == 'individual':
            self.th_crm_team_id = False
        self.th_start_date = False
        self.th_end_date = False


class ThMessageWizardCRM(models.TransientModel):
    _name = "th.message.wizard.crm"
    _description = "Lịch sử "

    name = fields.Char(string="Cơ hội")
    th_description = fields.Char(string="Mô tả")
    th_check_interact_id = fields.Many2one(comodel_name="th.check.interact.wizard.crm")
    th_date = fields.Datetime('Ngày')
    th_lognote_creator = fields.Many2one('res.users', string='Người Lognote')

    @api.model_create_multi
    def create(self, vals_list):
        # Add code here
        return super(ThMessageWizardCRM, self).create(vals_list)