import json

from odoo import api, models, _, fields
from odoo.exceptions import UserError, AccessError


class UtmCampaign(models.Model):
    _inherit = ['utm.campaign', 'mail.thread', 'mail.activity.mixin']
    _name = 'utm.campaign'

    stage_id = fields.Many2one(
        'utm.stage', string='Stage', ondelete='cascade', required=False)
    th_mailing_team_id = fields.Many2one('th.mailing.team', string='Đội nhóm', required=True)
    th_state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('waiting', 'Chờ phê duyệt'),
            ('approved', 'Đang chạy'),
            ('completed', 'Hoàn thành'),
            ('rejected', 'Từ chối'),
        ], string='Trạng thái', default='draft', tracking=True, group_expand='_group_expand_states')
    th_mailing_team_domain = fields.Char(string='Domain đội nhóm', compute='_compute_th_mailing_team_domain')

    # giới hạn đội nhóm khi tạo chiến dịch
    @api.depends('th_mailing_team_id')
    def _compute_th_mailing_team_domain(self):
        user = self.env.user

        # Nhân viên, quản lý tạo chiến dịch chỉ được chọn team của mình
        if user.has_group('th_mail_mkt.th_role_th_mail_mkt_admin'):
            domain = []
        else:
            domain = [
                '|',
                ('th_team_leader_id', '=', user.id),
                ('th_member_ids', 'in', user.id),
            ]

        for record in self:
            record.th_mailing_team_domain = json.dumps(domain)

    def write(self, values):
        res = super().write(values)
        user = self.env.user
        if values.get('th_state') != 'waiting' and not user.has_group('th_mail_mkt.th_role_th_mail_mkt_team_manager') \
                and not user.has_group('th_mail_mkt.th_role_th_mail_mkt_admin'):
            raise UserError(_("Bạn không có quyền thay đổi trạng thái."))
        return res


    def write(self, values):
        res = super().write(values)
        user = self.env.user
        if values.get('th_state') and values.get('th_state') != 'waiting' and not user.has_group('th_mail_mkt.th_role_th_mail_mkt_team_manager') \
                and not user.has_group('th_mail_mkt.th_role_th_mail_mkt_admin'):
            raise UserError(_("Bạn không có quyền thay đổi trạng thái."))
        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('th_state') and vals.get('th_state') != 'draft':
                vals['th_state'] = 'draft'
        rec = super().create(vals_list)
        return rec

    def _group_expand_states(self, states, domain, order):
        return [key for key, val in type(self).th_state.selection]
    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        campaigns_in_domain = self.search(domain)
        existing_stage_ids = campaigns_in_domain.mapped('stage_id').ids
        search_domain = ['|',
                         ('id', 'in', existing_stage_ids),
                         ('th_is_stage_mail', '=', True)]

        return stages.search(search_domain, order=order)

        # Gửi phê duyệt

    def th_action_send_for_approval(self):
        for rec in self:
            if rec.th_state != 'draft':
                raise UserError(_("Chỉ chiến dịch ở trạng thái Draft mới được gửi phê duyệt."))
            rec.th_state = 'waiting'
            rec.message_post(body=_("Chiến dịch đã được gửi phê duyệt."))

        # Phê duyệt

    def th_action_completed(self):
        for rec in self:
            rec.th_state = 'completed'

    def th_action_approve(self):
        for rec in self:
            user = self.env.user
            if not user.has_group('th_mail_mkt.th_role_th_mail_mkt_team_manager') \
                    and not user.has_group('th_mail_mkt.th_role_th_mail_mkt_admin'):
                raise UserError(_("Bạn không có quyền phê duyệt chiến dịch này."))

            rec.th_state = 'approved'

            notification_message = _(
                "Chiến dịch đã được phê duyệt bởi <strong>%s</strong><br/>"
            ) % (user.name or '')
            if user:
                rec.activity_schedule(
                    'th_mail_mkt.th_mail_mkt_icon',
                    note=notification_message,
                    user_id=user.id,
                )


        # Từ chối
    def action_open_reject_wizard(self):
        self.ensure_one()
        return {
            'name': "Nhập lý do từ chối",
            'type': 'ir.actions.act_window',
            'res_model': 'th.reject.reason.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_th_utm_campaign_id': self.id},
        }

