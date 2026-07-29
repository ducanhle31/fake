# (Tạo file mới nếu chưa có)
from odoo import fields, models

class HrDepartment(models.Model):
    _inherit = 'hr.department'

    th_payslip_mail_template_id = fields.Many2one(
        'mail.template',
        string="Template gửi phiếu lương",
        help="Select the email template to use for sending payslips to employees of this department."
    )