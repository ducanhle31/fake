from odoo import models, fields, api
from datetime import datetime, timedelta
from pytz import timezone, UTC

class SummaryActivity(models.Model):
    _inherit = 'th.summary.activity'

    th_profile_state = fields.Selection([('processing', 'Đang xử lý'), ('processed', 'Đã xử lý'), ('done', 'Hoàn thành')], 'Trạng thái xử lí hồ sơ')

    # Nút mở form hồ sơ ở trong form view lịch làm việc
    def th_action_open_profile(self):
        self.ensure_one()
        return {
                'type': 'ir.actions.act_window',
                'name': 'Xem Hồ sơ',
                'res_model': 'th.student.profile',
                'view_mode': 'form',
                'res_id': self.th_res_id,
                'target': 'new',
            }

    def th_processed_action(self):
        self.ensure_one()
        self.th_profile_state = 'processed'

    def th_processing_action(self):
        self.ensure_one()
        self.th_profile_state = 'processing'

    def th_action_mark_as_done(self):
        for rec in self:
            if rec.th_res_model == 'th.student.profile':
                rec.th_profile_state = 'done'

        super().th_action_mark_as_done()


