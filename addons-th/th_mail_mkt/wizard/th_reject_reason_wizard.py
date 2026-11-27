from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ThRejectReasonWizard(models.TransientModel):
    _name = 'th.reject.reason.wizard'
    _description = 'Reject Reason Wizard'

    reason = fields.Text(string="Lý do từ chối", required=True)
    th_utm_campaign_id = fields.Many2one('utm.campaign', string='Chiến dịch')

    def action_confirm_reject(self):
        self.ensure_one()
        if not self.reason or not self.reason.strip():
            raise UserError(_("Bạn phải nhập lý do từ chối."))

        if not self.th_utm_campaign_id:
            raise UserError(_("Không xác định được chiến dịch cần từ chối."))

        th_utm_campaign = self.th_utm_campaign_id.sudo()
        user = self.env.user

        # Kiểm tra phân quyền
        if not user.has_group('th_mail_mkt.th_role_th_mail_mkt_team_manager') and \
                not user.has_group('th_mail_mkt.th_role_th_mail_mkt_admin'):
            raise UserError(_("Bạn không có quyền từ chối chiến dịch."))

        th_utm_campaign.write({'th_state': 'rejected'})

        # thông báo cho người tạo chiến dịch bị từ chối
        creator = th_utm_campaign.create_uid
        notification_message = _(
            "<b>Chiến dịch của bạn đã bị từ chối!</b><br/>"
            "Tên chiến dịch: <strong>%s</strong><br/>"
            "Lý do: %s<br/>"
            "Người từ chối: %s"
        ) % (th_utm_campaign.name or '', self.reason, user.name)
        if creator:
            th_utm_campaign.activity_schedule(
                'th_mail_mkt.th_mail_mkt_icon',
                note=notification_message,
                user_id=th_utm_campaign.create_uid.id
            )


        return {'type': 'ir.actions.act_window_close'}
