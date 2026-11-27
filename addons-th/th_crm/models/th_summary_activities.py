from odoo import models, fields, api
from datetime import datetime, timedelta
from pytz import timezone, UTC

class SummaryActivity(models.Model):
    _name = 'th.summary.activity'
    _description = 'Tổng hợp lịch làm viêc'
    _order = 'id desc'
    _rec_name = 'th_res_name'
    _inherit = ['mail.thread']

    th_activity_id = fields.Many2one('mail.activity', string="Lịch làm việc", ondelete='cascade')
    user_id = fields.Many2one('res.users', string='Phân công cho')
    th_activity_type_id = fields.Many2one('mail.activity.type', string='Kiểu hoạt động')
    th_res_model = fields.Char(string='Model liên quan')
    th_res_id = fields.Integer(string='ID Bản ghi liên quan ')
    th_res_name = fields.Char(string='Cơ hội')
    th_datetime_deadline = fields.Datetime(string='Hạn hoàn thành')
    th_datetime_done = fields.Datetime(string='Ngày hoàn thành')
    th_note = fields.Html(string='Ghi chú')
    th_lead_id = fields.Many2one('crm.lead', 'Cơ hội', compute='_compute_th_lead_id', store=True)
    th_stage_id = fields.Many2one( string='Mối quan hệ', related='th_lead_id.stage_id', store=True)
    th_origin_id = fields.Many2one( string='Trường', related='th_lead_id.th_origin_id', store=True)
    th_level_up_date_getfly = fields.Date(string="Ngày dự kiến lên L8", related='th_lead_id.th_level_up_date_getfly', store=True)
    state = fields.Selection([('pending', 'Chưa hoàn thành'),
                              ('done', 'Hoàn thành')], string='Trạng thái', default='pending')
    th_deadline_group_filter = fields.Selection(
        selection=[('1_today', 'Hôm nay'), ('2_this_week', 'Tuần này'), ('3_overdue', 'Quá hạn')],
        compute='_compute_th_deadline_group_filter',
        search='_search_th_deadline_group_filter',
    )
    th_summary = fields.Char(string='Tổng kết')
    th_is_creator = fields.Boolean(compute='_compute_th_is_creator')

    def _compute_th_is_creator(self):
        current_user = self.env.user
        for rec in self:
            rec.th_is_creator = rec.create_uid == current_user

    def _search_th_deadline_group_filter(self, operator, value):
        now = UTC.localize(datetime.now()).astimezone(timezone('Asia/Ho_Chi_Minh')).replace(tzinfo=None)
        today_start = datetime(now.year, now.month, now.day, 0, 0, 0) - timedelta(hours=7)
        today_end = today_start + timedelta(days=1) - timedelta(seconds=1)
        week_start = today_start - timedelta(days=now.weekday())
        week_end = week_start + timedelta(days=7) - timedelta(seconds=1)

        if value == '1_today':
            return [('th_datetime_deadline', '>=', today_start), ('th_datetime_deadline', '<=', today_end)]
        elif value == '2_this_week':
            return [('th_datetime_deadline', '>=', week_start), ('th_datetime_deadline', '<=', week_end)]
        elif value == '3_overdue':
            return [('th_datetime_deadline', '<', datetime.now())]
        return []


    @api.depends('th_res_id', 'th_res_model')
    def _compute_th_lead_id(self):
        for record in self:
            if record.th_res_model == 'crm.lead' and record.th_res_id:
                record.th_lead_id = record.th_res_id
            else:
                record.th_lead_id = False
    # Tính filter theo để theo dõi ngày đến hạn (Hôm nay, tuần này, quá hạn)
    @api.depends('th_datetime_deadline')
    def _compute_th_deadline_group_filter(self):
        now = UTC.localize(datetime.now()).astimezone(timezone('Asia/Ho_Chi_Minh')).replace(tzinfo=None)
        today_start = datetime(now.year, now.month, now.day, 0, 0, 0)
        today_end = today_start + timedelta(days=1) - timedelta(seconds=1)  # 23:59:59 hôm nay
        week_start = today_start - timedelta(days=now.weekday())  # Thứ Hai 00:00:00
        week_end = week_start + timedelta(days=7) - timedelta(seconds=1)

        for rec in self:
            deadline = UTC.localize(rec.th_datetime_deadline).astimezone(timezone('Asia/Ho_Chi_Minh')).replace(tzinfo=None) if rec.th_datetime_deadline else False
            if not deadline:
                rec.th_deadline_group_filter = False
                continue

            if deadline < now:
                rec.th_deadline_group_filter = '3_overdue'
            elif today_start <= deadline <= today_end:
                rec.th_deadline_group_filter = '1_today'
            elif week_start <= deadline <= week_end:
                rec.th_deadline_group_filter = '2_this_week'
            else:
                rec.th_deadline_group_filter = False

    def _update_deadline_group_filter(self):
        activities = self.search([])
        activities._compute_th_deadline_group_filter()

    # Đánh dấu lịch làm việc đã hoàn thành
    def th_action_mark_as_done(self):
        for rec in self:
            if rec.th_activity_id and rec.th_activity_id.state != 'done':
                rec.th_activity_id._action_done()

    # Nút mở form cơ hội ở trong form view lịch làm việc
    def th_action_open_crm_lead(self):
        self.ensure_one()
        lead = self.env['crm.lead'].sudo().browse(self.th_res_id)
        is_owner = lead.user_id.id == self.env.user.id
        is_admin = self.env.user.has_group('th_crm.th_group_admin_crm')
        # is_leader = self.env.user.has_group('th_crm.th_group_leader_crm')
        is_manager_of_owner = lead.user_id and self.env.user.id in lead.user_id.th_manager_crm_ids.ids

        # if not (is_owner or is_admin or is_manager_of_owner):
        #     return self.env['th.crm.lead.view.readonly.wizard'].open_from_summary(self.th_res_id)
        # else:
        return {
                'type': 'ir.actions.act_window',
                'name': 'Xem Cơ Hội',
                'res_model': 'crm.lead',
                'view_mode': 'form',
                'res_id': self.th_res_id,
                'target': 'new',
                'views': [(self.env.ref('th_crm.crm_lead_view_form_for_activity').id, 'form')],
            }

    # Nút edit lịch làm việc trong form view
    def th_action_open_activity_form(self):
        self.ensure_one()
        if not self.th_activity_id:
            return

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mail.activity',
            'res_id': self.th_activity_id.id,
            'view_mode': 'form',
            'target': 'new',
        }

    # Gửi nhắc nhở gộp theo người dùng cho các lịch đến hạn ngày mai
    @api.model
    def th_action_notify_upcoming_activities(self):
        current_time = fields.Datetime.now()+ timedelta(hours=7)
        tomorrow = (current_time + timedelta(days=1)).date()

        activities = self.search([
            ('state', '=', 'pending'),
            ('user_id', '!=', False),
            ('th_datetime_deadline', '!=', False),
        ])

        grouped_activities = {}
        for activity in activities:
            if (activity.th_datetime_deadline + timedelta(hours=7)).date() != tomorrow:
                continue

            user = activity.user_id
            if user not in grouped_activities:
                grouped_activities[user] = []
            grouped_activities[user].append(activity)

        for user, user_activities in grouped_activities.items():
            lines = []
            for act in user_activities:
                deadline_str = (act.th_datetime_deadline + timedelta(hours=7)).strftime('%H:%M')
                res_name = act.th_res_name or "(Không rõ)"
                activity_type = act.th_activity_type_id.name
                lines.append(f"<b>{res_name}</b> - <b>{activity_type}</b> - lúc <i>{deadline_str}</i>")

            body_html = f"<p>🔔 <b>Nhắc nhở công việc đến hạn vào ngày mai ({tomorrow.strftime('%d/%m/%Y')}):</b></p><ul><li>{'</li><li>'.join(lines)}</li></ul>"

            self.env['mail.mail'].create({
                'subject': f"Nhắc nhở công việc đến hạn ngày mai ({tomorrow.strftime('%d/%m/%Y')})",
                'body_html': body_html,
                'email_to': user.partner_id.email,
            }).send()


    def unlink(self):
        if self.env.context.get('from_mail_activity_unlink'):
            return super().unlink()

        for rec in self:
            if rec.th_activity_id:
                activity = rec.th_activity_id
                rec.th_activity_id = False
                activity.th_is_delete_from_summary_act = True
                activity.unlink()

        return super().unlink()

