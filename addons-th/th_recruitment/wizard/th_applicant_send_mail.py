# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import timedelta


class ThApplicantSendMail(models.TransientModel):
    _name = 'th.applicant.send.mail'
    _inherit = 'mail.composer.mixin'
    _description = 'Gửi email hàng loạt cho ứng viên theo giai đoạn'

    # Mapping các trường bắt buộc theo giai đoạn
    TH_REQUIRED_FIELDS_BY_STAGE = {
        'pv': [  # Giai đoạn Phỏng vấn
            ('th_interview_appointment_date', 'Ngày hẹn PV'),
            ('th_interview_time', 'Giờ hẹn PV'),
            ('th_interview_area', 'Khu vực PV'),
            ('th_interview_format', 'Hình thức PV'),
        ],
        'tn': [  # Giai đoạn Training/Hội nhập
            ('th_training_start_date', 'Ngày bắt đầu'),
            ('th_training_end_date', 'Ngày kết thúc'),
            ('th_training_area', 'Khu vực TN'),
        ],
        'tv': [  # Giai đoạn Thử việc
            ('th_trial_reception_date', 'Ngày tiếp nhận TV'),
            ('th_trial_address', 'Địa chỉ làm việc')
        ],
    }
    # Các trường cơ bản
    th_applicant_ids = fields.Many2many(
        'hr.applicant',
        string='Danh sách ứng viên',
        required=True,
        help="Danh sách ứng viên sẽ nhận email"
    )

    th_author_id = fields.Many2one(
        'res.partner',
        string='Người gửi',
        required=True,
        default=lambda self: self.env.user.partner_id.id
    )

    # Thống kê và thông tin
    th_applicant_count = fields.Integer(
        string='Tổng số ứng viên',
        compute='_compute_th_stage_groups',
        help="Tổng số ứng viên được chọn"
    )

    th_applicant_with_email_count = fields.Integer(
        string='Ứng viên có email',
        compute='_compute_th_stage_groups',
        help="Số ứng viên có địa chỉ email hợp lệ"
    )

    th_stage_group_info = fields.Html(
        string='Thông tin nhóm giai đoạn',
        compute='_compute_th_stage_groups',
        help="Chi tiết về các nhóm ứng viên theo giai đoạn"
    )

    def th_check_required_fields(self, applicant, stage):
        """Kiểm tra các trường bắt buộc của ứng viên theo giai đoạn dựa trên stage."""
        # Mapping template_id với mã giai đoạn
        TEMPLATE_STAGE_MAPPING = {
            self.env.ref('th_recruitment.th_email_template_interview_invitation', raise_if_not_found=False).id: 'pv',
            self.env.ref('th_recruitment.th_email_template_onboarding_invitation', raise_if_not_found=False).id: 'tn',
            self.env.ref('th_recruitment.th_email_template_job_offer', raise_if_not_found=False).id: 'tv',
        }

        # Lấy mã giai đoạn từ template_id của stage
        template_id = stage.template_id.id if stage and stage.template_id else None
        stage_code = TEMPLATE_STAGE_MAPPING.get(template_id, '')

        if stage_code not in self.TH_REQUIRED_FIELDS_BY_STAGE:
            return True, []  # Không có yêu cầu bắt buộc cho giai đoạn này

        missing_fields = []
        for field_name, field_label in self.TH_REQUIRED_FIELDS_BY_STAGE[stage_code]:
            if not applicant[field_name]:
                missing_fields.append(field_label)

        return not missing_fields, missing_fields

    @api.depends('subject')
    def _compute_render_model(self):
        """Thiết lập model để render email"""
        self.render_model = 'hr.applicant'

    @api.depends('th_applicant_ids')
    def _compute_th_stage_groups(self):
        """Tính toán thông tin nhóm ứng viên theo giai đoạn"""
        for record in self:
            if not record.th_applicant_ids:
                record.th_applicant_count = 0
                record.th_applicant_with_email_count = 0
                record.th_stage_group_info = ''
                continue

            # Tính tổng số ứng viên
            record.th_applicant_count = len(record.th_applicant_ids)

            # Đếm ứng viên có email hợp lệ
            th_applicants_with_email = record.th_applicant_ids.filtered(
                lambda a: record.th_get_applicant_email(a)
            )
            record.th_applicant_with_email_count = len(th_applicants_with_email)

            # Nhóm ứng viên theo stage_id
            th_stage_groups = {}
            for applicant in record.th_applicant_ids:
                stage = applicant.stage_id
                if stage not in th_stage_groups:
                    th_stage_groups[stage] = []
                th_stage_groups[stage].append(applicant)

            # Đếm ứng viên có template
            th_applicants_with_template = 0
            th_info_html = '<div class="th_stage_groups_info d-flex flex-column">'

            for stage, applicants in th_stage_groups.items():
                has_template = bool(stage.template_id)
                if has_template:
                    th_applicants_with_template += len(applicants)

                # Đếm ứng viên có email trong nhóm này
                th_applicants_with_email_in_group = [
                    a for a in applicants
                    if self.th_get_applicant_email(a)
                ]

                # Tạo thông tin HTML cho nhóm
                th_status_class = 'text-success' if has_template else 'text-warning'
                th_template_name = stage.template_id.name if has_template else 'Chưa cấu hình'

                th_info_html += f'''
                <div class="mb-2 p-2 border rounded">
                    <strong>{stage.name}</strong>
                    <span class="badge badge-primary">{len(applicants)} ứng viên</span>
                    <span class="badge badge-info">{len(th_applicants_with_email_in_group)} có email</span>
                    <br/>
                    <small class="{th_status_class}">
                        <i class="fa fa-envelope"></i> Template: {th_template_name}
                    </small>
                </div>
                '''

            th_info_html += '</div>'
            record.th_stage_group_info = th_info_html

    def th_get_stage_groups(self):
        """Lấy danh sách nhóm ứng viên theo giai đoạn"""
        th_stage_groups = {}
        for applicant in self.th_applicant_ids:
            stage = applicant.stage_id
            if stage not in th_stage_groups:
                th_stage_groups[stage] = {
                    'stage': stage,
                    'applicants': [],
                    'template': stage.template_id,
                    'has_template': bool(stage.template_id)
                }
            th_stage_groups[stage]['applicants'].append(applicant)
        return list(th_stage_groups.values())

    def th_validate_applicants(self):
        """Kiểm tra tính hợp lệ của danh sách ứng viên"""
        if not self.th_applicant_ids:
            raise UserError(_("Vui lòng chọn ít nhất một ứng viên để gửi email."))

        # Kiểm tra có ứng viên nào có template không
        th_stage_groups = self.th_get_stage_groups()
        th_groups_with_template = [g for g in th_stage_groups if g['has_template']]

        if not th_groups_with_template:
            raise UserError(_(
                "Không có ứng viên nào ở giai đoạn có cấu hình template email. "
                "Vui lòng cấu hình template cho các giai đoạn tuyển dụng trước."
            ))

        # Kiểm tra ứng viên có email
        th_applicants_without_email = []
        already_sent_applicants = []
        for group in th_groups_with_template:
            for applicant in group['applicants']:
                th_email = self.th_get_applicant_email(applicant)
                if not th_email:
                    th_applicants_without_email.append(
                        f"Ứng viên {applicant.partner_name or applicant.name}: Thiếu địa chỉ email"
                    )
                    continue

                # Kiểm tra thông tin bắt buộc dựa trên stage
                is_valid, missing_fields = self.th_check_required_fields(applicant, group['stage'])
                if not is_valid:
                    th_applicants_without_email.append(
                        f"Ứng viên {applicant.partner_name or applicant.name}: Thiếu {', '.join(missing_fields)}"
                    )
                    continue
                # Kiểm tra đã gửi email ở stage hiện tại chưa (dựa vào th_sent_mail)
                if applicant.th_sent_mail == 'sent':
                    already_sent_applicants.append(applicant.partner_name)

        if th_applicants_without_email:
            raise UserError(_(
                "Không thể gửi email do các lỗi sau:\n%s"
            ) % '\n'.join(th_applicants_without_email))

        # Kiểm tra đã gửi email ở stage này chưa
        if already_sent_applicants:
            message = _(
                "<strong>CẢNH BÁO: Một số ứng viên đã nhận được email ở giai đoạn hiện tại!</strong><br/><br/>"
                "Chi tiết email đã gửi:<br/>%s<br/><br/>"
                "Bạn có chắc chắn muốn gửi lại email cho những ứng viên này không?"
            ) % "<br/>".join(already_sent_applicants)
            # Dùng wizard xác nhận hiện có của bạn, truyền cảnh báo qua context
            return {
                'type': 'ir.actions.act_window',
                'name': _('Xác nhận gửi lại email'),
                'res_model': 'th.applicant.send.mail.duplicate.confirm',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_wizard_id': self.id,
                    'default_message': message,
                },
            }

        return True

    def th_get_applicant_email(self, th_applicant):
        """Lấy địa chỉ email của ứng viên"""
        if th_applicant.email_from:
            return th_applicant.email_from
        else:
            return False
    def th_create_partner_if_needed(self, th_applicant):
        """Tạo partner cho ứng viên nếu chưa có - Tránh tạo trùng lặp"""
        if not th_applicant.email_from:
            return  # Không có email thì không tạo partner
            
        # Kiểm tra xem ứng viên đã có partner chưa
        if th_applicant.partner_id:
            # Nếu đã có partner nhưng chưa có email, cập nhật email
            if not th_applicant.partner_id.email and th_applicant.email_from:
                th_applicant.partner_id.email = th_applicant.email_from
                # Log note khi cập nhật email cho partner hiện có
                th_applicant.message_post(
                    subject="Cập nhật thông tin Partner",
                    body=f"Đã cập nhật email cho Partner '{th_applicant.partner_id.name}': {th_applicant.email_from}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            return
        
        # Tìm partner có cùng email đã tồn tại trong hệ thống
        th_existing_partner = self.env['res.partner'].search([
            ('email', '=', th_applicant.email_from),
            ('is_company', '=', False)
        ], limit=1)
        
        if th_existing_partner:
            # Sử dụng partner đã tồn tại thay vì tạo mới
            th_applicant.partner_id = th_existing_partner
            
            # Cập nhật thông tin nếu partner thiếu dữ liệu
            th_partner_vals = {}
            if not th_existing_partner.name and (th_applicant.partner_name or th_applicant.name):
                th_partner_vals['name'] = th_applicant.partner_name or th_applicant.name
            if not th_existing_partner.phone and th_applicant.partner_phone:
                th_partner_vals['phone'] = th_applicant.partner_phone
            if not th_existing_partner.mobile and th_applicant.partner_mobile:
                th_partner_vals['mobile'] = th_applicant.partner_mobile
                
            if th_partner_vals:
                th_existing_partner.write(th_partner_vals)
                # Log note khi cập nhật thông tin partner đã tồn tại
                th_updated_fields = ', '.join([f"{key}: {value}" for key, value in th_partner_vals.items()])
                th_applicant.message_post(
                    subject="Liên kết và cập nhật Partner có sẵn",
                    body=f"Đã liên kết với Partner có sẵn '{th_existing_partner.name}' (ID: {th_existing_partner.id}) và cập nhật thông tin: {th_updated_fields}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            else:
                # Log note khi chỉ liên kết với partner có sẵn mà không cập nhật
                th_applicant.message_post(
                    subject="Liên kết Partner có sẵn",
                    body=f"Đã liên kết với Partner có sẵn '{th_existing_partner.name}' (ID: {th_existing_partner.id}) - Email: {th_existing_partner.email}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
        else:
            # Tạo partner mới chỉ khi chưa tồn tại
            try:
                th_new_partner = self.env['res.partner'].create({
                    'is_company': False,
                    'type': 'private',
                    'name': th_applicant.partner_name or th_applicant.name,
                    'email': th_applicant.email_from,
                    'phone': th_applicant.partner_phone,
                    'mobile': th_applicant.partner_mobile,
                })
                th_applicant.partner_id = th_new_partner
                
                # Log note khi tạo partner mới
                th_applicant.message_post(
                    subject="Tạo Partner mới",
                    body=f"Đã tạo Partner mới '{th_new_partner.name}' (ID: {th_new_partner.id}) - Email: {th_new_partner.email}, Phone: {th_new_partner.phone or 'N/A'}, Mobile: {th_new_partner.mobile or 'N/A'}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            except Exception as e:
                # Nếu có lỗi tạo partner (có thể do constraint email unique)
                # Thử tìm lại partner với email này
                th_existing_partner = self.env['res.partner'].search([
                    ('email', '=', th_applicant.email_from)
                ], limit=1)
                
                if th_existing_partner:
                    th_applicant.partner_id = th_existing_partner
                    # Log note khi có lỗi tạo mới nhưng tìm được partner có sẵn
                    th_applicant.message_post(
                        subject="Liên kết Partner sau lỗi tạo mới",
                        body=f"Không thể tạo Partner mới (lỗi: {str(e)}), đã liên kết với Partner có sẵn '{th_existing_partner.name}' (ID: {th_existing_partner.id})",
                        message_type='comment',
                        subtype_xmlid='mail.mt_note'
                    )
                else:
                    # Log note khi có lỗi và không tìm được partner
                    th_applicant.message_post(
                        subject="Lỗi tạo Partner",
                        body=f"Không thể tạo Partner cho email {th_applicant.email_from}. Lỗi: {str(e)}",
                        message_type='comment',
                        subtype_xmlid='mail.mt_note'
                    )
                    raise e

    def th_calculator_dealine_date(self, datetime):
        """Tính toán ngày deadline cho ứng viên"""
        if datetime:
            return (datetime - timedelta(days=1)).strftime('%d/%m/%Y')
        else:
            return ''
    def th_get_address(self,area):
        if area == 'hn':
            return 'Số 116 Trần Vỹ, Phường Phú Diễn, TP. Hà Nội'
        elif area == 'hcm':
            return 'Số 91 Ký Con, Phường Bến Thành, TP. Hồ Chí Minh'
        else:
            return ''
    def th_format_float_to_time(self, float_time):
        """Chuyển đổi float time thành định dạng 'Xh00' hoặc 'XhYY'"""
        if not float_time:
            return ''
        
        # Tách phần giờ và phút từ float
        hours = int(float_time)
        minutes = int((float_time - hours) * 60)
        
        # Format thành dạng 'Xh00' hoặc 'XhYY'
        if minutes == 0:
            return f"{hours}h00"
        else:
            return f"{hours}h{minutes:02d}"
    def th_send_direct_email(self, th_template, th_applicant):
        """Gửi email trực tiếp qua SMTP tới ứng viên - Trả về trạng thái gửi mail"""
        try:
            # Lấy địa chỉ email đích
            th_recipient_email = self.th_get_applicant_email(th_applicant)
            if not th_recipient_email:
                raise ValueError(f"Không tìm thấy email cho ứng viên {th_applicant.partner_name or th_applicant.name}")

            # Đảm bảo ứng viên có partner để render template đúng - Tránh tạo trùng lặp
            self.th_create_partner_if_needed(th_applicant)

            # xử lý ngày phỏng vấn thành dạng '%H:%M ngày %d/%m/%Y'
            th_interview_date_str = th_applicant.th_interview_call_date.strftime('%d/%m/%Y') if th_applicant.th_interview_call_date else ''
            th_interview_time_str = th_applicant.th_interview_call_date.strftime('%H:%M') if th_applicant.th_interview_call_date else ''
            th_interview_datetime_str = f"{th_interview_time_str} ngày {th_interview_date_str}" if th_interview_date_str and th_interview_time_str else ''
            
            # xử lý địa chỉ phỏng vấn
            th_interview_address = self.th_get_address(th_applicant.th_interview_area)
            
            # xử lý dealine thời gian phỏng vấn (th_interview_datetime_str - 1 day)
            th_interview_deadline_str = self.th_calculator_dealine_date(th_applicant.th_interview_call_date) if th_applicant.th_interview_call_date else ''
            
            # Tạo context để render template
            ctx = {
                'email_from': self.th_author_id.email if self.th_author_id.email else self.env.user.email,
                'email_to': th_recipient_email,
                'applicant_name': th_applicant.partner_name or th_applicant.name,
                'job_name': th_applicant.job_id.name if th_applicant.job_id else '',
                'stage_name': th_applicant.stage_id.name if th_applicant.stage_id else '',
                'company_name': th_applicant.company_id.name if th_applicant.company_id else '',
                'partner_name': th_applicant.partner_name if th_applicant.partner_id else '',
                'company_address': th_applicant.company_id.street if th_applicant.company_id else '',
                'partner_phone': th_applicant.partner_phone if th_applicant else '',
                'partner_email': th_applicant.email_from if th_applicant else '',
                'th_interview_call_date': th_applicant.th_interview_call_date.strftime('%d/%m/%Y') if th_applicant.th_interview_call_date else '',
                'th_interview_appointment_date': th_applicant.th_interview_appointment_date.strftime('%d/%m/%Y') if th_applicant.th_interview_appointment_date else '',
                'th_email_confirm_time': th_applicant.th_email_confirmation_time.strftime('%d/%m/%Y') if th_applicant.th_email_confirmation_time else '',
                'th_interview_datetime_str': th_interview_datetime_str, 
                'th_interview_address' : th_interview_address,
                'th_interview_time' : self.th_format_float_to_time(th_applicant.th_interview_time) if th_applicant.th_interview_time else '',
                'th_interview_deadline_str': th_interview_deadline_str,
                'th_training_address': self.th_get_address(th_applicant.th_training_area),
                'th_training_time': th_applicant.th_training_time if th_applicant.th_training_time else '',
                'th_training_start_time': self.th_format_float_to_time(th_applicant.th_training_start_time) if th_applicant.th_training_start_time else '',
                'th_training_end_time': self.th_format_float_to_time(th_applicant.th_training_end_time) if th_applicant.th_training_end_time else '',
                'th_training_start_date': th_applicant.th_training_start_date.strftime('%d/%m/%Y') if th_applicant.th_training_start_date else '',
                'th_training_end_date': th_applicant.th_training_end_date.strftime('%d/%m/%Y') if th_applicant.th_training_end_date else '',
                'th_training_mail_confirmation_time': th_applicant.th_training_email_confirmation_time.strftime('%d/%m/%Y') if th_applicant.th_training_email_confirmation_time else '',
                'th_trial_reception_date': th_applicant.th_trial_reception_date.strftime('%d/%m/%Y') if th_applicant.th_trial_reception_date else '',
                'th_trial_mail_confirmation_time': th_applicant.th_trial_email_confirmation_time.strftime('%d/%m/%Y') if th_applicant.th_trial_email_confirmation_time else '',
                'th_trial_address': self.th_get_address(th_applicant.th_trial_address),
                'th_user_name' : th_applicant.user_id.name if th_applicant.user_id else '',
                'th_user_mobile_phone' : th_applicant.user_id.mobile_phone if th_applicant.user_id else '',
                'th_user_work_phone' : th_applicant.user_id.work_phone if th_applicant.user_id else '',
                'th_user_email' : th_applicant.user_id.email if th_applicant.user_id else '',
                'th_interview_format' : th_applicant.th_interview_format if th_applicant.th_interview_format else '',
                'th_interview_link' : th_applicant.th_interview_link if th_applicant.th_interview_link else '',
            }

            # Sử dụng with_context để render template với dữ liệu cụ thể
            th_template_ctx = th_template.with_context(
                lang=th_applicant.partner_id.lang if th_applicant.partner_id else 'vi_VN',
                **ctx
            )

            # Render email trực tiếp thông qua send_mail với force_send=False để lấy nội dung
            # === LẤY EMAIL CC TỪ user_id.employee_id.th_email ===
            email_cc = ''
            if th_applicant.user_id and th_applicant.user_id.employee_id.th_email:
                email_cc = th_applicant.user_id.employee_id.th_email.strip()

            # === THÊM email_cc vào email_values ===
            email_values = {
                'email_to': th_recipient_email,
                'email_from': ctx['email_from'],
                'reply_to': ctx['email_from'],
                'auto_delete': False,
            }
            if email_cc:
                email_values['email_cc'] = email_cc

            # Gửi mail
            th_mail_id = th_template_ctx.send_mail(
                th_applicant.id,
                force_send=False,
                email_values=email_values
            )

            # Lấy mail record vừa tạo và gửi
            th_mail = self.sudo().env['mail.mail'].browse(th_mail_id)
            if th_mail:
                th_mail.write({'auto_delete': False})
                th_mail.send()

                # Cập nhật trạng thái thư mời tương ứng
                TEMPLATE_STAGE_MAPPING = {
                    self.env.ref('th_recruitment.th_email_template_interview_invitation', raise_if_not_found=False).id: 'pv',
                    self.env.ref('th_recruitment.th_email_template_onboarding_invitation', raise_if_not_found=False).id: 'tn',
                    self.env.ref('th_recruitment.th_email_template_job_offer', raise_if_not_found=False).id: 'tv',
                }

                template_id = th_template.id
                stage_code = TEMPLATE_STAGE_MAPPING.get(template_id, '')
                cc_info = f", CC: {email_cc}" if email_cc else ""
                if th_mail.state in ['sent', 'received']:
                    # Ghi log vào chatter của ứng viên để theo dõi
                    th_applicant.message_post(
                        subject=f"Đã gửi email: {th_template_ctx.name}",
                        body=f"Email đã được gửi tới {th_recipient_email}{cc_info} sử dụng template '{th_template.name}'. Partner name: {th_applicant.partner_id.name if th_applicant.partner_id else 'Chưa có'}",
                        message_type='comment',
                        subtype_xmlid='mail.mt_note'
                    )
                    
                    if stage_code == 'pv':
                        th_applicant.th_letter_status = 'sent'
                    elif stage_code == 'tn':
                        th_applicant.th_training_letter_status = 'sent'
                    elif stage_code == 'tv':
                        th_applicant.th_trial_letter_status = 'sent'
                    # Cập nhật trạng thái gửi mail chung
                    th_applicant.th_sent_mail = 'sent'
                    
                    # Trả về trạng thái thành công
                    return {
                        'status': 'success',
                        'state': th_mail.state,
                        'applicant_name': th_applicant.partner_name or th_applicant.name,
                        'email': th_recipient_email,
                        'cc': email_cc
                    }
                    
                elif th_mail.state in ['exception', 'cancel']:
                    # Ghi log lỗi vào chatter
                    th_applicant.message_post(
                        subject=f"Lỗi gửi email: {th_template_ctx.name}",
                        body=f"Email gửi tới {th_recipient_email} bị lỗi. Lý do: {th_mail.failure_reason}",
                        message_type='comment',
                        subtype_xmlid='mail.mt_note'
                    )
                    th_applicant.th_sent_mail = 'error'
                    
                    # Trả về trạng thái lỗi
                    return {
                        'status': 'error',
                        'state': th_mail.state,
                        'applicant_name': th_applicant.partner_name or th_applicant.name,
                        'email': th_recipient_email,
                        'error_message': th_mail.failure_reason or 'Lỗi không xác định'
                    }
            else:
                raise ValueError("Không thể tạo mail record")

        except Exception as e:
            th_error_message = str(e)
            
            # Xử lý lỗi chi tiết và ghi log
            if "duplicate" in th_error_message.lower() or "trùng" in th_error_message.lower():
                # Lỗi trùng lặp - có thể là email trùng trong partner
                th_applicant.message_post(
                    subject="Lỗi email trùng lặp", 
                    body=f"Không thể gửi email tới {th_recipient_email}: Email đã tồn tại trong hệ thống. Chi tiết: {th_error_message}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            else:
                # Lỗi khác
                th_applicant.message_post(
                    subject="Lỗi gửi email",
                    body=f"Không thể gửi email tới {th_recipient_email}: {th_error_message}",
                    message_type='comment',
                    subtype_xmlid='mail.mt_note'
                )
            
            # Trả về trạng thái exception
            return {
                'status': 'exception',
                'state': 'exception',
                'applicant_name': th_applicant.partner_name or th_applicant.name,
                'email': self.th_get_applicant_email(th_applicant) or 'N/A',
                'error_message': th_error_message
            }

    def th_send_emails_by_stage(self):
        """Gửi email theo giai đoạn với template tương ứng"""
        th_stage_groups = self.th_get_stage_groups()
        th_groups_with_template = [g for g in th_stage_groups if g['has_template']]

        th_total_sent = 0
        th_total_failed = 0
        th_stage_results = []

        for group in th_groups_with_template:
            stage = group['stage']
            template = group['template']
            applicants = group['applicants']

            # Lọc ứng viên có email
            th_valid_applicants = [
                a for a in applicants
                if self.th_get_applicant_email(a)
            ]

            th_sent_in_group = 0
            th_failed_in_group = 0
            th_failed_details = []

            for applicant in th_valid_applicants:
                # Gửi email trực tiếp qua SMTP và lấy trạng thái
                th_result = self.th_send_direct_email(template, applicant)
                
                # Xử lý kết quả dựa trên trạng thái trả về
                if th_result['state'] in ['sent', 'received']:
                    th_sent_in_group += 1
                    th_total_sent += 1
                elif th_result['state'] in ['exception', 'error']:
                    # Trạng thái cancel, exception
                    th_failed_in_group += 1
                    th_total_failed += 1
                    
                    # Lưu chi tiết lỗi
                    th_error_detail = f"{th_result['applicant_name']} ({th_result['email']}): {th_result.get('error_message', 'Lỗi không xác định')}"
                    th_failed_details.append(th_error_detail)

            # Lưu kết quả cho từng stage
            th_stage_results.append({
                'stage_name': stage.name,
                'template_name': template.name,
                'sent_count': th_sent_in_group,
                'failed_count': th_failed_in_group,
                'failed_details': th_failed_details
            })

        # Tạo thông báo kết quả chi tiết
        return self.th_create_result_notification(th_total_sent, th_total_failed, th_stage_results)

    def th_create_result_notification(self, th_total_sent, th_total_failed, th_stage_results):
        """Tạo thông báo kết quả gửi email dựa trên trạng thái mail"""
        if th_total_failed == 0:
            # Thành công hoàn toàn
            th_message_parts = [f"Đã gửi email thành công cho {th_total_sent} ứng viên"]

            # Chi tiết theo stage
            for result in th_stage_results:
                th_message_parts.append(
                    f"• {result['stage_name']}: {result['sent_count']} email ({result['template_name']})"
                )

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'success',
                    'message': '\n'.join(th_message_parts),
                    'sticky': False, 
                    'next': {
                        'type': 'ir.actions.act_window_close'
                    }
                }
            }
        else:
            # Có lỗi
            th_message_parts = [
                f"Kết quả gửi email:",
                f"• Thành công: {th_total_sent} ứng viên",
                f"• Thất bại: {th_total_failed} ứng viên",
                ""
            ]

            # Chi tiết theo stage
            for result in th_stage_results:
                if result['sent_count'] > 0:
                    th_message_parts.append(
                        f"• {result['stage_name']}: {result['sent_count']} thành công"
                    )
                if result['failed_count'] > 0:
                    th_message_parts.append(
                        f"• {result['stage_name']}: {result['failed_count']} thất bại"
                    )
                    # Thêm chi tiết lỗi
                    for detail in result['failed_details']:
                        th_message_parts.append(f"  - {detail}")

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'warning',
                    'message': '\n'.join(th_message_parts),
                    'sticky': True,
                }
            }

    def action_send_email(self):
        """Action chính để gửi email hoàng loạt theo giai đoạn"""
        self.ensure_one()

        # Validate dữ liệu đầu vào
        result = self.th_validate_applicants()

        # Nếu th_validate_applicants trả về action → có cảnh báo trùng
        if isinstance(result, dict) and result.get('type') == 'ir.actions.act_window':
            return result

        # Hiển thị confirmation dialog nếu gửi cho nhiều ứng viên
        if len(self.th_applicant_ids) > 5:
            return {
                'type': 'ir.actions.act_window',
                'name': _('Xác nhận gửi email'),
                'res_model': 'th.applicant.send.mail.confirm',
                'view_mode': 'form',
                'target': 'new',
                'context': {
                    'default_wizard_id': self.id,
                    'default_applicant_count': len(self.th_applicant_ids),
                },
                'reload': True,
            }

        # Gửi email theo giai đoạn
        return self.th_send_emails_by_stage()

    def th_force_send_email(self):
        """Gửi email mà không cần confirmation"""
        return self.th_send_emails_by_stage()

class ThApplicantSendMailConfirm(models.TransientModel):
    _name = 'th.applicant.send.mail.confirm'
    _description = 'Xác nhận gửi email hàng loạt'

    wizard_id = fields.Many2one('th.applicant.send.mail', string='Wizard', required=True)
    applicant_count = fields.Integer(string='Số lượng ứng viên', required=True)

    def action_confirm_send(self):
        """Xác nhận và gửi email"""
        self.ensure_one()
        return self.wizard_id.th_force_send_email()

    def action_cancel(self):
        """Hủy gửi email"""
        return {'type': 'ir.actions.act_window_close'}


class ThApplicantSendMailDuplicateConfirm(models.TransientModel):
    _name = 'th.applicant.send.mail.duplicate.confirm'
    _description = 'Xác nhận gửi lại email (đã gửi trước đó)'

    wizard_id = fields.Many2one('th.applicant.send.mail', required=True)
    message = fields.Html(string="Thông báo", readonly=True)

    def action_confirm_resend(self):
        """Người dùng xác nhận gửi lại dù đã gửi"""
        return self.wizard_id.th_force_send_email()

    def action_cancel(self):
        return {'type': 'ir.actions.act_window_close'}
