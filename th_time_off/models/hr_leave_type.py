from odoo import models, fields, api
from lxml import etree
from collections import defaultdict
from odoo.addons.resource.models.resource import Intervals
from datetime import time, timedelta, datetime


class th_HolidaysRequest(models.Model):
    _inherit = 'hr.leave.type'

    leave_validation_type = fields.Selection(default="manager")

    responsible_id = fields.Many2one(
        'res.users', 'Responsible Time Off Officer',
        domain=lambda self: [('groups_id', 'in', self.env.ref(
            'hr_holidays.group_hr_holidays_user').id)],
        help="Choose the Time Off Officer who will be notified to approve allocation or Time Off request")

    th_check_type = fields.Selection([
        ('is_paid_leave', 'Paid Leave'),
        ('is_paternity_leave', 'Paternity Leave'),  # for dad
        ('is_maternity_leave', 'Maternity Leave'),  # for mom
        ('is_wedding_leave', 'Wedding Leave'),
        ('is_funeral_leave', 'Funeral Leave'),
    ], string="Type check")

    employee_requests = fields.Selection([
        ('yes', 'Extra Days Requests Allowed'),
        ('no', 'Not Allowed')], default="no", required=True, string="Employee Requests")

    leave_validation_type = fields.Selection(selection_add=[
        ('th_second_approval', 'Duyệt 2 lần'),
    ], ondelete={'th_second_approval': 'cascade'})

    # @api.model
    # def fields_view_get(self, view_id=None, view_type='form', toolbar=False, submenu=False):
    #     ret_val = super().fields_view_get(view_id=view_id,view_type=view_type, toolbar=toolbar, submenu=submenu)
    #     if view_type == 'form':
    #         document = etree.XML(ret_val['arch'])
    #         if 'allocation_validation_type' in ret_val['fields']:
    #             if self._context['lang'] == 'vi_VN':
    #                 ret_val['fields']['allocation_validation_type']['selection'] = [
    #                     ('no', 'Không cần xác thực'), ('officer', 'Được chấp thuận bởi nhân viên quản lý nghỉ phép')]
    #             else:
    #                 ret_val['fields']['allocation_validation_type']['selection'] = [
    #                     ('no', 'No validation needed'), ('officer', 'Approved by Time Off Officer')]
    #         ret_val['arch'] = etree.tostring(document, encoding='unicode')
    #     return ret_val


    @api.depends_context('employee_id', 'default_employee_id', 'default_date_from')
    def _compute_leaves(self):
        """Override để thêm depends_context 'default_date_from' -
        đảm bảo recompute khi ngày nghỉ phép thay đổi trên form"""
        super()._compute_leaves()

    def get_employees_days(self, employee_ids, date=None):
        result = {
            employee_id: {
                leave_type.id: {
                    'allocation': leave_type.requires_allocation,
                    'type_class': leave_type.request_unit,
                    'name': leave_type.name,
                    'max_leaves': 0,
                    'leaves_taken': 0,
                    'remaining_leaves': 0,
                    'virtual_remaining_leaves': 0,
                    'virtual_leaves_taken': 0,
                } for leave_type in self
            } for employee_id in employee_ids
        }
        if not date:
            date = fields.Date.to_date(self.env.context.get('default_date_from')) or fields.Date.context_today(self)

        year_start_date = date.replace(month=1, day=1)
        year_end_date = date.replace(month=12, day=31)

        requests = self.env['hr.leave'].search([
            ('employee_id', 'in', employee_ids),
            ('state', 'in', ['confirm', 'validate1', 'validate2', 'validate']),
            ('holiday_status_id', 'in', self.ids),
            ('date_from', '<=', year_end_date),
            ('date_to', '>=', year_start_date),
        ])

        allocations = self.env['hr.leave.allocation'].search([
            ('employee_id', 'in', employee_ids),
            ('state', 'in', ['confirm', 'validate1', 'validate']),
            ('holiday_status_id', 'in', self.ids),
            ('date_from', '<=', year_end_date),
            ('date_to', '>=', year_start_date),
        ])

        for request in requests:
            status_dict = result[request.employee_id.id][request.holiday_status_id.id]
            status_dict['virtual_remaining_leaves'] -= (request.number_of_hours_display
                                                        if request.leave_type_request_unit == 'hour'
                                                        else request.number_of_days)
            status_dict['virtual_leaves_taken'] += (request.number_of_hours_display
                                                    if request.leave_type_request_unit == 'hour'
                                                    else request.number_of_days)
            if request.state == 'validate':
                status_dict['leaves_taken'] += (request.number_of_hours_display
                                                if request.leave_type_request_unit == 'hour'
                                                else request.number_of_days)
                status_dict['remaining_leaves'] -= (request.number_of_hours_display
                                                    if request.leave_type_request_unit == 'hour'
                                                    else request.number_of_days)

        for allocation in allocations.sudo():
            status_dict = result[allocation.employee_id.id][allocation.holiday_status_id.id]
            if allocation.state == 'validate':
                status_dict['virtual_remaining_leaves'] += (allocation.number_of_hours_display
                                                            if allocation.type_request_unit == 'hour'
                                                            else allocation.number_of_days)
                status_dict['max_leaves'] += (allocation.number_of_hours_display
                                              if allocation.type_request_unit == 'hour'
                                              else allocation.number_of_days)
                status_dict['remaining_leaves'] += (allocation.number_of_hours_display
                                                    if allocation.type_request_unit == 'hour'
                                                    else allocation.number_of_days)

        # Giới hạn số ngày phép theo tháng cho loại is_paid_leave
        # Quy tắc: mỗi tháng = 1 ngày phép, tính từ tháng lên chính thức của nhân viên
        leave_month = date.month
        leave_year = date.year
        # Lấy thông tin nhân viên để lấy ngày lên chính thức
        employees = self.env['hr.employee'].browse(employee_ids)
        employee_promo_map = {
            emp.id: emp.th_employee_official_promotion_date
            for emp in employees
        }
        for employee_id in employee_ids:
            promotion_date = employee_promo_map.get(employee_id)
            if not promotion_date:
                # Chưa có ngày lên chính thức giữ nguyên tổng allocation
                continue
            for leave_type in self:
                if leave_type.th_check_type == 'is_paid_leave':
                    status_dict = result[employee_id][leave_type.id]
                    if status_dict['max_leaves'] > 0:
                        promo_month = promotion_date.month
                        promo_year = promotion_date.year
                        # Nếu nghỉ phép trước tháng lên chính thức trả về 0 ngày phép
                        if (leave_year, leave_month) < (promo_year, promo_month):
                            status_dict['max_leaves'] = 0
                            status_dict['remaining_leaves'] = 0 - status_dict['leaves_taken']
                            status_dict['virtual_remaining_leaves'] = 0 - status_dict['virtual_leaves_taken']
                            continue
                            
                        current_month = fields.Date.today().month
                        if promo_year == leave_year:
                            # Nhân viên mới trong năm: không có phép dư, chỉ tính số tháng từ lúc lên chính thức
                            month_limit = leave_month - promo_month + 1
                        else:
                            # Phép dư = Tổng phân bổ hiện có - Các tháng đã qua của năm nay
                            carry_over = status_dict['max_leaves'] - current_month
                            month_limit = carry_over + leave_month
                            
                        month_limit = max(month_limit, 0)
                        if month_limit < status_dict['max_leaves']:
                            status_dict['max_leaves'] = month_limit
                            status_dict['remaining_leaves'] = month_limit - status_dict['leaves_taken']
                            status_dict['virtual_remaining_leaves'] = month_limit - status_dict['virtual_leaves_taken']

        return result

    @api.model
    def delete_values_hr_leave_type(self):
        for rec in self.sudo().search([('name', 'in', ['Sick Time Off', 'Compensatory Days', 'Paid Time Off', 'Unpaid'])]):
            rec.sudo().write({'active': False})
            