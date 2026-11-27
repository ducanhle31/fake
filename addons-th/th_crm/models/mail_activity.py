from odoo import fields, models, api, _
from odoo.exceptions import AccessError
from datetime import datetime, timedelta

class MailActivity(models.Model):
    _inherit = "mail.activity"

    th_time_deadline = fields.Float(string="Giờ đến hạn")
    th_datetime_deadline = fields.Datetime(string="Ngày giờ đến hạn", compute="_compute_th_datetime_deadline", store=True)
    th_is_delete_from_summary_act = fields.Boolean(string="Check có phải xóa từ bảng Lịch làm việc không")

    # Tính trường ngày giờ đến hạn (kết hợp ngày đến hạn và giờ đến hạn)
    @api.depends('th_time_deadline', 'date_deadline')
    def _compute_th_datetime_deadline(self):
        for rec in self:
            if rec.date_deadline and rec.th_time_deadline is not None:
                rec.th_datetime_deadline = False
                date_part = datetime.combine(rec.date_deadline, datetime.min.time())
                hours = int(rec.th_time_deadline)
                minutes = int((rec.th_time_deadline - hours) * 60)
                rec.th_datetime_deadline = date_part + timedelta(hours=hours-7, minutes=minutes)
            else:
                rec.th_datetime_deadline = False

    def action_close_dialog(self):
        if self._context.get('active_model') == 'crm.lead' and self._context.get('create_activities'):
            if self.user_id != self.env['crm.lead'].browse(self.res_id).user_id:
                self.user_id = self.env['crm.lead'].browse(self.res_id).user_id.id
            for lead in self._context.get('active_ids')[1:]:
                activity = self.copy()
                activity.res_id = lead
                activity.user_id = self.env['crm.lead'].browse(lead).user_id.id
        return super(MailActivity, self).action_close_dialog()

    # Khi tạo mới 1 lịch làm việc ở cơ hội sẽ tạo 1 bản ghi ở Tổng hợp lịch làm việc (th.summary.activity)
    @api.model
    def create(self, vals):
        activity = super().create(vals)

        if activity.res_model == 'crm.lead':
            activity.env['th.summary.activity'].create({
                'th_activity_id': activity.id,
                'user_id': activity.user_id.id,
                'th_activity_type_id': activity.activity_type_id.id,
                'th_res_model': activity.res_model,
                'th_res_id': activity.res_id,
                'th_res_name': activity.res_name,
                'th_datetime_deadline': activity.th_datetime_deadline,
                'th_summary': activity.summary,
                'th_note': activity.note,
            })

        return activity

    # Khi sửa 1 lịch làm việc ở cơ hội sẽ sửa bản ghi liên quan ở Tổng hợp lịch làm việc (th.summary.activity)
    def write(self, vals):
        res = super().write(vals)
        for activity in self:
            if activity.res_model != 'crm.lead':
                continue
            log_record = self.env['th.summary.activity'].search([
                ('th_activity_id', '=', activity.id)
            ], limit=1)

            if log_record:
                update_vals = {
                    'th_activity_id': activity.id,
                    'user_id': activity.user_id.id,
                    'th_activity_type_id': activity.activity_type_id.id,
                    'th_res_model': activity.res_model,
                    'th_res_id': activity.res_id,
                    'th_res_name': activity.res_name,
                    'th_datetime_deadline': activity.th_datetime_deadline,
                    'th_summary': activity.summary,
                    'th_note': activity.note,
                }
                log_record.write(update_vals)

        return res
    
    def unlink(self):
        restricted_activities = self.filtered(lambda a: a.res_model == 'crm.lead')
        if restricted_activities and not self.env.user.has_group('th_crm.th_group_leader_crm'):
            raise AccessError(_("Bạn không có quyền xóa hoạt động cơ hội CRM."))

        for rec in self:
            if rec.th_is_delete_from_summary_act:
                summary = self.env['th.summary.activity'].search([
                    ('th_activity_id', '=', rec.id)
                ], limit=1)
                if summary:
                    summary.th_activity_id = False
                rec.th_is_delete_from_summary_act = False
            else:
                summary_logs = self.env['th.summary.activity'].search([
                    ('th_activity_id', '=', rec.id)
                ])
                if summary_logs:
                    summary_logs.with_context(from_mail_activity_unlink=True).unlink()

        return super().unlink()

    def _action_done(self, **kwargs):
        for activity in self.filtered(lambda a: a.res_model == 'crm.lead'):
            log = self.env['th.summary.activity'].search([
                ('th_activity_id', '=', activity.id)
            ], limit=1)
            if log:
                note = log.th_note or ""
                if "✅ Hoàn thành" not in note:
                    log.write({
                        'th_note': note + " ✅ Hoàn thành",
                        'state': 'done',
                        'th_datetime_done': fields.Datetime.now(),
                    })
                if log.th_res_model == 'crm.lead' and log.th_res_id:
                    lead = self.env['crm.lead'].browse(log.th_res_id)
                    if lead.exists():
                        lead.message_post(
                            body=f"[{activity.user_id.name}] đã hoàn tất lịch làm việc "
                                 f"[{activity.activity_type_id.name}] vào lúc "
                                 f"{fields.Datetime.context_timestamp(activity, fields.Datetime.now()).strftime('%d/%m/%Y %H:%M')} "
                                 f"- Tổng kết: {log.th_note or ''}"
                        )
                log.write({'th_activity_id': False})
        return super()._action_done(**kwargs)

    @api.model
    def _default_activity_type_for_model(self, model):
        res = super()._default_activity_type_for_model(model)

        if model == 'crm.lead':
            call_type = self.env.ref('mail.mail_activity_data_call', raise_if_not_found=False)
            if call_type and call_type.active:
                return call_type

        return res
