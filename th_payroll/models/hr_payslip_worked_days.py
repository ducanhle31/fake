from odoo import models, fields, api
from odoo.tools import float_round


class HrPayslipWorkedDays(models.Model):
    _inherit = 'hr.payslip.worked_days'
    # Sắp xếp mặc định dùng _order
    _order = 'th_applicable_employee desc'

    number_of_days = fields.Float(string='Số ngày công')
    th_applicable_employee = fields.Selection([('official', 'Nhân viên chính thức'),
                                               ('probationary', 'Nhân viên thử việc')],
                                              string='Đối tượng áp dụng')
    
    contract_id = fields.Many2one('hr.contract', string='Hợp đồng', store=True, compute=False, readonly=False, related=False,help="Hợp đồng áp dụng cho dòng công này")
    
    # Tiền tệ cho trường Monetary
    currency_id = fields.Many2one('res.currency', related='payslip_id.company_id.currency_id', readonly=True)
    th_daily_wage = fields.Float(string='Lương 1 ngày công',compute='_compute_th_daily_wage',store=True,digits=(16, 10))
    
    # Cờ đánh dấu dòng này đã được chỉnh sửa thủ công
    th_manually_edited = fields.Boolean(
        string='Đã chỉnh sửa thủ công', 
        default=False, 
        copy=False,
        help='Đánh dấu dòng này đã được chỉnh sửa thủ công qua wizard, không tự động tính lại amount'
    )
    
    @api.model_create_multi
    def create(self, vals_list):
        """Override create để gán lại hỗ trợ nhiều hợp đồng cho từng loại công.
        """
        for vals in vals_list:
            # Chỉ fallback nếu không có contract_id trong values
            if 'contract_id' not in vals and 'payslip_id' in vals:
                payslip = self.env['hr.payslip'].browse(vals['payslip_id'])
                if payslip and payslip.contract_id:
                    vals['contract_id'] = payslip.contract_id.id
        
        return super().create(vals_list)
    
    @api.depends('contract_id.wage', 'contract_id.th_probation_wage', 'th_applicable_employee',
                 'payslip_id.payslip_run_id.th_actual_working_days', 'th_manually_edited')
    def _compute_th_daily_wage(self):
        """
        Tính lương 1 ngày công dựa trên wage hoặc th_probation_wage
        """
        for worked_days in self:
            # Bỏ qua nếu đã chỉnh sửa thủ công
            if worked_days.th_manually_edited:
                continue
            
            # Bỏ qua nếu payslip không ở trạng thái draft/verify
            if worked_days.payslip_id.state not in ['draft', 'verify']:
                continue
            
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
            
            worked_days.th_daily_wage = float_round(
                wage / actual_days if actual_days else 0.0,
                precision_digits=10,
            )
    
    @api.depends('is_paid', 'number_of_days', 'number_of_hours', 'payslip_id', 'contract_id.wage', 
            'contract_id.th_probation_wage', 'payslip_id.sum_worked_hours',
            'th_applicable_employee', 'payslip_id.date_from', 'payslip_id.date_to',
            'payslip_id.payslip_run_id.th_actual_working_days', 'th_manually_edited')
    def _compute_amount(self):
        """
        Override để tính amount theo công thức tùy chỉnh.
        Sử dụng th_daily_wage (đã round theo currency) để đảm bảo khớp với salary rule cũng dùng th_daily_wage.
        Có bù chênh lệch làm tròn (rounding adjustment) giữa các dòng cùng nhóm.
        """
        rounding_groups = {}
        
        for worked_days in self:
            # Bỏ qua nếu đã chỉnh sửa thủ công - GIỮ NGUYÊN amount đã nhập
            if worked_days.th_manually_edited:
                continue
            
            # Bỏ qua nếu payslip không ở trạng thái draft/verify
            if worked_days.payslip_id.state not in ['draft', 'verify']:
                continue
            if not worked_days.contract_id or worked_days.code == 'OUT':
                worked_days.amount = 0
                continue
            
            if not worked_days.th_applicable_employee:
                # Gọi super trên recordset để giữ hành vi gốc
                super(HrPayslipWorkedDays, self)._compute_amount()
                continue
            
            # Sử dụng th_daily_wage (đã round theo currency) để tính amount
            # Đảm bảo khớp với salary rule cũng dùng th_daily_wage
            if worked_days.payslip_id and worked_days.number_of_days > 0 and worked_days.contract_id:
                daily_wage = worked_days.th_daily_wage or 0.0
                
                if daily_wage:
                    worked_days.amount = daily_wage * worked_days.number_of_days
                    
                    # Nhóm theo payslip + contract + loại nhân viên để bù chênh lệch làm tròn
                    group_key = (worked_days.payslip_id.id,
                                 worked_days.contract_id.id,
                                 worked_days.th_applicable_employee)
                    if group_key not in rounding_groups:
                        rounding_groups[group_key] = {
                            'lines': [],
                            'daily_wage': daily_wage,
                            'total_days': 0.0,
                        }
                    rounding_groups[group_key]['lines'].append(worked_days)
                    rounding_groups[group_key]['total_days'] += worked_days.number_of_days
                else:
                    worked_days.amount = 0
            else:
                worked_days.amount = 0
        
        # Bù chênh lệch làm tròn: đảm bảo tổng amount khớp với daily_wage * tổng_ngày
        self._th_adjust_rounding_diff(rounding_groups)

    def _th_adjust_rounding_diff(self, rounding_groups):
        """
        Bù chênh lệch do làm tròn Monetary khi tính amount trên nhiều dòng.
        Kỹ thuật "largest remainder":
        - Tính tổng kỳ vọng = round(wage / actual_days * tổng_ngày_công) → round 1 lần
        - Tính tổng thực tế = sum(amount đã round từng dòng)
        - Bù chênh lệch vào dòng có number_of_days lớn nhất
        """
        currency = self.env.company.currency_id
        for _key, group in rounding_groups.items():
            if len(group['lines']) <= 1:
                continue

            daily_wage = group['daily_wage']
            total_days = group['total_days']

            # Tổng kỳ vọng: daily_wage * tổng_ngày rồi round 1 lần
            # Khớp với cách salary rule tính: result_qty * result (= tổng_ngày * daily_wage)
            expected_total = currency.round(daily_wage * total_days)
            actual_total = sum(currency.round(line.amount) for line in group['lines'])

            diff = expected_total - actual_total
            if diff:
                biggest_line = max(group['lines'], key=lambda l: l.number_of_days)
                biggest_line.amount = currency.round(biggest_line.amount) + diff

    def _get_actual_working_days_in_month(self):
        """
        Lấy số ngày làm việc thực tế trong tháng của payslip
        """
        self.ensure_one()
        
        # Ưu tiên lấy từ payslip_run
        if self.payslip_id.payslip_run_id and self.payslip_id.payslip_run_id.th_actual_working_days:
            return self.payslip_id.payslip_run_id.th_actual_working_days
        
        if not self.contract_id or not self.contract_id.resource_calendar_id:
            return 0.0
        
        # Tính toán dựa trên tháng của payslip
        if self.payslip_id.date_from:
            payslip_run_model = self.env['hr.payslip.run']
            return payslip_run_model._compute_working_days_for_period(self.payslip_id.date_from)
        
        return 0.0
