# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class MailMail(models.Model):
    """Mở rộng model mail.mail để thêm thông tin về phiếu lương"""
    _inherit = 'mail.mail'

    # Trường liên kết với phiếu lương
    th_payslip_id = fields.Many2one(
        'hr.payslip',
        string='Phiếu lương',
        compute='_compute_th_payslip_id',
        store=True,
        help="Phiếu lương liên quan đến email này"
    )

    @api.depends('mail_message_id', 'mail_message_id.model', 'mail_message_id.res_id')
    def _compute_th_payslip_id(self):
        """Tính toán phiếu lương từ mail_message_id"""
        for mail in self:
            if mail.mail_message_id and mail.mail_message_id.model == 'hr.payslip' and mail.mail_message_id.res_id:
                mail.th_payslip_id = mail.mail_message_id.res_id
            else:
                mail.th_payslip_id = False


class ThPayslipMailSent(models.Model):
    """Model view để hiển thị mail phiếu lương đã gửi cho nhân viên"""
    _name = 'th.payslip.mail.sent'
    _description = 'Mail phiếu lương đã gửi'
    _auto = False
    _order = 'th_employee_name, date desc'
    _rec_name = 'name'

    # Các trường hiển thị
    id = fields.Integer('ID', readonly=True)
    th_payslip_id = fields.Many2one('hr.payslip', string='Phiếu lương', readonly=True)
    th_employee_id = fields.Many2one('hr.employee', string='Nhân viên', readonly=True)
    th_employee_name = fields.Char('Tên nhân viên', readonly=True)
    th_department_name = fields.Char('Phòng ban', readonly=True)
    th_job_name = fields.Char('Vị trí công việc', readonly=True)
    th_payslip_run_name = fields.Char('Đợt lương', readonly=True)
    th_payslip_run_id = fields.Many2one('hr.payslip.run', string='Đợt lương', readonly=True)
    subject = fields.Char('Tiêu đề', readonly=True)
    email_to = fields.Char('Email đến', readonly=True)
    date = fields.Datetime('Ngày gửi', readonly=True)
    body_html = fields.Html('Nội dung', readonly=True)
    state = fields.Selection([
        ('outgoing', 'Đang gửi'),
        ('sent', 'Đã gửi'),
        ('exception', 'Lỗi'),
        ('cancel', 'Đã hủy'),
    ], string='Trạng thái', readonly=True)
    failure_reason = fields.Text('Lý do thất bại', readonly=True)
    name = fields.Char('Tên hiển thị', readonly=True)

    def init(self):

        self.env.cr.execute("""
                            CREATE
                            OR REPLACE VIEW th_payslip_mail_sent AS (
                SELECT 
                    mm.id,
                    hp.id as th_payslip_id,
                    he.id as th_employee_id,
                    he.name as th_employee_name,
                    hd.name as th_department_name,
                    hj.name as th_job_name,
                    hpr.name as th_payslip_run_name,
                    hpr.id as th_payslip_run_id,
                    msg.subject,
                    mm.email_to,
                    mm.create_date as date, 
                    mm.state,
                    mm.failure_reason,
                    COALESCE(mm.body_html, msg.body) as body_html,
                    CONCAT(he.name, ' - ', msg.subject) as name
                FROM mail_mail mm
                INNER JOIN mail_message msg ON mm.mail_message_id = msg.id
                INNER JOIN hr_payslip hp ON msg.res_id = hp.id
                LEFT JOIN hr_employee he ON hp.employee_id = he.id
                LEFT JOIN hr_department hd ON he.department_id = hd.id
                LEFT JOIN hr_job hj ON he.job_id = hj.id
                LEFT JOIN hr_payslip_run hpr ON hp.payslip_run_id = hpr.id
                WHERE msg.model = 'hr.payslip'
            )
                            """)
