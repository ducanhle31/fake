from odoo import api, fields, models, _
from odoo.exceptions import UserError
import pytz
from dateutil.relativedelta import relativedelta

class MailingScheduleWizard(models.TransientModel):
    _name = 'th.mailing.schedule.wizard'
    _description = 'Wizard định giờ gửi mail'

    mailing_id = fields.Many2one('mailing.mailing', string='Chiến dịch mail')
    th_scheduled_date = fields.Datetime(string='Thời gian gửi', required=True)

    def th_action_schedule(self):
        """Lưu thời gian gửi và đặt mailing vào hàng chờ"""
        self.ensure_one()

        # Validate scheduled_date
        if not self.th_scheduled_date:
            raise UserError(_('Vui lòng chọn thời gian gửi.'))

        dt_utc = fields.Datetime.now()
        local_time = dt_utc.astimezone(pytz.timezone("Asia/Ho_Chi_Minh")).replace(tzinfo=None)

        scheduled = self.th_scheduled_date + relativedelta(hours=7)

        if scheduled <= local_time:
            raise UserError(_('Thời gian gửi phải sau thời gian hiện tại.'))

        self.mailing_id.write({
            'th_is_scheduled': True,
            'th_scheduled_date': scheduled,
            'state': 'in_queue',
        })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': _('Chiến dịch mail được lên lịch vào %s') % scheduled,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
