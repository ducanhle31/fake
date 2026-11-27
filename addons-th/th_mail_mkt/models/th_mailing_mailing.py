import json
from datetime import timedelta, timezone
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import pytz

class Mailing(models.Model):
    _inherit = 'mailing.mailing'

    th_ownership_unit_id = fields.Many2one(
        'th.ownership.unit',
        string='Đơn vị sở hữu'
    )
    th_contact_list_domain = fields.Char(string='Domain danh sách gửi mail', compute='_compute_th_contact_list_domain')
    th_total_contact_count = fields.Integer(string="Số lượng mail đã gửi", tracking=True)
    mail_server_id = fields.Many2one(
        'ir.mail_server',
        string='Mail Server',
        tracking=True,
    )
    th_team_id = fields.Many2one('th.mailing.team', string='Nhóm gửi mail', readonly=True)
    # Custom fields for scheduled sending
    th_is_scheduled = fields.Boolean(string='Lên lịch gửi', default=False, tracking=True)
    th_scheduled_date = fields.Datetime(string='Thời gian gửi', tracking=True)

    @api.model
    def default_get(self, fields_list):
        """
        Ghi đè default_get để tự động điền máy chủ gửi mail và đơn vị sở hữu
        từ thông tin nhóm của người dùng hiện tại
        """
        vals = super(Mailing, self).default_get(fields_list)

        mailing_team = self._get_mailing_team_for_user(self.env.user.id)
        if not mailing_team or not mailing_team.th_mail_server_id:
            raise UserError(
                _("Chưa có cấu hình máy chủ gửi mail cho đội nhóm của bạn. "
                  "Vui lòng liên hệ quản trị viên.")
            )

        if 'mail_server_id' in fields_list:
            vals['mail_server_id'] = mailing_team.th_mail_server_id.id
        if 'th_ownership_unit_id' in fields_list:
            vals['th_ownership_unit_id'] = mailing_team.th_ownership_unit_id.id
        if 'th_team_id' in fields_list:
            vals['th_team_id'] = mailing_team.id

        return vals

    def _get_mailing_team_for_user(self, user_id):
        """
        Hàm phụ để tìm mailing team của một user
        Dùng chung cho default_get và onchange
        """
        if not user_id:
            return self.env['th.mailing.team']

        # Tìm nhóm mà user là thành viên
        team = self.env['th.mailing.team'].search([
            ('th_member_ids', 'in', [user_id])
        ], limit=1)

        if not team:
            # Tìm nhóm mà user là trưởng nhóm
            team = self.env['th.mailing.team'].search([
                ('th_team_leader_id', '=', user_id)
            ], limit=1)

        return team

    @api.onchange('user_id')
    def _onchange_user_id(self):
        """
        Cập nhật máy chủ gửi mail và đơn vị sở hữu khi user_id thay đổi
        """
        self.contact_list_ids = False
        if not self.user_id:
            self.mail_server_id = False
            self.th_ownership_unit_id = False
            return

        team = self._get_mailing_team_for_user(self.user_id.id)
        if not team or not team.th_mail_server_id:
            self.mail_server_id = False
            self.th_ownership_unit_id = False
            return {
                'warning': {
                    'title': _("Cảnh báo"),
                    'message': _("Chưa có cấu hình máy chủ gửi mail cho đội nhóm của bạn.")
                }
            }

        self.mail_server_id = team.th_mail_server_id.id
        self.th_ownership_unit_id = team.th_ownership_unit_id.id
        self.th_team_id = team.id

    @api.constrains('user_id')
    def _check_user_id(self):
        """
        Chặn lưu khi user_id không hợp lệ
        """
        for record in self:
            if record.user_id:
                team = record._get_mailing_team_for_user(record.user_id.id)
                if not team or not team.th_mail_server_id:
                    raise UserError(
                        _("Chưa có cấu hình máy chủ gửi mail cho đội nhóm của bạn. "
                          "Vui lòng liên hệ quản trị viên.")
                    )

    # domain cho contact_list_ids dựa trên user_id
    @api.depends('user_id')
    def _compute_th_contact_list_domain(self):
        for record in self:
            if record.user_id:
                team = record._get_mailing_team_for_user(record.user_id.id)
                if team and team.th_ownership_unit_id:
                    lists = self.env['mailing.list'].search([
                        ('th_ownership_unit_id', '=', team.th_ownership_unit_id.id),
                        ('th_team_id', '=', team.id)
                    ])
                    record.th_contact_list_domain = json.dumps([('id', 'in', lists.ids)])
                else:
                    record.th_contact_list_domain = json.dumps([])
            else:
                record.th_contact_list_domain = json.dumps([])

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            user_id = vals.get('user_id') or self.env.user.id
            team = self._get_mailing_team_for_user(user_id)
            if team:
                vals['mail_server_id'] = team.th_mail_server_id.id
                vals['th_ownership_unit_id'] = team.th_ownership_unit_id.id

        return super(Mailing, self).create(vals_list)

    def write(self, vals):
        if 'user_id' in vals:
            team = self._get_mailing_team_for_user(vals['user_id'])
            if team:
                vals['mail_server_id'] = team.th_mail_server_id.id
                vals['th_ownership_unit_id'] = team.th_ownership_unit_id.id

        return super(Mailing, self).write(vals)

    # ghi log số lượng contact khi gửi mail
    def action_launch(self):
        for record in self:
            total_contact = sum(record.contact_list_ids.mapped('contact_count'))
            record.th_total_contact_count = total_contact

            remaining_recipients = record._get_remaining_recipients()
            if not remaining_recipients:
                raise UserError(_('There are no recipients selected.'))

            record.action_send_mail(res_ids=remaining_recipients)

            record.write({
                'state': 'done',
                'sent_date': fields.Datetime.now(),
                'schedule_type': 'now',
            })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Đã gửi thành công chiến dịch email.'),
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }

    def th_action_schedule(self):
        """Mở wizard định giờ gửi mail"""
        self.ensure_one()
        return {
            'name': _('Định giờ gửi mail'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'th.mailing.schedule.wizard',
            'target': 'new',
            'context': {'default_mailing_id': self.id},
        }

    def th_action_send_scheduled(self):
        """Gửi mail theo lịch đã định"""
        for record in self:
            # Kiểm tra recipients
            remaining_recipients = record._get_remaining_recipients()
            if not remaining_recipients:
                raise UserError(_('Không có người nhận được chọn.'))

            # Log số lượng contact
            total_contact = sum(record.contact_list_ids.mapped('contact_count'))
            record.th_total_contact_count = total_contact

            # Gửi mail
            record.action_send_mail(res_ids=remaining_recipients)

            # Cập nhật trạng thái
            record.write({
                'state': 'done',
                'sent_date': fields.Datetime.now(),
                'th_is_scheduled': False,
                'th_scheduled_date': None,
            })

        return True

    @api.model
    def th_cron_send_scheduled_mails(self):
        """Cron job để gửi mail lên lịch"""
        dt_utc = fields.Datetime.now()  # UTC 0
        local_time = dt_utc.astimezone(pytz.timezone("Asia/Ho_Chi_Minh")).replace(tzinfo=None)

        scheduled_mailings = self.search([
            ('th_is_scheduled', '=', True),
            ('th_scheduled_date', '<=', local_time),
            ('state', '!=', 'done'),
        ])

        for mailing in scheduled_mailings:
            try:
                mailing.th_action_send_scheduled()
            except Exception as e:
                raise UserError(str(e))

        return True


