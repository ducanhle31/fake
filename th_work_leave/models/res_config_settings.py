from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import date, datetime, timedelta


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    th_late_att_noti = fields.Boolean(string='Send notifications for forgotten check-in/out')
    th_att_notify_interval = fields.Integer(string='Attendance notify interval')
    th_hr_manager_id = fields.Many2one('hr.employee', related='company_id.th_hr_manager_id', readonly=False,
                                       string="HR Manager")
    schedule_attendance_downloads = fields.Boolean(string="Lên lịch tải xuống",
                                                   config_parameter='th_work_leave.schedule_downloads',
                                                   default=False)
    schedule_time_interval = fields.Integer(string="Khoảng thời gian",
                                            config_parameter='th_work_leave.schedule_time_interval',
                                            default=1)
    schedule_time_period = fields.Selection(selection=[('hours', 'Tiếng'), ('days', 'Ngày')],
                                            string="Giai đoạn",
                                            config_parameter='th_work_leave.schedule_time_period',
                                            default='days')

    def set_values(self):
        super().set_values()
        self.env['ir.config_parameter'].set_param('th_late_att_noti', self.th_late_att_noti)
        self.env['ir.config_parameter'].set_param('th_att_notify_interval', self.th_att_notify_interval)
        if self.schedule_attendance_downloads:
            self.env.ref('th_work_leave.th_cron_schedule_attendance_action').write({
                'active': True,
                'interval_type': self.schedule_time_period,
                'interval_number': self.schedule_time_interval,
                'nextcall': fields.datetime.now() + timedelta(
                    hours=self.schedule_time_interval) if self.schedule_time_period == 'hours' else fields.datetime.now() + timedelta(
                    days=self.schedule_time_interval)
            })
        else:
            self.env.ref('th_work_leave.th_cron_schedule_attendance_action').write({'active': False})

    @api.model
    def get_values(self):
        res = super().get_values()
        res.update(th_late_att_noti=self.env['ir.config_parameter'].sudo().get_param('th_late_att_noti'),
                   th_att_notify_interval=self.env['ir.config_parameter'].sudo().get_param('th_att_notify_interval'))
        return res

    @api.constrains('th_att_notify_interval')
    def _validate_config_attendance_value(self):
        for rec in self:
            if not rec.th_late_att_noti:
                return
            if rec.th_att_notify_interval <= 0:
                raise ValidationError(_('Invalid notify interval, number of day must be positive number!'))
