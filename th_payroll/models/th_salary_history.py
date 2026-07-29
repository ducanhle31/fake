from odoo import models, fields, api
from odoo.exceptions import UserError


class ThSalaryHistory(models.Model):
    _name = 'th.salary.history'
    _description = 'Lịch sử lương và chức vụ'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "create_date desc"

    th_contract_id = fields.Many2one('hr.contract', string='Hợp đồng')
    th_job_id = fields.Many2one('hr.job', string='Chức vụ', tracking=True)
    th_department_id = fields.Many2one('hr.department', string='Phòng ban', tracking=True)
    th_basic_wage = fields.Monetary(string='Lương cơ bản', currency_field='th_currency_id', tracking=True)
    th_responsibility_allowance = fields.Monetary(string='Phụ cấp trách nhiệm', currency_field='th_currency_id', tracking=True)
    th_social_insurance_salary = fields.Monetary(string='Mức đóng BHXH', currency_field='th_currency_id', tracking=True)
    th_effective_date = fields.Date(string='Ngày hiệu lực', tracking=True)
    th_end_date = fields.Date(string='Ngày kết thúc', tracking=True)
    th_state = fields.Selection([
        ('active', 'Đang áp dụng'),
        ('expired', 'Đã hết hiệu lực')
    ], string='Trạng thái', default='active', tracking=True)
    th_currency_id = fields.Many2one(
        'res.currency',
        string='Loại tiền',
        default=lambda self: self.env.company.currency_id,
    )

    def write(self, vals):
        """Ghi log note khi thay đổi ngày hiệu lực hoặc ngày kết thúc."""

        for record in self:
            changes = []

            # Ghi log khi thay đổi ngày hiệu lực
            if 'th_effective_date' in vals:
                old = record.th_effective_date
                new = vals.get('th_effective_date')
                if old != new:
                    changes.append(f"Ngày hiệu lực: từ {old} ➝ {new}")

            # Ghi log khi thay đổi ngày kết thúc
            if 'th_end_date' in vals:
                old = record.th_end_date
                new = vals.get('th_end_date')
                if old != new:
                    changes.append(f"Ngày kết thúc: từ {old} ➝ {new}")

            # Nếu có thay đổi → tạo log note
            if changes:
                message = " **Cập nhật lịch sử lương:**\n" + "<br/>".join(changes)
                record.th_contract_id.message_post(body=message)

        return super(ThSalaryHistory, self).write(vals)
