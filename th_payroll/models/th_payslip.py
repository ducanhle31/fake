# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from dateutil.rrule import rrule, DAILY
from datetime import timedelta, datetime, date
from decimal import Decimal, ROUND_HALF_UP
import math
import calendar
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class ThPayslip(models.Model):
    _inherit = 'hr.payslip'

    # Thông tin cơ bản 
    th_employee_code = fields.Char(string='Mã nhân viên',related='employee_id.registration_number')

    # Thông tin chức danh và đơn vị 
    th_job_title = fields.Many2one('hr.job',string='Chức danh',related='contract_id.job_id',)
    th_job_code = fields.Char(string='Mã chức danh',related='contract_id.job_id.name')
    th_department_id = fields.Many2one('hr.department',string='Đơn vị',related='employee_id.department_id',)
    th_department_code = fields.Char(string='Mã đơn vị',compute='_compute_th_department_code',)
    #  Email công việc 
    th_work_email = fields.Char(string='Email công việc',related='employee_id.work_email',)

    #  Thông tin hợp đồng và mốc thời gian 
    th_joined_date = fields.Date(string='Ngày vào làm',related='employee_id.th_joined_date',)
    th_probation_end_date = fields.Date(string='Ngày kết thúc thử việc',related='employee_id.th_probation_end_date',)
    th_official_date = fields.Date(string='Ngày chính thức',related='employee_id.th_employee_official_promotion_date',)
    th_last_working_date = fields.Date(string='Ngày làm việc cuối cùng',related='employee_id.th_employee_quit_date', store=True)
    th_maternity_leave_start = fields.Date(string='Ngày bắt đầu nghỉ thai sản',related='employee_id.th_maternity_leave_start_date',)
    th_maternity_leave_end = fields.Date(string='Ngày kết thúc nghỉ thai sản',related='employee_id.th_maternity_leave_end_date',)

    #  Thuế & BHXH 
    th_tax_identification = fields.Char(string='Mã số thuế',related='employee_id.th_tax_no',)
    th_dependent_count = fields.Integer(string='Số người phụ thuộc',related='employee_id.children',)
    th_social_insurance_salary = fields.Monetary(string='Mức lương đóng BHXH',related='contract_id.th_social_insurance_salary',currency_field='currency_id',)
    th_rank_code_id = fields.Many2one('th.rank.code',string='Ngạch/Bậc',related='employee_id.th_rank_code_id')

    #  Lương & phụ cấp cơ bản 
    th_responsibility_allowance = fields.Monetary(string='Phụ cấp trách nhiệm',related='contract_id.th_responsibility_allowance',currency_field='currency_id',)
    th_basic_wage = fields.Monetary(string='Lương cơ bản',related='contract_id.wage',currency_field='currency_id',)

    th_complaint_date = fields.Date(string='Ngày khiếu nại')
    th_complaint_reason = fields.Text(string='Lý do khiếu nại')
    th_complaint_status = fields.Selection([
        ('new', 'Mới'),
        ('processing', 'Đang xử lý'),
        ('resolved', 'Đã giải quyết'),
        ('rejected', 'Từ chối')
    ], string='Trạng thái')
    th_complaint_handler_id = fields.Many2one('res.users', string='Người xử lý khiếu nại')
    th_complaint_response = fields.Text(string='Phản hồi của kế toán')
    th_is_severance_payslip = fields.Boolean(string="Là phiếu lương quyết toán thôi việc",
                                             compute='_compute_th_is_severance_payslip',
                                             store=True,
                                             default=False)
    state_send_mail = fields.Selection([
        ('outgoing', 'Đang gửi'),
        ('sent', 'Đã gửi'),
        ('exception', 'Lỗi'),
        ('cancel', 'Đã hủy'),
    ], string='Trạng thái gửi mail', readonly=True)

    def th_action_complain(self):
        self.ensure_one()
        return {
            'name': 'Khiếu nại phiếu lương',
            'type': 'ir.actions.act_window',
            'res_model': 'th.payslip.complaint.wizard',
            'context': {
                'default_th_payslip_id': self.id,
            },
            'views': [(self.env.ref('th_payroll.th_payslip_complaint_wizard_form').id, 'form')],
            'view_mode': 'form',
            'target': 'new',
        }

    def th_action_confirm_complaint_resolved(self):
        """Mở dialog xác nhận ở trạng thái Đã giải quyết."""
        if self.th_complaint_response.strip() == '':
            raise UserError('Vui lòng nhập phản hồi trước khi xác nhận hoàn thành xử lý khiếu nại.')
        return self._th_open_complaint_confirm_wizard('resolved')

    def th_action_confirm_complaint_rejected(self):
        """Mở dialog xác nhận ở trạng thái Từ chối."""
        if self.th_complaint_response.strip() == '':
            raise UserError('Vui lòng nhập phản hồi trước khi xác nhận hoàn thành xử lý khiếu nại.')
        return self._th_open_complaint_confirm_wizard('rejected')

    def _th_open_complaint_confirm_wizard(self, status):
        """Trả về action mở wizard xác nhận hoàn tất xử lý khiếu nại."""
        self.ensure_one()

        if status not in ('resolved', 'rejected'):
            raise UserError('Trạng thái khiếu nại không hợp lệ.')

        if not self.th_complaint_date:
            raise UserError('Chưa có khiếu nại để xác nhận.')

        return {
            'name': 'Xác nhận xử lý khiếu nại',
            'type': 'ir.actions.act_window',
            'res_model': 'th.payslip.complaint.confirm.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_th_payslip_id': self.id,
                'default_th_new_status': status,
                'default_th_complaint_response': self.th_complaint_response,
            },
            'views': [(self.env.ref('th_payroll.th_payslip_complaint_confirm_wizard_form').id, 'form')],
        }
    
    def th_action_edit_and_process(self):
        """Mở wizard chỉnh sửa phiếu lương và chuyển trạng thái khiếu nại sang processing."""
        self.ensure_one()
        
        # Chuyển trạng thái sang processing nếu đang ở new
        if self.th_complaint_status == 'new':
            self.write({'th_complaint_status': 'processing'})
        
        # Gọi action chỉnh sửa phiếu lương
        return self.action_edit_payslip_lines()
    
    def th_action_compute_sheet_and_process(self):
        """Tính lại phiếu lương và chuyển trạng thái khiếu nại sang processing."""
        self.ensure_one()
        
        # Chuyển trạng thái sang processing nếu đang ở new
        if self.th_complaint_status == 'new':
            self.write({'th_complaint_status': 'processing'})
        
        # Tính lại phiếu lương
        return self.compute_sheet()
    
    def write(self, vals):
        """Override write để chặn và mở wizard khi thay đổi trạng thái sang resolved/rejected."""
        if 'th_complaint_status' in vals:
            new_status = vals['th_complaint_status']
            
            # Chỉ chặn khi đổi sang resolved/rejected và không có flag bỏ qua
            if new_status in ('resolved', 'rejected') and not self._context.get('skip_complaint_confirm_dialog'):
                for record in self:
                    old_status = record.th_complaint_status
                    
                    if old_status not in ('resolved', 'rejected'):
                        status_label = dict(record._fields["th_complaint_status"].selection).get(new_status, new_status)
                        raise UserError(
                            f'Không thể chuyển trạng thái sang "{status_label}" trực tiếp.\n\n'
                            f'Vui lòng sử dụng nút "Đánh dấu {status_label}" ở header để xác nhận qua hộp thoại.'
                        )
        result = super(ThPayslip, self).write(vals)
        
        # Kiểm tra nếu có thay đổi trạng thái khiếu nại
        if 'th_complaint_status' in vals:
            new_status = vals['th_complaint_status']
            if new_status in ('resolved', 'rejected'):
                if not self._context.get('skip_complaint_log'):
                    for record in self:
                        status_labels = {
                            'resolved': 'Đã giải quyết',
                            'rejected': 'Từ chối'
                        }
                        status_label = status_labels.get(new_status, new_status)
                        message = f"<p><strong>Xử lý khiếu nại phiếu lương: {status_label}</strong></p>"
                        message += f"<p><strong>Lý do khiếu nại:</strong> {record.th_complaint_reason}</p>"
                        message += f"<p><strong>Ngày khiếu nại:</strong> {record.th_complaint_date}</p>"
                        message += f"<p><strong>Ngày xử lý khiếu nại:</strong> {fields.Date.today()}</p>"
                        if record.th_complaint_response:
                            message += f"<p><strong>Phản hồi:</strong> {record.th_complaint_response}</p>"
                        
                        record.message_post(
                            body=message,
                            message_type='notification',
                            subtype_xmlid='mail.mt_note'
                        )
        return result
    
    #  Computed Methods
    @api.depends('th_department_id')
    def _compute_th_department_code(self):
        """Tính toán mã đơn vị từ department"""
        for record in self:
            if record.th_department_id:
                record.th_department_code = record.th_department_id.complete_name or record.th_department_id.name
            else:
                record.th_department_code = False
    def action_refresh_from_work_entries(self):
            """
            Tính lại phiếu lương: giữ nguyên worked_days đã chỉnh sửa, chỉ tính lại line_ids (salary rules).
            """
            for p in self:
                # Cho phép nếu ở trạng thái draft hoặc verify
                if p.state in ['draft', 'verify']:
                    continue
                # Cho phép nếu done nhưng đang có khiếu nại
                if p.state == 'done' and p.th_complaint_status in ['new', 'processing']:
                    continue
                # Không cho phép các trường hợp khác
                raise UserError(_('Không thể tính lại phiếu lương. Phiếu lương phải ở trạng thái nháp, đang chờ, hoặc đang được khiếu nại.'))

            # Xóa các line_ids (salary rules) để tính lại, giữ nguyên worked_days_line_ids
            for payslip in self:
                payslip.line_ids.unlink()
                
            # Giữ edited = True nếu có dữ liệu đã chỉnh sửa thủ công để tránh bị sync lại từ work entries
            # Đảm bảo compute_sheet() sẽ skip _th_sync_attendance_to_worked_days()
            for payslip in self:
                has_manual_edits = any(wd.th_manually_edited for wd in payslip.worked_days_line_ids)
                if not has_manual_edits:
                    payslip.write({'edited': False})
            
            return self.compute_sheet()
    
    def action_reset_edits_and_recompute(self):
        """Hủy tất cả chỉnh sửa thủ công và tính lại phiếu lương."""
        for p in self:
            if p.state in ['draft', 'verify']:
                continue
            if p.state == 'done' and p.th_complaint_status in ['new', 'processing']:
                continue
            raise UserError(_('Không thể hủy chỉnh sửa và tính lại phiếu lương. Phiếu lương phải ở trạng thái nháp, đang chờ, hoặc đang được khiếu nại.'))

        # Hủy tất cả chỉnh sửa thủ công trên worked_days_line_ids
        for payslip in self:
            payslip.worked_days_line_ids.write({'th_manually_edited': False})

        self.write({'edited': False})

        return self.compute_sheet()
        
    def compute_sheet(self):
        """Override compute_sheet để xử lý lại dữ liệu chờ mỗi khi tính lương đợt.
        Cho phép tính toán lại khi phiếu lương ở trạng thái done nhưng đang có khiếu nại.
        """
        for run in self:
            # Lưu trạng thái gốc để khôi phục sau
            original_state = run.state
            
            # Nếu phiếu lương đã hoàn thành nhưng đang có khiếu nại, tạm thời chuyển về verify để tính toán
            if run.state == 'done' and run.th_complaint_status in ['new', 'processing']:
                run.sudo().write({'state': 'verify'})
            
            try:
                if run.edited:
                    super().compute_sheet()
                    continue
                run._th_sync_attendance_to_worked_days()
                if run.payslip_run_id:
                    run.payslip_run_id._th_process_pending_input_data()
                super().compute_sheet()
                
                # Kiểm tra phiếu lương tạm ứng và cập nhật
                if run.payslip_run_id:
                    advance_slips = self.search([('payslip_run_id', '=', run.payslip_run_id.th_advance_salary_id.id)])
                    if advance_slips:
                        run.input_line_ids.unlink()
                        run.write({
                            'input_line_ids': [(0, 0, {
                                'input_type_id': self.env.ref('th_payroll.th_input_type_advance_salary').id,
                                'name': 'Tạm ứng lương',
                                'amount': advance_slips.line_ids.filtered(lambda l: l.code == 'NET').total,
                            })]
                        })
                    else:
                        if run.payslip_run_id.th_run_type == 'advance':
                            net_salary = run.line_ids.filtered(lambda l: l.code == 'NET')
                            if net_salary:
                                net_salary.update({
                                    'rate': run.payslip_run_id.th_advance_rate,
                                })
                                if run.payslip_run_id.th_rounding_rule == 'round_to_thousands':
                                    total_rounded = math.ceil(net_salary.total / 1000) * 1000
                                elif run.payslip_run_id.th_rounding_rule == 'round_to_tens_thousands':
                                    total_rounded = math.ceil(net_salary.total / 10000) * 10000
                                elif run.payslip_run_id.th_rounding_rule == 'round_to_hundred_thousands':
                                    total_rounded = math.ceil(net_salary.total / 100000) * 100000
                                else:
                                    total_rounded = net_salary.total
                                net_salary.update({
                                    'total': total_rounded,
                                })
                                
                                total_salary = run.line_ids.filtered(lambda l: l.code == 'TOTAL')
                                if total_salary:
                                    advance_salary = sum(run.line_ids.filtered(lambda l: l.code == 'ADVANCE').mapped('total'))
                                    adv_arrear_cf = sum(run.line_ids.filtered(lambda l: l.code == 'ADV_ARREAR_CF').mapped('total'))
                                    total_salary_value = total_rounded + adv_arrear_cf - advance_salary
                                    total_salary.update({
                                        'amount': total_salary_value if total_salary_value > 0 else 0,
                                        'total': total_salary_value if total_salary_value > 0 else 0,
                                    })
            finally:
                # Khôi phục lại trạng thái gốc nếu đã thay đổi
                if run.state != original_state and original_state == 'done':
                    run.sudo().write({'state': original_state})
        return
    
    def _th_sync_attendance_to_worked_days(self):
        """
        Đồng bộ dữ liệu attendance vào worked_days trước khi tính lương
        """
        self.ensure_one()
        contracts = self._get_contracts_in_period()
        attendance_contracts = contracts.filtered(lambda c: c.work_entry_source == 'attendance')
        
        if not attendance_contracts:
            return
        
        calendar_leave = self.env['hr.work.entry.type'].search([
            ('th_is_resource_calendar_leave', '=', True)
        ], limit=1)
        
        # Xóa các dòng: WORK100, nghỉ phép, và nghỉ lễ, chỉ những dòng chưa chỉnh sửa thủ công
        old_worked_days = self.worked_days_line_ids.filtered(
            lambda l: not l.th_manually_edited and (
                l.code in ['WORK100'] or 
                l.work_entry_type_id.is_leave or
                (calendar_leave and l.work_entry_type_id.id == calendar_leave.id)
            )
        )
        old_worked_days.unlink()
        
        worked_days_values = self._get_worked_day_lines_values()
        
        if worked_days_values:
            self.write({
                'worked_days_line_ids': [(0, 0, vals) for vals in worked_days_values]
            })

    def _get_contracts_in_period(self):
        """Lấy tất cả hợp đồng của nhân viên trong kỳ lương, sắp xếp theo ngày bắt đầu"""
        self.ensure_one()
        return self.env['hr.contract'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', 'in', ['open', 'close']),
            '|',
            '&', ('date_start', '<=', self.date_to),
                 '|', ('date_end', '>=', self.date_from), ('date_end', '=', False),
            '&', ('date_start', '>=', self.date_from), ('date_start', '<=', self.date_to)
        ], order='date_start')

    def _get_worked_day_lines(self, domain=None, check_out_of_contract=True):
        """
        Override để xử lý nhiều hợp đồng trong cùng kỳ lương
        - Tách công theo từng hợp đồng (thử việc/chính thức)
        - Thêm công 'Out of Contract' cho khoảng trống giữa các hợp đồng
        """
        res = []
        self.ensure_one()

        if not self.contract_id or not self.contract_id.resource_calendar_id:
            return res

        # Lấy worked days values đã tách theo hợp đồng
        res = self._get_worked_day_lines_values(domain=domain)

        if not check_out_of_contract:
            return res

        # Tìm tất cả hợp đồng trong kỳ
        contracts = self._get_contracts_in_period()

        if not contracts:
            return res

        # Tính khoảng trống giữa các hợp đồng
        period_start = self.date_from
        period_end = self.date_to
        out_days, out_hours = 0, 0
        hours_per_day = self._get_worked_day_lines_hours_per_day()
        emp = self.employee_id

        # Sắp xếp và tìm khoảng trống
        sorted_contracts = contracts.sorted('date_start')

        # Kiểm tra trước hợp đồng đầu tiên
        first_contract = sorted_contracts[0]
        if period_start < first_contract.date_start:
            gap_days = self._calculate_out_of_contract_days(
                period_start,
                first_contract.date_start - timedelta(days=1),
                emp,
                hours_per_day
            )
            out_days += gap_days
            out_hours += gap_days * hours_per_day

        # Kiểm tra khoảng trống giữa các hợp đồng
        for i in range(len(sorted_contracts) - 1):
            current_contract = sorted_contracts[i]
            next_contract = sorted_contracts[i + 1]

            if current_contract.date_end and current_contract.date_end < next_contract.date_start - timedelta(days=1):
                # Có khoảng trống giữa 2 hợp đồng
                gap_days = self._calculate_out_of_contract_days(
                    current_contract.date_end + timedelta(days=1),
                    next_contract.date_start - timedelta(days=1),
                    emp,
                    hours_per_day
                )
                out_days += gap_days
                out_hours += gap_days * hours_per_day

        # Kiểm tra sau hợp đồng cuối cùng
        last_contract = sorted_contracts[-1]
        if last_contract.date_end and last_contract.date_end < period_end:
            gap_days = self._calculate_out_of_contract_days(
                last_contract.date_end + timedelta(days=1),
                period_end,
                emp,
                hours_per_day
            )
            out_days += gap_days
            out_hours += gap_days * hours_per_day

        # Nếu có khoảng trống, thêm dòng Out of Contract
        if out_days or out_hours:
            work_entry_type = self.env.ref('hr_payroll.hr_work_entry_type_out_of_contract')
            res.append({
                'sequence': work_entry_type.sequence,
                'work_entry_type_id': work_entry_type.id,
                'number_of_days': out_days,
                'number_of_hours': out_hours,
            })

        return res

    def _get_worked_day_lines_values(self, domain=None):
        """Tính công theo từng hợp đồng trong kỳ lương"""
        self.ensure_one()
        res = []
        hours_per_day = self._get_worked_day_lines_hours_per_day()
        emp = self.employee_id
        period_start = self.date_from
        period_end = self.date_to

        # Lấy tất cả hợp đồng trong kỳ
        contracts = self._get_contracts_in_period()

        if not contracts:
            return res

        # Xử lý từng hợp đồng
        for contract in contracts.sorted('date_start'):
            # Xác định khoảng thời gian tính công cho hợp đồng này
            contract_start = max(contract.date_start, period_start)
            contract_end = min(contract.date_end or period_end, period_end)

            # Bỏ qua nếu hợp đồng không có trong kỳ
            if contract_start > contract_end:
                continue

            # Xác định trạng thái của hợp đồng
            status = self._get_contract_status(contract)

            # Kiểm tra nguồn dữ liệu công
            if contract.work_entry_source == 'attendance':
                # Lấy công từ attendance thực tế
                self._add_attendance_worked_days(res, contract, contract_start, contract_end,
                                                emp, status, hours_per_day)
            else:
                # Lấy công từ work entries (calendar)
                work_hours = contract._get_work_hours(contract_start, contract_end, domain=domain)
                work_hours_ordered = sorted(work_hours.items(), key=lambda x: x[1])

                if not work_hours_ordered:
                    continue

                biggest_work = work_hours_ordered[-1][0]
                add_days_rounding = 0

                # Tạo dòng worked days cho từng loại công
                for work_entry_type_id, hours in work_hours_ordered:
                    work_entry_type = self.env['hr.work.entry.type'].browse(work_entry_type_id)
                    days = round(hours / hours_per_day, 5) if hours_per_day else 0

                    if work_entry_type_id == biggest_work:
                        days += add_days_rounding
                    day_rounded = self._round_days(work_entry_type, days)
                    add_days_rounding += (days - day_rounded)

                    if day_rounded > 0:
                        res.append({
                            'sequence': work_entry_type.sequence,
                            'work_entry_type_id': work_entry_type_id,
                            'th_applicable_employee': status,
                            'number_of_days': day_rounded,
                            'number_of_hours': hours,
                            'contract_id': contract.id,
                        })

        # Xử lý công nghỉ lễ
        res.extend(self._calculate_holiday_leave(emp, hours_per_day))

        return res

    def _add_attendance_worked_days(self, res, contract, date_from, date_to, employee, status, hours_per_day):
        """Thêm công từ attendance vào kết quả

        Args:
            res: List kết quả để append vào
            contract: Hợp đồng
            date_from: Ngày bắt đầu
            date_to: Ngày kết thúc
            employee: Nhân viên
            status: Trạng thái hợp đồng (probationary/official)
            hours_per_day: Số giờ mỗi ngày
        """
        saturday = 5
        sunday = 6
        work_all_day = 1.0

        # Lấy work entry type cho attendance (không phải nghỉ phép)
        attendance_work_entry = self.env['hr.work.entry.type'].search([
            ('is_leave', '=', False),
            ('code', '=', 'WORK100')
        ], limit=1)

        if not attendance_work_entry:
            # Fallback: lấy work entry type mặc định cho attendance
            attendance_work_entry = self.env['hr.work.entry.type'].search([
                ('is_leave', '=', False)
            ], limit=1, order='sequence')

        saturday_all, sunday_all, sunday_half_am, sunday_half_pm = self._th_get_compensate_session_dates(date_from)
        holiday_dates = self._th_get_paid_holiday_dates(date_from, date_to, employee)

        total_days = 0.0
        current_day = date_from
        while current_day <= date_to:
            max_day = work_all_day

            if ((current_day.weekday() != sunday and current_day.weekday() != saturday) or
                    (current_day.weekday() == saturday and current_day in saturday_all) or
                    (current_day.weekday() == sunday and current_day in sunday_all)):
                max_day = work_all_day
            elif ((current_day.weekday() == saturday and current_day not in saturday_all) or
                  (current_day.weekday() == sunday and current_day in sunday_half_am + sunday_half_pm)):
                max_day = work_all_day / 2
            else:
                max_day = 0.0

            attendances = self.env['hr.attendance'].search([
                ('employee_id', '=', employee.id),
                ('th_attendance_date', '=', current_day),
                ('state', '=', 'approved')
            ])
            afternoon_saturday = attendances.filtered(lambda d: not d.th_is_morning_att)
            work_number = float(Decimal(sum(attendances.mapped('th_work_numbers'))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

            add_time = employee.th_spec_att_id.th_time if employee.th_spec_att_id else False
            late_time = employee.th_spec_att_id.th_time_is_late if employee.th_spec_att_id else False
            th_date_accept = employee.th_date_accept
            th_rounding_end_date = employee.th_rounding_end_date

            if add_time and th_date_accept and th_rounding_end_date and th_date_accept <= current_day <= th_rounding_end_date:
                if not attendances.filtered(lambda rec: rec.th_att_code == 'WFH'):
                    check_time_late = float(Decimal((late_time if late_time else add_time) / (480 if current_day.weekday() != saturday or (current_day.weekday() == saturday and current_day in saturday_all) else 960)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) + work_number
                    work_add_time = float(Decimal(add_time / (480 if current_day.weekday() != saturday or (current_day.weekday() == saturday and current_day in saturday_all) else 960)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) + work_number

                    if max_day == work_all_day / 2 and employee.th_attendance_type in ['four_times', 'two_times']:
                        work_add_time = work_add_time if check_time_late >= work_all_day / 2 else work_number

                    if max_day == work_all_day and employee.th_attendance_type in ['four_times', 'two_times']:
                        work_add_time = work_add_time if check_time_late >= work_all_day else work_number

                    if attendances and current_day.weekday() == saturday or (len(attendances) >= work_all_day and 0 < work_number <= work_all_day / 2):
                        work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day else work_all_day
                        if current_day not in saturday_all:
                            work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day / 2 else work_all_day / 2
                    elif current_day.weekday() != sunday and attendances and work_number > 0:
                        work_number = float(Decimal(work_add_time).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if work_add_time <= work_all_day else work_all_day
                    elif not attendances:
                        work_number = 0.0

            if current_day in holiday_dates:
                work_number = 0.0

            if current_day.weekday() == saturday:
                if not afternoon_saturday and current_day not in saturday_all:
                    work_number = min(work_number, 0.5)
                elif not afternoon_saturday and current_day in saturday_all:
                    work_number = min(work_number, 1.0)
                elif afternoon_saturday and current_day in saturday_all:
                    work_number = min(work_number, 1.0)
                elif afternoon_saturday and current_day not in saturday_all:
                    work_number = min(work_number, 0.5)
            elif current_day.weekday() == sunday and current_day in sunday_half_am + sunday_half_pm:
                work_number = min(work_number, 0.5)
            elif current_day.weekday() == sunday and current_day in sunday_all:
                work_number = min(work_number, 1.0)
            elif current_day.weekday() == sunday:
                work_number = 0.0
            else:
                work_number = min(work_number, max_day)

            total_days += work_number
            current_day += timedelta(days=1)

        total_days = float(Decimal(total_days).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        if total_days > 0 and attendance_work_entry:
            res.append({
                'sequence': attendance_work_entry.sequence,
                'work_entry_type_id': attendance_work_entry.id,
                'th_applicable_employee': status,
                'number_of_days': total_days,
                'number_of_hours': total_days * hours_per_day,
                'contract_id': contract.id,
            })

        # Lấy công nghỉ phép từ th.used.time.off
        leave_work_entries = self.env['hr.work.entry.type'].search([
            ('is_leave', '=', True),
            ('leave_type_ids', '!=', False)
        ])

        for leave_work_entry in leave_work_entries:
            total_leave_days = 0
            for leave_type in leave_work_entry.leave_type_ids:
                used_time_offs = self.env['th.used.time.off'].search([
                    ('th_leave_type_id', '=', leave_type.id),
                    ('th_employee_id', '=', employee.id),
                    ('th_date', '>=', date_from),
                    ('th_date', '<=', date_to)
                ])
                total_leave_days += sum(used_time_offs.mapped('th_number_of_days'))

            if total_leave_days > 0:
                res.append({
                    'sequence': leave_work_entry.sequence,
                    'work_entry_type_id': leave_work_entry.id,
                    'th_applicable_employee': status,
                    'number_of_days': total_leave_days,
                    'number_of_hours': total_leave_days * hours_per_day,
                    'contract_id': contract.id,
                })

    def _th_get_work_days_compensate_for_holidays(self, date_value):
        """Lấy danh sách ngày làm bù lễ theo đúng logic wizard chấm công."""
        this_year_first_day = date_value.replace(day=1, month=1)
        this_year_last_day = date_value.replace(day=31, month=12)
        # Dùng sudo vì dữ liệu cấu hình nghỉ lễ/làm bù là dữ liệu hệ thống, user payroll có thể không có quyền đọc đầy đủ.
        calendar_leave_ids = self.env['resource.calendar.leaves'].sudo().search([
            ('th_work_for_leave_state', '=', True)
        ]).mapped('id')
        offset_day = []
        if not calendar_leave_ids:
            return offset_day
        for record in calendar_leave_ids:
            # Dùng sudo để đảm bảo đọc được toàn bộ bản ghi ngày làm bù theo cấu hình hệ thống.
            work_for_leaves = self.env['th.work.for.leave'].sudo().search([
                ('th_calendar_leave_id', '=', record),
                ('th_wfl_date', '>=', this_year_first_day),
                ('th_wfl_date', '<=', this_year_last_day),
            ])

            if work_for_leaves:
                for rec in work_for_leaves:
                    offset_day += [{
                        'th_wfl_work_date': rec.th_wfl_date,
                        'th_wfl_work_hours': rec.th_work_hours,
                        'th_wfl_workday': rec.th_work_day,
                        'th_wfl_select_session': rec.th_wfl_select_session,
                    }]
        return offset_day

    def _th_get_compensate_session_dates(self, date_value):
        """Tách danh sách ngày làm bù theo phiên để dùng khi chuẩn hóa công thứ 7/CN."""
        saturday = 5
        sunday = 6
        saturday_all, sunday_all, sunday_half_am, sunday_half_pm = [], [], [], []
        wf_leaves = self._th_get_work_days_compensate_for_holidays(date_value)
        for wf_leave in wf_leaves:
            work_date = wf_leave.get('th_wfl_work_date')
            if not work_date:
                continue
            if work_date.weekday() == saturday and wf_leave.get('th_wfl_select_session') != 'am':
                saturday_all.append(work_date)
            if work_date.weekday() == sunday:
                if wf_leave.get('th_wfl_select_session') == 'all':
                    sunday_all.append(work_date)
                if wf_leave.get('th_wfl_select_session') == 'pm':
                    sunday_half_pm.append(work_date)
                if wf_leave.get('th_wfl_select_session') == 'am':
                    sunday_half_am.append(work_date)
        return saturday_all, sunday_all, sunday_half_am, sunday_half_pm

    def _th_get_paid_holiday_dates(self, date_from, date_to, employee):
        """Lấy tập ngày nghỉ lễ hưởng lương trong kỳ để loại khỏi WORK100."""
        holiday_dates = set()
        holidays = self.env['resource.calendar.leaves'].search([
            ('resource_id', '=', False),
            ('date_from', '<=', date_to),
            ('date_to', '>=', date_from),
        ])

        for holiday in holidays:
            hol_date_from = holiday.date_from.date()
            hol_date_to = holiday.date_to.date()
            if not self._is_eligible_for_holiday(employee, hol_date_from, hol_date_to):
                continue

            current_date = max(date_from, hol_date_from)
            end_date = min(date_to, hol_date_to)
            while current_date <= end_date:
                if current_date.weekday() != 6:
                    holiday_dates.add(current_date)
                current_date += timedelta(days=1)

        return holiday_dates

    def _get_contract_status(self, contract):
        """Xác định trạng thái của hợp đồng dựa vào loại hợp đồng
        """
        if not contract or not contract.contract_type_id:
            return False

        # Lấy xmlid của loại hợp đồng thử việc
        probation_type = self.env.ref('th_contract.th_contract_type_probation', raise_if_not_found=False)

        if probation_type and contract.contract_type_id == probation_type:
            return 'probationary'
        else:
            return 'official'

    def _calculate_out_of_contract_days(self, date_from, date_to, employee, hours_per_day):
        """Tính số ngày công cho khoảng thời gian không có hợp đồng
        Args:
            date_from: Ngày bắt đầu khoảng trống
            date_to: Ngày kết thúc khoảng trống
            employee: hr.employee record
            hours_per_day: Số giờ mỗi ngày
        """
        if not hours_per_day:
            return 0

        # Ưu tiên lấy từ dữ liệu chấm công thực tế
        attendances = self.env['hr.attendance'].search([
            ('employee_id', '=', employee.id),
            ('check_in', '>=', date_from),
            ('check_out', '<=', date_to)
        ])

        if attendances:
            # Có dữ liệu chấm công lấy từ th_work_numbers
            return sum(attendances.mapped('th_work_numbers'))
        else:
            # Không có chấm công tính theo calendar mặc định
            reference_calendar = self._get_out_of_contract_calendar()
            start = fields.Datetime.to_datetime(date_from)
            stop = fields.Datetime.to_datetime(date_to) + timedelta(hours=23, minutes=59)
            out_time = reference_calendar.get_work_duration_data(
                start, stop,
                compute_leaves=False,
                domain=['|', ('work_entry_type_id', '=', False), ('work_entry_type_id.is_leave', '=', False)]
            )
            return out_time['days']

    def _calculate_holiday_leave(self, employee, hours_per_day):
        """Xử lý riêng công nghỉ lễ - tách theo hợp đồng nếu ngày lễ nằm trong nhiều hợp đồng"""
        res = []
        calendar_leave = self.env['hr.work.entry.type'].search([
            ('th_is_resource_calendar_leave', '=', True)
        ], limit=1)

        if not calendar_leave:
            return res

        current_calendar_leave = self.env['resource.calendar.leaves'].search([
            ('work_entry_type_id', '=', calendar_leave.id),
            ('date_from', '<=', self.date_to),
            ('date_to', '>=', self.date_from)
        ])

        if not current_calendar_leave:
            return res

        # Lấy tất cả hợp đồng trong kỳ
        contracts = self._get_contracts_in_period()
        if not contracts:
            return res

        saturday = 5
        sunday = 6
        compensated_dates = self.env['th.work.for.leave'].search_read([], ['th_compensated_date', 'th_work_day'])

        # Tính công lễ cho từng hợp đồng
        for contract in contracts.sorted('date_start'):
            contract_start = max(contract.date_start, self.date_from)
            contract_end = min(contract.date_end or self.date_to, self.date_to)
            number_of_days = 0

            for holiday in current_calendar_leave:
                hol_date_from = fields.Datetime.context_timestamp(self, holiday.date_from).date()
                hol_date_to = fields.Datetime.context_timestamp(self, holiday.date_to).date()

                # Chỉ tính ngày lễ nằm trong khoảng thời gian hợp đồng
                if hol_date_to < contract_start or hol_date_from > contract_end:
                    continue

                # Điều chỉnh khoảng ngày lễ theo hợp đồng
                adjusted_from = max(hol_date_from, contract_start)
                adjusted_to = min(hol_date_to, contract_end)

                date_range = rrule(DAILY, dtstart=adjusted_from, until=adjusted_to)

                # Kiểm tra điều kiện hưởng lễ
                if self._is_eligible_for_holiday(employee, hol_date_from, hol_date_to):
                    for dt in date_range:
                        if dt.weekday() not in (sunday, saturday):
                            number_of_days += 1 if hours_per_day else 0
                        elif dt.weekday() == saturday:
                            number_of_days += 0.5 if hours_per_day else 0

                        for compensated_date in compensated_dates:
                            if dt.date() == compensated_date['th_compensated_date'] and holiday.th_calendar_wfl_ids.filtered(lambda w: w.th_compensated_date == dt.date()):
                                work_day = compensated_date['th_work_day'] or 0.0
                                number_of_days = number_of_days - work_day if number_of_days - work_day >= 0 else 0.0

            if number_of_days > 0:
                # Xác định trạng thái theo loại hợp đồng
                status = self._get_contract_status(contract)

                res.append({
                    'sequence': calendar_leave.sequence,
                    'work_entry_type_id': calendar_leave.id,
                    'th_applicable_employee': status,
                    'number_of_days': number_of_days,
                    'number_of_hours': number_of_days * hours_per_day,
                    'contract_id': contract.id,
                })

        return res

    def _is_eligible_for_holiday(self, employee, hol_date_from, hol_date_to):
        """Kiểm tra điều kiện được hưởng công nghỉ lễ"""
        emp = employee
        return (
            (emp.th_state == 'official_staff' and emp.th_employee_official_promotion_date and
                emp.th_employee_official_promotion_date < hol_date_from) or
            (emp.th_state == 'official_staff' and emp.th_employee_official_promotion_date and
                emp.th_employee_official_probationary_date < hol_date_from) or
            (emp.th_state == 'on_maternity' and emp.th_maternity_leave_end_date and
                emp.th_maternity_leave_end_date < hol_date_to) or
            (emp.th_state == 'employee_quit' and emp.th_employee_quit_date and
                emp.th_employee_quit_date > hol_date_from) or
            (emp.th_state == 'probationary' and emp.th_employee_official_probationary_date and
                emp.th_employee_official_probationary_date < hol_date_from)
            )

    @api.model
    def send_payslip_email_batch(self, payslip_ids):
        """Hàm chạy trong queue, nhận danh sách ID phiếu lương để gửi email."""
        payslips = self.env['hr.payslip'].sudo().browse(payslip_ids)
        for payslip in payslips:
            payslip.action_send_payslip_mail_job()

    def action_send_payslip_mail_job(self):
        try:
            def get_line_total(code):
                """Lấy tổng amount từ payslip line theo salary rule code"""
                line = self.line_ids.filtered(lambda l: l.code == code)
                return line.total if line else 0.0

            def get_input_line_amount(code):
                """Lấy tổng amount từ payslip line theo salary rule code"""
                line = self.line_ids.filtered(lambda l: l.code == code)
                return line.amount if line else 0.0

            def get_line_quantity(code):
                """Lấy quantity từ payslip line theo salary rule code"""
                line = self.line_ids.filtered(lambda l: l.code == code)
                return line.quantity if line else 0.0

            def get_input_amount(code):
                """Lấy số tiền từ tab Dữ liệu nhập ngoài (Input) theo mã code"""
                input_line = self.input_line_ids.filtered(lambda l: l.input_type_id.code == code)
                return sum(input_line.mapped('amount'))

            def get_input_qty(code):
                """Lấy số lượng từ trường th_quantity trong tab Dữ liệu nhập ngoài (Input) theo mã code"""
                input_line = self.input_line_ids.filtered(lambda l: l.input_type_id.code == code)
                return sum(input_line.mapped('th_quantity')) if input_line else 0.0

            def format_currency(value):
                """Chuyển đổi số tiền sang dạng có dấu phân cách hàng nghìn. Ví dụ: 2200000.0 -> 2,200,000"""
                if isinstance(value, (int, float)):
                    return '{:,.0f}'.format(value)
                return value


            def get_worked_days(code, field='number_of_days', applicable_employee=None):
                """Lấy dữ liệu từ worked days theo work entry type code và loại nhân viên"""
                wd = self.worked_days_line_ids.filtered(lambda l: l.work_entry_type_id.code == code)
                if applicable_employee:
                    wd = wd.filtered(lambda l: l.th_applicable_employee == applicable_employee)
                if field == 'number_of_days':
                    return sum(wd.mapped('number_of_days'))
                elif field == 'number_of_hours':
                    return sum(wd.mapped('number_of_hours'))
                elif field == 'amount':
                    return sum(wd.mapped('amount'))
                return 0.0

            # Lấy template theo department -> fallback sang template chung nếu cần
            template = False
            if self.contract_id and self.contract_id.department_id:
                template = self.contract_id.department_id.th_payslip_mail_template_id
            if not template:
                template = self.env.ref('th_payroll.email_salary_it', raise_if_not_found=False)

            if not template:
                _logger.warning("No payslip mail template found for payslip %s (employee %s)", self.id, getattr(self.employee_id, 'name', False))
                return False

            recipient = self.employee_id.th_email or False
            if not recipient:
                _logger.warning("No recipient email for payslip %s (employee %s)", self.id, getattr(self.employee_id, 'name', False))
                return False
            wd_prob = self.worked_days_line_ids.filtered(
                lambda l: l.th_applicable_employee == 'probationary' and l.work_entry_type_id.code != 'OUT')
            wd_offi = self.worked_days_line_ids.filtered(
                lambda l: l.th_applicable_employee == 'official' and l.work_entry_type_id.code != 'OUT')
            # Tính thời gian từ-đến cho phần thử việc
            if wd_prob:
                # Nếu có worked_days thử việc
                prob_from = max(self.date_from, wd_prob[0].contract_id.date_start) if wd_prob[
                    0].contract_id else self.date_from
                if wd_prob[0].contract_id and wd_prob[0].contract_id.date_end:
                    prob_to = min(self.date_to, wd_prob[0].contract_id.date_end)
                else:
                    prob_to = self.date_to
            else:
                # Nếu không có worked_days thử việc, để trống
                prob_from = None
                prob_to = None
            if wd_offi:
                # Nếu có worked_days chính thức
                offi_from = max(self.date_from, wd_offi[0].contract_id.date_start) if wd_offi[0].contract_id else self.date_from
                if wd_offi[0].contract_id and wd_offi[0].contract_id.date_end:
                    offi_to = min(self.date_to, wd_offi[0].contract_id.date_end)
                else:
                    offi_to = self.date_to
            else:
                # Nếu không có worked_days chính thức, để trống
                offi_from = None
                offi_to = None
            email_from = self.env.user.email or False
            # Lấy hệ số thử việc từ hợp đồng thử việc (theo logic work_entry)
            probation_contract_type = self.env.ref('th_contract.th_contract_type_probation', raise_if_not_found=False)
            probation_contracts = self.env['hr.contract'].search([
                ('employee_id', '=', self.employee_id.id),
                ('contract_type_id', '=', probation_contract_type.id if probation_contract_type else False),
                ('state', 'in', ['open', 'close']),
                '|',
                '&', ('date_start', '<=', self.date_to),
                '|', ('date_end', '>=', self.date_from), ('date_end', '=', False),
                '&', ('date_start', '>=', self.date_from), ('date_start', '<=', self.date_to)
            ], order='date_start', limit=1)
            coef_probation = probation_contracts.th_probation_coefficient if probation_contracts else 1.0

            ctx = {

                # Header Template (payroll_mail_header)
                'email_from':  email_from,
                'email_to': recipient,
                'date_from':  self.date_from.strftime('%d/%m/%Y') if self.date_from else False,  # Thời gian tính lương từ ngày
                'date_to': self.date_from.strftime('%d/%m/%Y') if self.date_from else False,  # Đến ngày
                'month_name': self.date_from.strftime('%m') if self.date_from else False,  # Mã nhân viên
                'year': self.date_from.strftime('%Y') if self.date_from else False,  # Năm (dùng cho Gala và header)
                'identification_id': self.th_employee_code,  # Mã nhân viên
                'name': self.employee_id.name,  # Họ và tên
                'job_id': self.th_job_title.name,  # Chức danh
                'department_id': self.th_department_id.name,  # Đơn vị
                'monthly_working_days': self.payslip_run_id.th_actual_working_days if self.payslip_run_id.th_actual_working_days else 0, # Số ngày làm việc và nghỉ lễ có hưởng lương
                'total_days_in_month': calendar.monthrange(self.date_from.year, self.date_from.month)[1] if self.date_from else 0,
                # Insurance Section (payroll_salary_daily - phần đầu)
                'insurance_salary': self.th_social_insurance_salary if self.th_social_insurance_salary else 0,  # Lương đóng bảo hiểm
                'insurance_union_payment': (self.th_social_insurance_salary * 23.5 / 100) + get_line_total('TOTAL_SI_UI') if self.th_social_insurance_salary else 0,  # Chi trả bảo hiểm và công đoàn phí
                'aum_insurance_pays':  (self.th_social_insurance_salary * 23.5 / 100) if self.th_social_insurance_salary else 0,  # Trong đó, AUM
                'member_insurance_pays': get_line_total('TOTAL_SI_UI'),  # Thành viên
                'dependents': self.th_dependent_count,  # Số người phụ thuộc

                # Section I: Lương theo ngày công - Thử việc
                'basic_salary': self.th_basic_wage,  # Lương cơ bản
                'try_job_from_day_one': prob_from.strftime('%d/%m/%Y') if prob_from else False,  # Thử việc từ ngày
                'probation_coefficient': coef_probation,  # Hệ số thử việc
                'number_of_paid_holidays': get_worked_days('LEAVE_PH', 'number_of_days', 'probationary'),  # Số ngày nghỉ lễ có hưởng lương (thử việc)
                'probationary_until_date': prob_to.strftime('%d/%m/%Y') if prob_from else False, # Đến ngày (thử việc)
                'number_of_working_days': get_worked_days('WORK100', 'number_of_days', 'probationary'),  # Số ngày công (thử việc)
                'total_number_of_paid_days': (get_worked_days('WORK100', 'number_of_days', 'probationary') + get_worked_days('LEAVE_PH', 'number_of_days', 'probationary')),  # Tổng số ngày hưởng lương (thử việc)
                'probationary_salary': get_line_total('PAYDAY_PROB'),  # Lương thử việc (VNĐ)

                # Section I: Lương theo ngày công - Chính thức
                'official_start': offi_from.strftime('%d/%m/%Y') if offi_from else False,  # Chính thức từ ngày
                'official_end': offi_to.strftime('%d/%m/%Y') if offi_to else False, # Đến ngày (chính thức)
                'number_of_working_days_official': get_worked_days('WORK100', 'number_of_days', 'official'),  # Số ngày công (chính thức)
                'official_paid_holiday': get_worked_days('LEAVE_PH', 'number_of_days', 'official'),  # Số ngày nghỉ lễ có hưởng lương (chính thức)
                'leave_days_official': get_worked_days('LEAVE_ANNUAL_P', 'number_of_days', 'official'),  # Số ngày nghỉ phép
                'outside_hours_days_official': get_input_amount('OUTSIDE_HOURS_DAY_OFFICIAL'),  # Ra ngoài trong giờ làm việc (ngày)
                'leave_days_regime': get_worked_days('LEAVE_STAT_P', 'number_of_days', 'official'),  # Số ngày nghỉ chế độ
                'leave_days_regime_official': (get_worked_days('WORK100', 'number_of_days', 'official') + get_worked_days('LEAVE_PH', 'number_of_days', 'official') + get_worked_days('LEAVE_STAT_P', 'number_of_days', 'official') + get_worked_days('LEAVE_ANNUAL_P', 'number_of_days', 'official')),  # Tổng số ngày hưởng lương (chính thức)
                'month_salary': get_line_total('SAL_BY_DAY'),  # Lương tháng (VNĐ)

                # Section II: Phụ cấp (payroll_allowance_table)
                'total_allowance': (get_line_total('OT') + get_line_total('ALW_FUEL') + get_line_total('ALW_MEAL') +  get_line_total('ALW_RESP') + get_line_total('ALW_ASSIGN')),  # Tổng phụ cấp
                'overtime_amount': get_line_total('OT'),  # Làm ngoài giờ (VNĐ)
                'oil_allowance': get_line_total('ALW_FUEL'),  # Xăng xe đi công tác (VNĐ)
                'lunch_allowance':  get_line_total('ALW_MEAL'),  # Phụ cấp ăn trưa (VNĐ)
                'responsibility_allowance': get_line_total('ALW_RESP'),  # Phụ cấp trách nhiệm (VNĐ)
                'secondment_allowance': get_line_total('ALW_ASSIGN'),  # Phụ cấp biệt phái (VNĐ)

                 # Section III: Lương theo năng xuất (payroll_salary_by_productivity_table)
                 'salary_according_to_productivity': get_input_amount('KPI'), 

                # Section A: Tổng lương cơ bản, phụ cấp và năng suất
                'total_basic_allowance': get_line_total('SAL_GBCP'),  # Tổng lương cơ bản, phụ cấp và năng suất

                # Section B: Thưởng
                'weekly_bonus': get_input_line_amount('BONUS_WK'),  # Thưởng tuần (VNĐ)

                # Section C: Tổng tạm ứng/ hoàn ứng
                'total_advance_refund': get_input_amount('TOTAL_EVENT_ADVANCE_REFUND'), #Tổng tạm ứng/ hoàn ứng sự kiện
                'advance_refund': get_line_total('ADV_RVRSL_KPI'),  # Tạm ứng/ hoàn trả (VNĐ)
                'parking_allowance_hcm': get_line_total('ALW_PARKING'),  # Phụ cấp gửi xe tại HCM (VNĐ)
                'gala_refund': get_input_amount('REIM_YEP'),  # Hoàn ứng Gala năm *
                'gala_advance': get_line_total('DED_EVENT_FEE'),  # Tạm thu Gala năm (VNĐ)
                'l8_collection': get_line_total('DED_L8'),  # Số tiền truy thu L8 (VNĐ)
                'l8_weight_calculated': get_input_amount('L8_WITH_COMMISSION'),  # Trong đó, số L8 đã tính com
                'l8_collection_count': get_line_total('DED_L8'),  # Số L8 truy thu
                'phone_excess_collection':  get_line_total('DED_PHONE_OVER'),  # Thu vượt cước điện thoại (VNĐ)
                'phone_excess_weight': get_input_amount('PHONE_EXCESS_WEIGHT'),  # Trong đó, số tiền vượt cước
                'phone_excess_company_support': get_input_amount('PHONE_EXCESS_COMP'),  # Số tiền vượt cước Công ty hỗ trợ
                'late_penalty': get_input_line_amount('DED_LATE_PENALTY'),  # Phạt đi làm muộn (VNĐ)
                'late_total_count': (4 + get_input_qty('DED_LATE')) if get_input_qty('DED_LATE') else 0,  # Trong đó, tổng số lần đi muộn
                'late_excess_count': get_input_qty('DED_LATE'),  # Số lần đi muộn vượt quá mức cho phép
                'total_arr': get_line_total('TOTAL_ADV_ARREAR'),#Tổng tiền tạ ứng, truy thu hoặc trả bù

                # Section IV: Tổng thu nhập (payroll_overall_summary)
                'total_monthly_income': get_line_total('GROSS'),  # Tổng thu nhập trong tháng
                'taxable_income': get_line_total('TAXABLE_INC'),   # Thu nhập chịu thuế Thu nhập cá nhân (VNĐ)
                'personal_income_tax': get_line_total('TAX'),   # Thuế thu nhập cá nhân (VNĐ)
                'net_salary': get_line_total('NET'),  # Tổng lương chi trả sau thuế TNCN (VNĐ)
                'carry_forward_amount_in': get_line_total('ADV_ARREAR_CF'),  # Thu hồi/ Hoàn trả các tháng trước mang sang (VNĐ)
                'paid_advance': get_line_total('ADVANCE'),  # Lương thưởng đã tạm ứng (VNĐ)
                'payment_date': get_input_amount('PAYMENT_DATE'),  # Chi trả ngày
                'paid': get_line_total('TOTAL'),  # Chi trả (VNĐ)
                'paid_extra': get_input_amount('PAID_EXTRA'),  # Chi trả bổ sung (VNĐ)
                'carry_forward_amount_out': get_input_amount('CARRY_FORWARD_AMOUNT_OUT'),  # Số tiền mang sang tháng sau (VNĐ)
                'settlement_amount': get_line_total('TOTAL') if self.th_is_severance_payslip else False,  # Quyết toán lương nghỉ việc (VNĐ)
                # Footer (payroll_mail_footer)
                'note': self.note,  # Ghi chú
                # Additional (từ header template object)

            }
            ctx = self._update_template_productivity_ctx(
                ctx,
                get_line_total,
                get_line_quantity,
                get_input_line_amount,
                get_input_amount,
                get_input_qty,
            )

            # Danh sách các trường KHÔNG format (không phải tiền: ngày, tên, mã, số ngày, hệ số, số lượng...)
            skip_format_keys = {
                'email_from', 'email_to', 'date_from', 'date_to', 'month_name', 'year',
                'identification_id', 'name', 'job_id', 'department_id',
                'monthly_working_days', 'total_days_in_month', 'dependents',
                'try_job_from_day_one', 'probationary_until_date', 'probation_coefficient',
                'number_of_paid_holidays', 'number_of_working_days', 'total_number_of_paid_days',
                'official_start', 'official_end',
                'number_of_working_days_official', 'official_paid_holiday',
                'leave_days_official', 'outside_hours_days_official',
                'leave_days_regime', 'leave_days_regime_official',
                'late_total_count', 'late_excess_count',
                'payment_date', 'note',
            }
            # Format tất cả các trường tiền tệ sang dạng 2,200,000
            for key, value in ctx.items():
                if key not in skip_format_keys:
                    ctx[key] = format_currency(value)

            th_template = template.with_context(
                lang=self.employee_id.user_id.lang if self.employee_id.user_id else 'vi_VN',
                **ctx
            )

            th_mail_id = th_template.sudo().send_mail(
                self.id,
                force_send=True,
                email_values={
                    'email_to': recipient,
                    'email_from': ctx['email_from'],
                    'subject': f"Phiếu lương tháng {ctx['month_name']}/{ctx['year']} - {ctx['name']}",
                    'auto_delete': False,
                }
            )
            if th_mail_id:
                self.state_send_mail = self.env['mail.mail'].sudo().browse(th_mail_id).state
            _logger.info("Sent payslip mail %s for payslip %s (employee %s)", th_mail_id, self.id, getattr(self.employee_id, 'name', False))
            return True
        except Exception as e:
            _logger.exception(f"Không thể gửi phiếu lương cho nhân viên {self.employee_id.name}. Lỗi: {e}")
            return False

    def _update_template_productivity_ctx(
            self, ctx, get_line_total, get_line_quantity, get_input_line_amount, get_input_amount, get_input_qty
    ):
        template = self.contract_id.department_id.th_payslip_mail_template_id

        TEMPLATE_MAP = {
            self.env.ref('th_payroll.email_salary_tvh', raise_if_not_found=False).id: 'TVH',
            self.env.ref('th_payroll.email_salary_mkt', raise_if_not_found=False).id: 'MKT',
            self.env.ref('th_payroll.email_salary_hl', raise_if_not_found=False).id: 'HL',
            self.env.ref('th_payroll.email_salary_tts', raise_if_not_found=False).id: 'TTS',
            self.env.ref('th_payroll.email_salary_it', raise_if_not_found=False).id: 'IT',
            self.env.ref('th_payroll.email_salary_ml', raise_if_not_found=False).id: 'ML',
        }

        dept_code = TEMPLATE_MAP.get(template.id) if template else None
        if dept_code == 'TVH':
            ctx.update({
                'support_month_1_qty': get_input_qty('ALW_MONTH_01_SUPPORT'),  # Số lượng - nhập thủ công
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2_qty': get_input_qty('ALW_MONTH_02'),  # Số lượng - nhập thủ công
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02

                'on_time_fee_qty': get_input_qty('TUITION_ON_TIME'),  # Số lượng - nhập thủ công
                'on_time_fee': get_input_amount('TUITION_ON_TIME'),  # Học phí đúng hạn
                'late_fee_qty': get_input_qty('TUITION_OVERDUE'),  # Số lượng - nhập thủ công
                'late_fee': get_input_amount('TUITION_OVERDUE'),  # Học phí quá hạn

                'study_mgmt_income_qty': get_input_qty('STUDY_MGMT'),  # Số lượng - nhập thủ công
                'study_mgmt_income': get_input_amount('STUDY_MGMT'),  # Quản lý học tập
                'bachelor_admission_income_qty': get_input_qty('ENROLL_BACHELOR'),  # Số lượng - nhập thủ công
                'bachelor_admission_income': get_input_amount('ENROLL_BACHELOR'),  # Tuyển sinh cử nhân

                'vmc_income_qty': get_input_qty('ENROLL_L8_VMC'),  # Số lượng - nhập thủ công
                'vmc_income': get_input_amount('ENROLL_L8_VMC'),  # Tuyển sinh L8 VMC
                'vstep_income_qty': get_input_qty('ENROLL_L8_VSTEP'),  # Số lượng - nhập thủ công
                'vstep_income': get_input_amount('ENROLL_L8_VSTEP'),  # Tuyển sinh L8 Vstep
            })

        elif dept_code == 'MKT':
            ctx.update({
                'support_month_1_qty': get_input_qty('ALW_MONTH_01_SUPPORT'),
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2_qty': get_input_qty('ALW_MONTH_02'),
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02

                'l8_cn1_qty': get_input_qty('MKT_SALARY_L8_CN1'),
                'l8_cn1': get_input_amount('MKT_SALARY_L8_CN1'),  # MKT - Lương theo L8 (CN1)
                'l8_cn2_qty': get_input_qty('SALARY_L8_CN2'),
                'l8_cn2': get_input_amount('SALARY_L8_CN2'),  # Lương theo L8 (CN2)
                'l8_cn3_qty': get_input_qty('SALARY_L8_CN3'),
                'l8_cn3': get_input_amount('SALARY_L8_CN3'),  # Lương theo L8 (CN3)

                'l0_l2_seeding_qty': get_input_qty('LO_L2_SEEDING'),
                'l0_l2_seeding': get_input_amount('LO_L2_SEEDING'),  # L0/L2 Seeding
                'media_control_qty': get_input_qty('MEDIA_CONTROL'),
                'media_control': get_input_amount('MEDIA_CONTROL'),  # Kiểm soát truyền thông

                'ome_course_qty': get_input_qty('SALARY_OM_E'),
                'ome_course': get_input_amount('SALARY_OM_E'),  # Lương theo số khóa OM'E
                'ome_media_qty': get_input_qty('OM_E_MEDIA'),
                'ome_media': get_input_amount('OM_E_MEDIA'),  # OM'E Truyền thông

                'omc_course_qty': get_input_qty('SALARY_OM_C'),
                'omc_course': get_input_amount('SALARY_OM_C'),  # Lương theo số khóa OM'C
                'omc_media_qty': get_input_qty('OM_C_MEDIA'),
                'omc_media': get_input_amount('OM_C_MEDIA'),  # OM'C Truyền thông

                'multimedia_1_qty': get_input_qty('MULTIMEDIA_1'),
                'multimedia_1': get_input_amount('MULTIMEDIA_1'),  # Multimedia 1
                'multimedia_2_qty': get_input_qty('MULTIMEDIA_2'),
                'multimedia_2': get_input_amount('MULTIMEDIA_2'),  # Multimedia 2
            })

        elif dept_code == 'HL':
            ctx.update({
                'support_month_1_qty': get_input_qty('ALW_MONTH_01_SUPPORT'),
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2_qty': get_input_qty('ALW_MONTH_02'),
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02

                'find_teacher_qty': get_input_qty('FIND_LECTURER'),
                'find_teacher': get_input_amount('FIND_LECTURER'),  # Tìm giảng viên
                'push_teacher_contract_qty': get_input_qty('PROMOTE_LECTURER_POST_CONTRACT'),
                'push_teacher_contract': get_input_amount('PROMOTE_LECTURER_POST_CONTRACT'),  # Thúc đẩy giảng viên sau ký HĐ

                'hl_long_term_qty': get_input_qty('PRODUCE_HL_LONG'),
                'hl_long_term': get_input_amount('PRODUCE_HL_LONG'),  # Sản xuất HL dài hạn
                'hl_packaging_qty': get_input_qty('PACKAGE_HL_3_1'),
                'hl_packaging': get_input_amount('PACKAGE_HL_3_1'),  # 3.1 Đóng gói HL

                'hl_edit_review_qty': get_input_qty('EDIT_HL_REVIEW_3_2'),
                'hl_edit_review': get_input_amount('EDIT_HL_REVIEW_3_2'),  # 3.2 Chỉnh sửa HL thẩm định
                'hl_edit_operation_qty': get_input_qty('EDIT_HL_OPERATION_3_3'),
                'hl_edit_operation': get_input_amount('EDIT_HL_OPERATION_3_3'),  # 3.3 Chỉnh sửa HL vận hành

                'hl_acceptance_qty': get_input_qty('CHECK_HL_ACCEPT_3_4'),
                'hl_acceptance': get_input_amount('CHECK_HL_ACCEPT_3_4'),  # 3.4 Rà soát nghiệm thu HL
                'hl_short_term_qty': get_input_qty('PRODUCE_CONTENT_SHORT'),
                'hl_short_term': get_input_amount('PRODUCE_CONTENT_SHORT'),  # Sản xuất nội dung ngắn hạn

                'course_recording_qty': get_input_qty('RECORD_COURSE'),
                'course_recording': get_input_amount('RECORD_COURSE'),  # Quay khóa học
                'video_editing_qty': get_input_qty('EDIT_VIDEO'),
                'video_editing': get_input_amount('EDIT_VIDEO'),  # Biên tập video

                'course_acceptance_qty': get_input_qty('ACCEPT_COURSE'),
                'course_acceptance': get_input_amount('ACCEPT_COURSE'),  # Nghiệm thu khóa học
                'tv_video_production_qty': get_input_qty('PRODUCE_TV_VIDEO'),
                'tv_video_production': get_input_amount('PRODUCE_TV_VIDEO'),  # Sản xuất video truyền hình

                'prev_settlement_find_teacher_qty': get_input_qty('SETTLE_PREV_FIND_LECTURER'),
                'prev_settlement_find_teacher': get_input_amount('SETTLE_PREV_FIND_LECTURER'),  # Quyết toán kỳ trước - Tìm G.Viên
                'advance_find_teacher_qty': get_input_qty('ADV_FIND_LECTURER'),
                'advance_find_teacher': get_input_amount('ADV_FIND_LECTURER'),  # Tạm ứng – Tìm Giảng viên

                'advance_hl_production_qty': get_input_qty('ADV_PRODUCE_MATERIAL'),
                'advance_hl_production': get_input_amount('ADV_PRODUCE_MATERIAL'),  # Tạm ứng – Sản xuất học liệu
            })

        elif dept_code == 'TTS':
            ctx.update({
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02
                'l8_cn1': get_input_amount('TS2_SALARY_L8_CN1'),  # TS2 - Lương theo L8 (CN1)
                'ome_omc_course': get_input_amount('SALARY_OM_E_C'),  # Lương theo số khóa OM'E & OM'C
            })

        elif dept_code == 'IT':
            ctx.update({
                'support_month_1_qty': get_input_qty('ALW_MONTH_01_SUPPORT'),
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2_qty': get_input_qty('ALW_MONTH_02'),
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02

                'backoffice_productivity_qty': get_input_qty('BACKOFFICE_PRODUCTIVITY_SALARY'),
                'backoffice_productivity': get_input_amount('BACKOFFICE_PRODUCTIVITY_SALARY'),  # Backoffice - Lương năng suất
                'itc_kpi_qty': get_input_qty('ITC_KPI'),
                'itc_kpi': get_input_amount('ITC_KPI'),  # ITC - KPI

                'da_center': get_input_amount('CENTER_DA'),  # Trung tâm DA
            })

        elif dept_code == 'ML':
            ctx.update({
                'support_month_1': get_input_amount('ALW_MONTH_01_SUPPORT'),  # Phụ cấp trong tháng_01
                'support_month_2': get_input_amount('ALW_MONTH_02'),  # Phụ cấp trong tháng_02
                'l8_cn': get_input_amount('SALARY_L8_CN'),  # Lương theo L8 CN
                'l8_support': get_input_amount('SALARY_SUPPORT_L8_CN'),  # Lương theo hỗ trợ L8 CN
                'omc_course': get_input_amount('SALARY_OM_C'),  # Lương theo số khóa OM'C
                'omc_c0': get_input_amount('OM_C_AND_C0'),  # OM'C & C0
                'ome_course': get_input_amount('SALARY_OM_E'),  # Lương theo số khóa OM'E
                'ome_p2': get_input_amount('SALARY_OM_E_P2'),  # Lương theo số khóa OM'E P2
                'broadcast_course': get_input_amount('SALARY_BROADCAST_COUNT'),  # Lương theo số phát sóng
                'new_channel': get_input_amount('SALARY_NEW_TV_CHANNEL'),  # Lương theo kênh TH mới
            })

        return ctx

    def action_edit_payslip_lines(self):
        self.ensure_one()
        if not self.user_has_groups('hr_payroll.group_hr_payroll_user'):
            raise UserError('Tác vụ bị giới hạn chỉ cho quản lý bảng lương.')
        # Chặn chỉnh sửa nếu done và KHÔNG có khiếu nại hoặc khiếu nại đã resolved/rejected
        if self.state == 'done' and self.th_complaint_status in (False, 'resolved', 'rejected'):
            raise UserError('Tác vụ này bị cấm trên phiếu lương đã xác thực. Chỉ có thể chỉnh sửa khi có khiếu nại đang xử lý.')
        wizard = self.env['hr.payroll.edit.payslip.lines.wizard'].create({
            'payslip_id': self.id,
            'line_ids': [(0, 0, {
                'sequence': line.sequence,
                'code': line.code,
                'name': line.name,
                'note': line.note,
                'salary_rule_id': line.salary_rule_id.id,
                'contract_id': line.contract_id.id,
                'employee_id': line.employee_id.id,
                'amount': line.amount,
                'quantity': line.quantity,
                'rate': line.rate,
                'slip_id': self.id}) for line in self.line_ids],
            'worked_days_line_ids': [(0, 0, {
                'name': line.name,
                'sequence': line.sequence,
                'code': line.code,
                'work_entry_type_id': line.work_entry_type_id.id,
                'th_applicable_employee': line.th_applicable_employee,
                'number_of_days': line.number_of_days,
                'number_of_hours': line.number_of_hours,
                'amount': line.amount,
                'th_daily_wage': line.th_daily_wage,
                'slip_id': self.id}) for line in self.worked_days_line_ids],
            'input_line_ids': [(0, 0, {
                'name': line.name,
                'sequence': line.sequence,
                'input_type_id': line.input_type_id.id,
                'amount': line.amount,
                'slip_id': self.id}) for line in self.input_line_ids]
        })

        return {
            'type': 'ir.actions.act_window',
            'name': 'Sửa dòng phiếu lương',
            'res_model': 'hr.payroll.edit.payslip.lines.wizard',
            'view_mode': 'form',
            'target': 'new',
            'binding_model_id': self.env['ir.model.data']._xmlid_to_res_id('hr_payroll.model_hr_payslip'),
            'binding_view_types': 'form',
            'res_id': wizard.id
        }

    @api.depends('employee_id', 'employee_id.th_employee_quit_date', 'date_from', 'date_to')
    def _compute_th_is_severance_payslip(self):
        """Xác định phiếu lương quyết toán thôi việc"""
        for record in self:
            record.th_is_severance_payslip = False
            quit_date = record.employee_id.th_employee_quit_date
            if record.employee_id and quit_date:
                if record.date_from <= quit_date <= record.date_to:
                    record.th_is_severance_payslip = True
                else:
                    record.th_is_severance_payslip = False


    def th_get_worked_days(self, code = None, status=None, field='number_of_days'):
        """
        Lấy tổng số ngày/giờ công theo code và (tuỳ chọn) trạng thái hợp đồng
        """
        self.ensure_one()
        if field not in ('number_of_days', 'number_of_hours', 'amount', 'th_daily_wage'):
            field = 'number_of_days'
        if not self.worked_days_line_ids:
            return 0.0
        lines = self.worked_days_line_ids.filtered(lambda l: l.code == code)
        if status:
            lines = lines.filtered(lambda l: l.th_applicable_employee == status)
        if not code :
            lines = self.worked_days_line_ids
            return sum(lines.mapped(field)) if lines else 0.0
        return sum(lines.mapped(field)) if lines else 0.0

    def _get_localdict(self):
        """Override để thêm slip object và helper methods vào localdict"""
        localdict = super()._get_localdict()
        
        localdict['slip'] = self
        localdict['get_worked_days'] = lambda code, status=None, field='number_of_days': \
            self.th_get_worked_days(code, status, field)
        
        return localdict

    def action_send_mass_payslip_mail(self):
        """
        Gửi hàng loạt phiếu lương qua email
        Chia thành batch nếu số lượng > 50
        """
        # Lấy các phiếu lương cần gửi (có thể thêm điều kiện lọc)
        payslips_to_send = self.filtered(lambda p: p.state in ['done', 'paid'])

        if not payslips_to_send:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Cảnh báo'),
                    'message': _('Không có phiếu lương nào để gửi. Vui lòng chọn phiếu lương đã hoàn thành.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        batch_size = 50

        if len(payslips_to_send) > batch_size:
            # Gửi theo batch nếu số lượng lớn
            for i in range(0, len(payslips_to_send), batch_size):
                batch_payslips = payslips_to_send[i:i + batch_size]
                batch_ids = batch_payslips.ids
                self.sudo().with_delay(priority=20).send_payslip_email_batch(batch_ids)
        else:
            # Gửi cả batch dưới 50 vào 1 queue
            batch_ids = payslips_to_send.ids
            self.sudo().with_delay(priority=20).send_payslip_email_batch(batch_ids)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Gửi phiếu lương'),
                'message': _('Đã đưa tác vụ gửi phiếu lương cho %s nhân viên vào hàng đợi.', len(payslips_to_send)),
                'sticky': False,
            }
        }

    def action_payslip_cancel(self):
        for rec in self:
            if not self.env.user._is_system() and self.filtered(lambda slip: slip.state == 'done'):
                raise UserError("Không thể huỷ phiếu lương mà đã hoàn thành.")
            if rec.th_complaint_date:
                rec.message_post(body="Khiếu nại lương đã được xóa!")
            rec.write({
                'state': 'cancel',
                'th_complaint_date': False,
                'th_complaint_status': False,
            })
            rec.mapped('payslip_run_id').action_close()
