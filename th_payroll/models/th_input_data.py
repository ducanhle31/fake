from datetime import date
import calendar
from odoo import models, fields, api


class ThInputData(models.Model):
    _name = "th.input.data"
    _description = "Dữ liệu nhập Payroll"

    th_employee_code = fields.Char(string='Mã nhân viên')
    th_employee_id = fields.Many2one('hr.employee', string='Họ và tên', compute='_compute_th_employee_id', 
                                    store=True)
    th_input_type_id = fields.Many2one('hr.payslip.input.type', string="Loại nhập liệu", required=True)

    th_quantity = fields.Float(string="Số lượng")
    th_price = fields.Float(string="Đơn giá")
    th_total = fields.Float(string="Tổng tiền", compute='_compute_th_total', store=True)

    th_period = fields.Char(string="Kỳ lương")

    th_state = fields.Selection([
        ('pending', "Chờ xử lý"),
        ('settled', "Xử lý quyết toán"),
        ('advance', "Xử lý tạm ứng"),
        ('cancel', "Hủy"),
    ], default='pending', string="Trạng thái")

    
    @api.depends('th_quantity', 'th_price')
    def _compute_th_total(self):
        for record in self:
            record.th_total = (record.th_quantity or 0.0) * (record.th_price or 0.0)
            
    
    @api.depends('th_employee_code')
    def _compute_th_employee_id(self):
        # Tự động tìm nhân viên dựa trên mã nhân viên khi import
        for record in self:
            if record.th_employee_code:
                emp = self.env['hr.employee'].search([('registration_number', '=', record.th_employee_code)], limit=1)
                record.th_employee_id = emp.id if emp else False
            else:
                record.th_employee_id = False

    @api.onchange('th_input_type_id', 'th_quantity', 'th_price')
    def _onchange_changes_state(self):
        if self.th_state in ('settled', 'advance', 'cancel'):
            self.th_state = 'pending'

    @api.model
    def _th_get_period_date_range(self, period):
        """Đổi kỳ lương MM/YYYY thành khoảng ngày đầu-tháng và cuối-tháng."""
        try:
            month_str, year_str = (period or '').split('/')
            month = int(month_str)
            year = int(year_str)
        except Exception:
            return False, False

        if month < 1 or month > 12:
            return False, False

        last_day = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)

    def _th_collect_related_payslip_input_ids(self):
        """Lấy danh sách dòng dữ liệu nhập ngoài cần xóa cùng với bản ghi th.input.data."""
        input_ids = set()
        payslip_obj = self.env['hr.payslip']
        payslip_input_obj = self.env['hr.payslip.input']

        for record in self:
            if not record.th_employee_id or not record.th_input_type_id or not record.th_period:
                continue

            date_from, date_to = self._th_get_period_date_range(record.th_period)
            if not date_from or not date_to:
                continue

            payslips = payslip_obj.search([
                ('employee_id', '=', record.th_employee_id.id),
                ('date_from', '<=', date_to),
                ('date_to', '>=', date_from),
            ])
            if not payslips:
                continue

            matched_inputs = payslip_input_obj.search([
                ('payslip_id', 'in', payslips.ids),
                ('input_type_id', '=', record.th_input_type_id.id),
            ])
            input_ids.update(matched_inputs.ids)

        return list(input_ids)

    def unlink(self):
        """Khi xóa dữ liệu import ngoài, đồng bộ xóa dòng input trên phiếu lương."""
        related_input_ids = []
        if not self.env.context.get('th_skip_sync_payslip_input_delete'):
            related_input_ids = self._th_collect_related_payslip_input_ids()

        result = super().unlink()

        if related_input_ids:
            self.env['hr.payslip.input'].browse(related_input_ids).unlink()
        return result