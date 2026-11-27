from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import json

class ThHrApplicant(models.Model):
    _inherit = 'hr.applicant'

    name = fields.Char("Subject / Application", required = False, help="Email subject for applications sent via email",
                       index='trigram')
    th_recruitment_campaign_id = fields.Many2one('th.recruitment.campaign', string='Đợt chiêu binh')
    
    # Các trường thống kê email theo dõi trạng thái gửi mail cho ứng viên
    th_mail_sent_count = fields.Integer('Đã gửi', compute='_compute_mail_statistics')
    th_mail_delivered_count = fields.Integer('Đã nhận', compute='_compute_mail_statistics')
    th_mail_opened_count = fields.Integer('Đã mở', compute='_compute_mail_statistics')
    th_mail_failed_count = fields.Integer('Lỗi', compute='_compute_mail_statistics')
    
    # Các trường tỷ lệ % dựa trên số email đã gửi
    th_mail_delivered_ratio = fields.Integer('Tỷ lệ đã nhận (%)', compute='_compute_mail_statistics')
    th_mail_opened_ratio = fields.Integer('Tỷ lệ đã mở (%)', compute='_compute_mail_statistics')
    th_mail_failed_ratio = fields.Integer('Tỷ lệ lỗi (%)', compute='_compute_mail_statistics')
    th_interview_call_date = fields.Datetime(string='Ngày gọi mời phỏng vấn')
    th_interview_appointment_date = fields.Date(string='Ngày hẹn phỏng vấn')
    th_cv_status = fields.Selection([('agreed', 'Đồng ý phỏng vấn'),
                                     ('refused', 'Từ chối phỏng vấn'),
                                     ('department_refused', 'BP từ chối'),
                                     ('not_answer_phone', 'Không nghe máy'),
                                     ('unreachable_phone', 'Thuê bao'),
                                     ('processing', 'Đang xử lý'),
                                     ('not_finalized', 'UV chưa chốt lịch'),
                                     ('duplicated', 'Trùng'),
                                     ('error_number', 'Sai số'),
                                     ('storaged', 'Lưu kho')],
                                    string='Tình trạng CV')
    th_letter_status = fields.Selection([('not_sent_yet', 'Chưa gửi'),
                                         ('sent', 'Đã gửi'),
                                         ('no_response', 'Không phản hồi'),
                                         ('canceled', 'Đã hủy')],
                                        string='Thư mời phỏng vấn')
    th_interview_time = fields.Float(string='Giờ phỏng vấn')
    th_interview_area = fields.Selection([('hn', 'VP HN'),
                                          ('hcm', 'VP HCM')],
                                         string='Khu vực phỏng vấn')
    th_interview_format = fields.Selection([('offline', 'Offline'),
                                            ('online', 'Online')],
                                           string='Hình thức phỏng vấn')
    th_interview_status = fields.Selection([('appointment', 'Hẹn PV'),
                                            ('participate', 'Tham gia'),
                                            ('not_participate', 'Không tham gia'),
                                            ('refused', 'Từ chối'),
                                            ('reschedule', 'Chuyển lịch PV')],
                                           string='Tình trạng phỏng vấn')
    th_interview_results = fields.Selection([('passed', 'Đạt'),
                                             ('failed', 'Không đạt'),
                                             ('department_considered', 'BP cân nhắc')],
                                            string='Kết quả phỏng vấn')
    th_email_confirmation_time = fields.Date(string='Thời gian xác nhận mail của ứng viên')
    th_training_start_date = fields.Date(string='Ngày bắt đầu hội nhập')
    th_training_end_date = fields.Date(string='Ngày kết thúc hội nhập')
    th_training_time = fields.Float(string='Giờ training, hội nhập')
    th_training_format = fields.Selection([('offline', 'Offline'),
                                           ('online', 'Online')],
                                          string='Hình thức training, hội nhập')
    th_training_area = fields.Selection([('hn', 'VP HN'),
                                         ('hcm', 'VP HCM')],
                                        string='Khu vực training')
    th_training_letter_status = fields.Selection([('not_sent_yet', 'Chưa gửi'),
                                                  ('sent', 'Đã gửi'),
                                                  ('no_response', 'Không phản hồi'),
                                                  ('canceled', 'Đã hủy')],
                                                 string='Thư mời training')
    th_training_status = fields.Selection([('participate', 'Tham gia'),
                                           ('not_participate', 'Không tham gia'),
                                           ('refused', 'Từ chối')],
                                          string='Tình trạng training')
    th_training_results = fields.Selection([('passed', 'Đạt training'),
                                            ('failed', 'Không đạt training'),
                                            ('stopped', 'Dừng training')],
                                           string='Kết quả sau training')
    th_training_email_confirmation_time = fields.Date(string='Thời gian xác nhận mail training')
    th_trial_reception_date = fields.Date(string='Ngày tiếp nhận thử việc')
    th_trial_letter_status = fields.Selection([('not_sent_yet', 'Chưa gửi'),
                                               ('sent', 'Đã gửi'),
                                               ('no_response', 'Không phản hồi'),
                                               ('canceled', 'Đã hủy')],
                                              string='Thư mời thử việc')
    th_trial_status = fields.Selection([('accepted', 'Tiếp nhận thử việc'),
                                        ('not_accepted', 'Không tiếp nhận thử việc'),
                                        ('stopped', 'Dừng thử việc')],
                                       string='Tình trạng thử việc')
    th_trial_email_confirmation_time = fields.Date(string='Thời gian xác nhận mail thử việc')
    th_trial_address = fields.Selection(string='Địa chỉ thử việc', selection=[('hn', 'Hà Nội'), ('hcm', 'Hồ Chí Minh')] )
    
    th_date_of_birth = fields.Date(string='Ngày sinh')
    th_channel_id = fields.Many2one('th.channel.conf', string='Nguồn ứng viên')
    th_priority = fields.Char(string="Đánh giá")
    th_cv_attachment = fields.Binary(string="Tệp đính kèm CV")
    th_cv_filename = fields.Char(string="Tên file CV")
    th_area_id = fields.Many2one('th.area', string='Khu vực ứng tuyển')
    th_training_start_time = fields.Float("Giờ bắt đầu training")
    th_training_end_time = fields.Float("Giờ kết thúc training")
    th_interviewer_domain = fields.Char("Domain người phỏng vấn", compute='_th_compute_interviewer_domain')
    th_sent_mail = fields.Selection([('sent', 'Đã gửi'), ('error', 'Lỗi'), ('not_sent', 'Chưa gửi')], string='Trạng thái gửi mail',
                                    default='not_sent')
    th_interview_link = fields.Char(string='Link phỏng vấn online')
    th_create_id = fields.Many2one('res.users', string='Người tạo', readonly=True)

    @api.onchange('th_interview_format')
    def _onchange_th_interview_format(self):
        if self.th_interview_format != 'online':
            self.th_interview_link = False
    
    def _compute_mail_statistics(self):
        """
        Tính toán thống kê email: đã gửi, đã nhận, đã mở, lỗi
        Tính toán tỷ lệ % dựa trên tổng số email đã gửi
        """
        for applicant in self:
            # Lấy tất cả mail từ th.applicant.mail.sent view
            mails = self.env['th.applicant.mail.sent'].search([
                ('th_applicant_id', '=', applicant.id)
            ])
            
            # Đếm số lượng theo trạng thái
            # Đã gửi: bao gồm sent, outgoing, exception
            sent_count = len(mails.filtered(lambda m: m.state in ('sent', 'outgoing', 'exception')))
            # Đã nhận: chỉ những email có state = 'sent'
            delivered_count = len(mails.filtered(lambda m: m.state == 'sent'))
            # Lỗi: những email có state = 'exception'
            failed_count = len(mails.filtered(lambda m: m.state == 'exception'))
            
            # Đếm email đã mở (có notification với is_read = True)
            opened_count = 0
            if mails:
                # Lấy danh sách mail_message_id từ view (nếu có)
                mail_ids = mails.mapped('id')
                messages = self.env['mail.message'].search([
                    ('model', '=', 'hr.applicant'),
                    ('res_id', '=', applicant.id),
                    ('message_type', '=', 'email')
                ])
                
                for message in messages:
                    if message.notification_ids:
                        # Kiểm tra xem có notification nào đã được đọc không
                        if any(notif.is_read for notif in message.notification_ids):
                            opened_count += 1
            
            # Gán giá trị số lượng
            applicant.th_mail_sent_count = sent_count
            applicant.th_mail_delivered_count = delivered_count
            applicant.th_mail_opened_count = opened_count
            applicant.th_mail_failed_count = failed_count
            
            # Tính toán tỷ lệ % dựa trên số email đã gửi
            if sent_count > 0:
                applicant.th_mail_delivered_ratio = int(100 * delivered_count / sent_count)
                applicant.th_mail_opened_ratio = int(100 * opened_count / sent_count)
                applicant.th_mail_failed_ratio = int(100 * failed_count / sent_count)
            else:
                applicant.th_mail_delivered_ratio = 0
                applicant.th_mail_opened_ratio = 0
                applicant.th_mail_failed_ratio = 0

    def th_action_view_sent_mails(self):
        """Xem danh sách email đã gửi cho ứng viên này"""
        self.ensure_one()
        
        return {
            'name': _('Email đã gửi'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.applicant.mail.sent',
            'view_mode': 'tree,form',
            'domain': [('th_applicant_id', '=', self.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def th_action_view_delivered_mails(self):
        """Xem danh sách email đã nhận (delivered)"""
        self.ensure_one()
        
        return {
            'name': _('Email đã nhận'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.applicant.mail.sent',
            'view_mode': 'tree,form',
            'domain': [
                ('th_applicant_id', '=', self.id),
                ('state', '=', 'sent')
            ],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def th_action_view_failed_mails(self):
        """Xem danh sách email bị lỗi"""
        self.ensure_one()
        
        return {
            'name': _('Email lỗi'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.applicant.mail.sent',
            'view_mode': 'tree,form',
            'domain': [
                ('th_applicant_id', '=', self.id),
                ('state', '=', 'exception')
            ],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    # lọc người phỏng vấn theo vị trí ứng tuyển
    @api.depends('job_id')
    def _th_compute_interviewer_domain(self):
        for record in self:
            domain = []
            if record.job_id and record.job_id.interviewer_ids:
                domain = [('id', 'in', record.job_id.interviewer_ids.ids)]
            record.th_interviewer_domain = json.dumps(domain)

    @api.onchange('th_area_id')
    def _th_onchange_th_area_id(self):
        """
        Khi thay đổi khu vực ứng tuyển, tự động gán các trường khu vực liên quan
        """
        for record in self:
            if record.th_area_id:
                # Map mã khu vực hoặc tên sang các giá trị selection
                area_code = record.th_area_id.th_area_code or record.th_area_id.name or ''
                area_name = record.th_area_id.name or ''

                # Xác định giá trị khu vực (hn hoặc hcm)
                if 'kv01' in area_code or 'Hà Nội' in area_name or 'HN' in area_code:
                    area_value = 'hn'
                elif 'kv02' in area_code or 'TPHCM' in area_name or 'Hồ Chí Minh' in area_name:
                    area_value = 'hcm'
                else:
                    area_value = False

                # Gán giá trị tự động cho các trường liên quan
                if area_value:
                    record.th_interview_area = area_value
                    record.th_training_area = area_value
                    record.th_trial_address = area_value

    # Khi thay đổi vị trí ứng tuyển, cập nhật lại danh sách người phỏng vấn theo người phỏng vấn được cấu hình trong vị trí
    @api.onchange('job_id')
    def _onchange_job_id(self):
        for record in self:
            record.interviewer_ids = [(5, 0, 0)]

    def th_action_send_email_with_template(self):
        """Mở wizard gửi email với template cho ứng viên hiện tại"""
        self.ensure_one()
        return {
            'name': _('Gửi email với template'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.applicant.send.mail',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_th_applicant_ids': self.ids,
                'default_th_use_template': True,
            }
        }

    def th_action_send_bulk_email(self):
        """Mở wizard gửi email hàng loạt cho nhiều ứng viên"""
        return {
            'name': _('Gửi email hàng loạt'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.applicant.send.mail',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_th_applicant_ids': self.ids,
                'default_th_use_template': True,
            }
        }

    @api.onchange('partner_phone')
    def _onchange_partner_phone(self):
        """
        Khi thay đổi số điện thoại, tự động điền email nếu số điện thoại đã tồn tại trong hệ thống
        """
        if self.partner_phone:
            # Tìm kiếm partner đầu tiên có cùng số điện thoại
            existing_partner = self.env['res.partner'].search([
                ('phone', '=', self.partner_phone)
            ], limit=1)
            
            # Nếu tìm thấy partner và có email, tự động điền email
            if existing_partner and existing_partner.email:
                self.email_from = existing_partner.email
                # Tự động điền tên nếu chưa có
                if not self.partner_name:
                    self.partner_name = existing_partner.name

    @api.onchange('email_from')
    def _onchange_email_from(self):
        """
        Khi thay đổi email, tự động điền tên nếu chưa có
        """
        if self.email_from:
            # Tìm kiếm partner đầu tiên có cùng email
            existing_partner = self.env['res.partner'].search([
                ('email', '=', self.email_from)
            ], limit=1)

            # Nếu tìm thấy partner và có tên, tự động điền tên
            if existing_partner and existing_partner.name:
                self.partner_name = existing_partner.name
                self.partner_phone = existing_partner.phone
    
    @api.onchange('email_from')
    def _onchange_email_from_regex(self):
        """ Kiểm tra định dạng email hợp lệ """
        if self.email_from:
            import re
            email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_regex, self.email_from):
                self.email_from = ''
                return {
                    'warning': {
                        'title': _("Định dạng email không hợp lệ"),
                        'message': _("Vui lòng nhập địa chỉ email đúng định dạng."),
                    }
                }

    def _track_template(self, changes):
        """
        Override method _track_template để kiểm soát việc tự động gửi email
        Chỉ gửi email tự động nếu stage có bật th_auto_send_email = True
        """
        res = super(ThHrApplicant, self)._track_template(changes)
        applicant = self[0]
        
        # Kiểm tra nếu có thay đổi stage_id
        if 'stage_id' in changes and applicant.stage_id and applicant.stage_id.template_id:
            # Kiểm tra xem stage có bật tự động gửi email không
            if not applicant.stage_id.th_auto_send_email:
                # Nếu tắt tự động gửi email, loại bỏ stage_id khỏi kết quả để không gửi email
                if 'stage_id' in res:
                    del res['stage_id']
                
                # Ghi log vào chatter để thông báo email không được gửi tự động
                applicant.message_post(
                    subject=_("Thông báo: Email không được gửi tự động"),
                    body=_("Giai đoạn '%s' đã tắt chức năng tự động gửi email. "
                           "Email template '%s' không được gửi tự động. "
                           "Bạn có thể gửi email thủ công nếu cần thiết.") % (
                        applicant.stage_id.name, 
                        applicant.stage_id.template_id.name
                    ),
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            else:
                # Nếu bật tự động gửi email, ghi log thông báo email sẽ được gửi
                applicant.message_post(
                    subject=_("Thông báo: Email sẽ được gửi tự động"),
                    body=_("Giai đoạn '%s' đã bật chức năng tự động gửi email. "
                           "Email template '%s' sẽ được gửi tự động cho ứng viên.") % (
                        applicant.stage_id.name,
                        applicant.stage_id.template_id.name
                    ),
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
        
        return res

    def name_get(self):
        result = []
        for record in self:
            display_name = f"{record.partner_name}"
            result.append((record.id, display_name))
        return result

    def write(self, vals):
        """Override write để đặt lại th_sent_mail khi chuyển stage"""
        if 'th_create_id' in vals:
            raise ValidationError(_("Không được phép chỉnh sửa trường Người tạo."))

        res = super(ThHrApplicant, self).write(vals)

        # Kiểm tra nếu có thay đổi stage_id
        if 'stage_id' in vals:
            for applicant in self:
                # Kiểm tra xem đã gửi email cho stage mới chưa
                email_sent = bool(self.env['mail.mail'].sudo().search([
                    ('res_id', '=', applicant.id),
                    ('model', '=', 'hr.applicant'),
                    ('state', '=', 'sent'),
                    ('subject', '=', applicant.stage_id.template_id.subject),
                ], limit=1))
                # Cập nhật trạng thái th_sent_mail
                applicant.th_sent_mail = 'sent' if email_sent else 'not_sent'

        return res

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name'):
                vals['name'] = vals.get('partner_name') or vals.get('email_from', 'Ứng viên').split('@')[0] + " - Ứng tuyển"

            # Với hồ sơ tạo từ form API, luôn ghi nhận người tạo là Public User.
            if self.env.context.get('th_from_form_api'):
                public_user = self.env.ref('base.public_user', raise_if_not_found=False)
                if public_user:
                    vals['th_create_id'] = public_user.id
            # Với hồ sơ tạo thủ công hoặc luồng nội bộ, mặc định lấy user hiện tại.
            elif not vals.get('th_create_id'):
                vals['th_create_id'] = self.env.user.id

        return super().create(vals_list)

    @api.onchange('partner_name')
    def _onchange_partner_name(self):
        if self.partner_name and not self.name:
            self.name = self.partner_name + " - Ứng tuyển"
