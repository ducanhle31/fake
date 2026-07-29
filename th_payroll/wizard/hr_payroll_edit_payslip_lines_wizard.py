from odoo import api, fields, models, _


class HrPayrollEditPayslipLinesWizard(models.TransientModel):
    _inherit = 'hr.payroll.edit.payslip.lines.wizard'

    input_line_ids = fields.One2many('hr.payroll.edit.payslip.input.line', 'edit_payslip_lines_wizard_id', string='Dữ liệu nhập ngoài')

    def action_validate_edition(self):
        """Override phương thức gốc để xử lý thêm input_line_ids"""
        today = fields.Date.today()
        self.mapped('payslip_id.line_ids').unlink()
        self.mapped('payslip_id.worked_days_line_ids').unlink()
        self.mapped('payslip_id.input_line_ids').unlink() 
        
        for wizard in self:
            lines = [(0, 0, line) for line in wizard.line_ids._export_to_payslip_line()]
            worked_days_lines = [(0, 0, line) for line in wizard.worked_days_line_ids._export_to_worked_days_line()]
            input_lines = [(0, 0, line) for line in wizard.input_line_ids._export_to_input_line()]  # Thêm input lines
            
            wizard.payslip_id.with_context(payslip_no_recompute=True).write({
                'edited': True,
                'line_ids': lines,
                'worked_days_line_ids': worked_days_lines,
                'input_line_ids': input_lines,  # Ghi input lines vào payslip
                'compute_date': today
            })
            wizard.payslip_id.message_post(body=_('Phiếu lương này đã được chỉnh sửa thủ công bởi %s.', self.env.user.name))


class HrPayrollEditPayslipWorkedDaysLine(models.TransientModel):
    _inherit = 'hr.payroll.edit.payslip.worked.days.line'

    th_applicable_employee = fields.Selection([('official', 'Nhân viên chính thức'),
                                               ('probationary', 'Nhân viên thử việc')],
                                              string='Đối tượng áp dụng')
    
    # Trường tùy chỉnh để hiển thị lương 1 ngày công
    currency_id = fields.Many2one('res.currency', related='slip_id.company_id.currency_id', readonly=True)
    th_daily_wage = fields.Monetary(string='Lương 1 ngày công', compute='_compute_th_daily_wage', store=True, readonly=False)
    contract_id = fields.Many2one('hr.contract', string='Hợp đồng', related='slip_id.contract_id', store=True)
    
    @api.depends('contract_id.wage', 'contract_id.th_probation_wage', 'th_applicable_employee',
                 'slip_id.payslip_run_id.th_actual_working_days')
    def _compute_th_daily_wage(self):
        """Tính lương 1 ngày công dựa trên wage hoặc th_probation_wage"""
        for worked_days in self:
            if not worked_days.contract_id:
                worked_days.th_daily_wage = 0.0
                continue
            
            # Lấy số ngày công thực tế trong tháng
            actual_days = worked_days._get_actual_working_days_in_month()
            
            if not actual_days:
                worked_days.th_daily_wage = 0.0
                continue
            
            # Lấy mức lương áp dụng theo trạng thái
            if worked_days.th_applicable_employee == 'probationary':
                wage = worked_days.contract_id.th_probation_wage or 0.0
            else:
                wage = worked_days.contract_id.wage or 0.0
            
            worked_days.th_daily_wage = wage / actual_days if actual_days else 0.0
    
    @api.onchange('number_of_days', 'th_daily_wage', 'th_applicable_employee')
    def _onchange_amount(self):
        """Tính amount tự động khi thay đổi number_of_days hoặc th_daily_wage.
        Có bù chênh lệch làm tròn giữa các dòng cùng nhóm (contract + loại nhân viên).
        """
        for worked_days in self:
            if not worked_days.th_applicable_employee:
                continue
            worked_days.amount = worked_days.number_of_days * worked_days.th_daily_wage
        # Bù chênh lệch làm tròn cho các dòng cùng nhóm trong wizard
        self._th_onchange_adjust_rounding()
    
    def _th_onchange_adjust_rounding(self):
        """Bù chênh lệch làm tròn trong wizard, tương tự _th_adjust_rounding_diff trên model chính."""
        wizard = self.mapped('edit_payslip_lines_wizard_id')
        if not wizard:
            return
        all_lines = wizard.worked_days_line_ids.filtered(lambda l: l.th_applicable_employee)
        if not all_lines:
            return
        
        currency = self.env.company.currency_id
        # Nhóm theo contract + loại nhân viên
        groups = {}
        for line in all_lines:
            if not line.contract_id or line.number_of_days <= 0:
                continue
            group_key = (line.contract_id.id, line.th_applicable_employee)
            if group_key not in groups:
                actual_days = line._get_actual_working_days_in_month()
                if line.th_applicable_employee == 'probationary':
                    wage = line.contract_id.th_probation_wage or 0.0
                else:
                    wage = line.contract_id.wage or 0.0
                groups[group_key] = {
                    'lines': [],
                    'wage': wage,
                    'actual_days': actual_days,
                    'total_days': 0.0,
                }
            groups[group_key]['lines'].append(line)
            groups[group_key]['total_days'] += line.number_of_days
        
        for _key, group in groups.items():
            if len(group['lines']) <= 1 or not group['actual_days']:
                continue
            expected_total = currency.round(group['wage'] / group['actual_days'] * group['total_days'])
            actual_total = sum(currency.round(l.amount) for l in group['lines'])
            diff = expected_total - actual_total
            if diff:
                biggest_line = max(group['lines'], key=lambda l: l.number_of_days)
                biggest_line.amount = currency.round(biggest_line.amount) + diff
    
    
    def _get_actual_working_days_in_month(self):
        """Lấy số ngày làm việc thực tế trong tháng của payslip"""
        self.ensure_one()
        
        if self.slip_id.payslip_run_id and self.slip_id.payslip_run_id.th_actual_working_days:
            return self.slip_id.payslip_run_id.th_actual_working_days
        
        if not self.contract_id or not self.contract_id.resource_calendar_id:
            return 0.0
        
        # Tính toán dựa trên tháng của payslip
        if self.slip_id.date_from:
            payslip_run_model = self.env['hr.payslip.run']
            return payslip_run_model._compute_working_days_for_period(self.slip_id.date_from)
        
        return 0.0

    def _export_to_worked_days_line(self):
        return [{
            'name': line.name,
            'sequence': line.sequence,
            'code': line.code,
            'work_entry_type_id': line.work_entry_type_id.id,
            'th_applicable_employee': line.th_applicable_employee,
            'number_of_days': line.number_of_days,
            'number_of_hours': line.number_of_hours,
            'amount': line.amount,
            'contract_id': line.contract_id.id if line.contract_id else False,
            'th_daily_wage': line.th_daily_wage,
            'th_manually_edited': True,  # Đánh dấu đã chỉnh sửa thủ công
            'payslip_id': line.slip_id.id
        } for line in self]


class HrPayrollEditPayslipInputLine(models.TransientModel):
    _name = 'hr.payroll.edit.payslip.input.line'
    _description = 'Chỉnh sửa dòng dữ liệu nhập ngoài trong wizard'

    name = fields.Char(string='Mô tả')
    slip_id = fields.Many2one(related="edit_payslip_lines_wizard_id.payslip_id", string='Phiếu lương')
    sequence = fields.Integer(string='Thứ tự', default=10)
    input_type_id = fields.Many2one('hr.payslip.input.type', string='Loại dữ liệu', required=True)
    code = fields.Char(related='input_type_id.code', string='Mã', readonly=True)
    amount = fields.Float(string='Số lượng',help='Giá trị dùng để tính toán trong các quy tắc lương')
    th_quantity = fields.Float(string='Số lượng')
    contract_id = fields.Many2one(related='slip_id.contract_id', string='Hợp đồng')

    edit_payslip_lines_wizard_id = fields.Many2one('hr.payroll.edit.payslip.lines.wizard', required=True, ondelete='cascade')

    def _export_to_input_line(self):
        return [{
            'name': line.name,
            'sequence': line.sequence,
            'input_type_id': line.input_type_id.id,
            'amount': line.amount,
            'th_quantity': line.th_quantity,
            'payslip_id': line.slip_id.id,
            'contract_id': line.contract_id.id,
        } for line in self]
