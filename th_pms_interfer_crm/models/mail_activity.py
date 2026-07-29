from odoo import fields, models, api, _
from odoo.exceptions import AccessError
from datetime import datetime


class MailActivity(models.Model):
    _inherit = "mail.activity"


    def _default_user_id_profile(self):
        res_model = self.env.context.get("default_res_model")
        if res_model != 'th.student.profile':
            return self.env.user
        res_id = self.env.context.get("default_res_id")
        profile = self.env['th.student.profile'].search([('id', '=', res_id)])
        us = self.env["res.users"].search([("id", "=", profile.th_lead_id.user_id.id)])
        return us


    user_id_profile = fields.Many2one(
        'res.users', 'Phân công cho',
        default=_default_user_id_profile,
        index=True, required=True)

    # Khi tạo mới 1 lịch làm việc ở hồ sơ sẽ tạo 1 bản ghi ở Tổng hợp lịch làm việc (th.summary.activity)
    @api.model
    def create(self, vals):
        activity = super().create(vals)

        if activity.res_model == 'th.student.profile':
            activity.env['th.summary.activity'].create({
                'th_activity_id': activity.id,
                'user_id': activity.user_id_profile.id,
                'th_activity_type_id': activity.activity_type_id.id,
                'th_profile_state': 'processing',
                'th_res_model': activity.res_model,
                'th_res_id': activity.res_id,
                'th_res_name': activity.res_name,
                'th_datetime_deadline': activity.th_datetime_deadline,
                'th_summary': activity.summary,
                'th_note': activity.note,
            })

        return activity



    @api.model
    def _default_activity_type_for_model(self, model):
        res = super()._default_activity_type_for_model(model)

        if model == 'th.student.profile':
            call_type = self.env.ref('th_pms.th_student_profile_not_enough', raise_if_not_found=False)
            if call_type and call_type.active:
                return call_type

        return res

    # Khi sửa 1 lịch làm việc ở cơ hội sẽ sửa bản ghi liên quan ở Tổng hợp lịch làm việc (th.summary.activity)
    def write(self, vals):
        res = super().write(vals)
        for activity in self:
            if activity.res_model != 'th.student.profile':
                continue
            log_record = self.env['th.summary.activity'].search([
                ('th_activity_id', '=', activity.id)
            ], limit=1)

            if log_record:
                update_vals = {
                    'th_activity_id': activity.id,
                    'user_id': activity.user_id_profile.id,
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
        restricted_activities = self.filtered(lambda a: a.res_model == 'th.student.profile')
        if restricted_activities and not self.env.user.has_group('th_pms.th_group_user_pms'):
            raise AccessError(_("Bạn không có quyền xóa hoạt động hồ sơ thiếu."))

        for rec in self:
            if rec.th_is_delete_from_summary_act:
                rec.th_is_delete_from_summary_act = False
                continue

            summary_logs = self.env['th.summary.activity'].search([
                ('th_activity_id', '=', rec.id)
            ])
            summary_logs.unlink()

        return super().unlink()

    #đánh dấu hoàn thành
    def _action_done(self, **kwargs):
        for activity in self:
            if activity.res_model != 'th.student.profile':
                continue
            log = self.env['th.summary.activity'].search([('th_activity_id', '=', activity.id)], limit=1)
            if log:
                note = log.th_note or ""
                if "✅ Hoàn thành" not in note:
                    log.write({
                        'th_note': note + " ✅ Hoàn thành",
                        'state': 'done',
                        'th_datetime_done': datetime.now(),
                    })
                if log.th_res_model == 'th.student.profile' and log.th_res_id:
                    profile = self.env['th.student.profile'].browse(log.th_res_id)
                    if profile.exists():
                        profile.message_post(
                            body=f"[{activity.user_id.name}] đã hoàn tất xử lí hồ sơ thiếu [{activity.activity_type_id.name}] vào lúc {fields.Datetime.context_timestamp(activity, fields.Datetime.now()).strftime('%d/%m/%Y %H:%M')} - Tổng kết: {log.th_note or ''}")

                log.write({'th_activity_id': False})
        return super()._action_done(**kwargs)
