# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class MailMail(models.Model):
    """Mở rộng model mail.mail để thêm thông tin về ứng viên"""
    _inherit = 'mail.mail'
    
    # Trường liên kết với ứng viên
    th_applicant_id = fields.Many2one(
        'hr.applicant',
        string='Ứng viên',
        compute='_compute_th_applicant_id',
        store=True,
        help="Ứng viên nhận email này"
    )
    
    @api.depends('mail_message_id', 'mail_message_id.model', 'mail_message_id.res_id')
    def _compute_th_applicant_id(self):
        """Tính toán ứng viên từ mail_message_id"""
        for mail in self:
            if mail.mail_message_id and mail.mail_message_id.model == 'hr.applicant' and mail.mail_message_id.res_id:
                mail.th_applicant_id = mail.mail_message_id.res_id
            else:
                mail.th_applicant_id = False


class ThApplicantMailSent(models.Model):
    """Model view để hiển thị mail đã gửi cho ứng viên"""
    _name = 'th.applicant.mail.sent'
    _description = 'Mail đã gửi cho ứng viên'
    _auto = False 
    _order = 'th_applicant_name, date desc'
    _rec_name = 'name'
    
    # Các trường hiển thị
    id = fields.Integer('ID', readonly=True)
    th_applicant_id = fields.Many2one('hr.applicant', string='Ứng viên', readonly=True)
    th_applicant_name = fields.Char('Tên ứng viên', readonly=True)
    th_job_name = fields.Char('Vị trí ứng tuyển', readonly=True)
    th_stage_name = fields.Char('Giai đoạn', readonly=True)
    subject = fields.Char('Tiêu đề', readonly=True)
    email_to = fields.Char('Email đến', readonly=True)
    email_from = fields.Char('Email từ', readonly=True)
    date = fields.Datetime('Ngày gửi', readonly=True)
    state = fields.Selection([
        ('outgoing', 'Đang gửi'),
        ('sent', 'Đã gửi'),
        ('received', 'Đã nhận'),
        ('exception', 'Lỗi'),
        ('cancel', 'Đã hủy'),
    ], string='Trạng thái', readonly=True)
    body_html = fields.Html('Nội dung', readonly=True)
    failure_reason = fields.Text('Lý do thất bại', readonly=True)
    name = fields.Char('Tên hiển thị', readonly=True)
    
    def init(self):
        """Tạo SQL view để hiển thị mail đã gửi cho ứng viên"""
        tools = self.env['ir.model.data']
        # Tạo lại view với cấu trúc mới
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW th_applicant_mail_sent AS (
                SELECT 
                    mm.id,
                    ha.id as th_applicant_id,
                    COALESCE(ha.partner_name, ha.name) as th_applicant_name,
                    COALESCE(hj.name->>'vi_VN', hj.name->>'en_US', hj.name::text) as th_job_name,
                    COALESCE(hrs.name->>'vi_VN', hrs.name->>'en_US', hrs.name::text) as th_stage_name,
                    msg.subject,
                    mm.email_to,
                    msg.email_from,
                    msg.date,
                    mm.state,
                    COALESCE(mm.body_html, msg.body) as body_html,
                    mm.failure_reason,
                    CONCAT(COALESCE(ha.partner_name, ha.name), ' - ', msg.subject) as name
                FROM mail_mail mm
                INNER JOIN mail_message msg ON mm.mail_message_id = msg.id
                INNER JOIN hr_applicant ha ON msg.model = 'hr.applicant' AND msg.res_id = ha.id
                LEFT JOIN hr_job hj ON ha.job_id = hj.id
                LEFT JOIN hr_recruitment_stage hrs ON ha.stage_id = hrs.id
                WHERE msg.model = 'hr.applicant' 
                    AND msg.res_id IS NOT NULL
                    AND ha.id IS NOT NULL
                ORDER BY th_applicant_name, msg.date DESC
            )
        """)
