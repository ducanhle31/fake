# -*- coding: utf-8 -*-
import datetime

from odoo import models, fields, api, Command, _, exceptions
import pytz, time
from dateutil.relativedelta import relativedelta
from datetime import date, timedelta

from odoo.exceptions import ValidationError
from odoo.tools.misc import format_date
from odoo.http import request

class HrEmployee(models.Model):

    _inherit = 'hr.employee'
    _sql_constraints = [
        ('unique_employee_pin', 'UNIQUE(pin)', _('No duplication of PIN numbers is allowed'))
    ]

    th_miss_att = fields.Boolean('Missed Attendance')
    th_report_department = fields.Char('Department AUM', compute='compute_th_report_department')

    @api.model_create_multi
    def create(self, vals_list):
        # self.th_check_pin_employee(va)
        res = super(HrEmployee, self).create(vals_list)
        for vals in vals_list:
            if vals.get('pin'):
                # Collect all pins from the created records
                pins = [rec.pin for rec in res if rec.pin]
                if not pins:
                    continue

                # Make a single query to get all unknown attendance records
                all_att_unknown = self.env['th.att.unknown.employee'].search([('th_pin', 'in', pins)])

                # Group records by pin for easy access
                att_unknown_by_pin = {}
                for att in all_att_unknown:
                    if att.th_pin not in att_unknown_by_pin:
                        att_unknown_by_pin[att.th_pin] = []
                    att_unknown_by_pin[att.th_pin].append(att)

                # Process the data
                vals_list_att = []
                for rec in res:
                    if not rec.pin or rec.pin not in att_unknown_by_pin:
                        continue

                    att_unknown_records = att_unknown_by_pin[rec.pin]
                    vals_list_att += [{'employee_id': rec.id,
                                       'th_attendance_number': rec.pin,
                                       'check_in': datetime.datetime.strptime((att.th_attendance_date.strftime('%Y-%m-%d')+ ' ' + att.th_checkin_time), '%Y-%m-%d %H:%M:%S' if len(att.th_checkin_time.split(':'))>=3 else '%Y-%m-%d %H:%M') - timedelta(hours=7) if att.th_checkin_time else False,
                                       'check_out': datetime.datetime.strptime((att.th_attendance_date.strftime('%Y-%m-%d')+ ' ' + att.th_checkout_time), '%Y-%m-%d %H:%M:%S' if len(att.th_checkin_time.split(':'))>=3 else '%Y-%m-%d %H:%M') - timedelta(hours=7) if att.th_checkout_time else False} for att in att_unknown_records]

                # Mark all processed records as inactive in a single write operation
                if all_att_unknown:
                    all_att_unknown.write({'active': False})

                # Create attendance records
                if vals_list_att:
                    self.env['hr.attendance'].create(vals_list_att)
        return res

    def write(self, values):
        # Add code here
        for rec in self:
            if values.get('pin'):
                unknown_employee = self.env['th.att.unknown.employee'].search([('th_pin', '=', rec.pin), ('active', '=', False)], order="th_attendance_date desc")
                unknown_employee.write({'active': True})
                if unknown_employee:
                    attendance_ids = self.env['hr.attendance'].search([("th_attendance_date", ">", unknown_employee[0].th_attendance_date), ("employee_id", "=", rec.id)])
                    values_unknown = []
                    for attendance_id in attendance_ids:
                        values_unknown += [{
                            'th_pin': rec.pin,
                            'th_emp_name': unknown_employee[0].th_emp_name,
                            'th_attendance_date': attendance_id.th_attendance_date,
                            'th_checkin_time': (attendance_id.check_in + timedelta(hours=7)).strftime("%H:%M:%S") if attendance_id.check_in else False,
                            'th_checkout_time': (attendance_id.check_out + timedelta(hours=7)).strftime("%H:%M:%S") if attendance_id.check_out else False,
                        }]
                    self.env['th.att.unknown.employee'].create(values_unknown)
                self.env['hr.attendance'].search([('employee_id', '=', rec.id)]).write({'active': False})
        res = super(HrEmployee, self).write(values)
        if values.get('pin'):
            # Collect all pins from the records
            pins = [rec.pin for rec in self if rec.pin]
            if not pins:
                return res

            # Make a single query to get all unknown attendance records
            all_att_unknown = self.env['th.att.unknown.employee'].search([('th_pin', 'in', pins)])

            # Group records by pin for easy access
            att_unknown_by_pin = {}
            for att in all_att_unknown:
                if att.th_pin not in att_unknown_by_pin:
                    att_unknown_by_pin[att.th_pin] = []
                att_unknown_by_pin[att.th_pin].append(att)

            # Process the data
            vals_list_att = []
            for rec in self:
                if not rec.pin or rec.pin not in att_unknown_by_pin:
                    continue

                att_unknown_records = att_unknown_by_pin[rec.pin]
                vals_list_att += [{'employee_id': rec.id,
                                   'th_attendance_number': rec.pin,
                                   'th_att_code': "WORK100",
                                   'check_in': datetime.datetime.strptime((att.th_attendance_date.strftime('%Y-%m-%d') + ' ' + att.th_checkin_time),'%Y-%m-%d %H:%M:%S' if len(att.th_checkin_time.split(':'))>=3 else '%Y-%m-%d %H:%M') - timedelta(hours=7) if att.th_checkin_time else False,
                                   'check_out': datetime.datetime.strptime((att.th_attendance_date.strftime('%Y-%m-%d') + ' ' + att.th_checkout_time),'%Y-%m-%d %H:%M:%S' if len(att.th_checkin_time.split(':'))>=3 else '%Y-%m-%d %H:%M') - timedelta(hours=7) if att.th_checkout_time else False} for att in att_unknown_records]

            # Mark all processed records as inactive in a single write operation
            if all_att_unknown:
                all_att_unknown.write({'active': False})

            # Create attendance records
            if vals_list_att:
                self.env['hr.attendance'].create(vals_list_att)
        return res

    @api.onchange('pin')
    def onchange_check_pin_employee(self):
        for rec in self:
            if rec.pin and self.search([('pin', '=', rec.pin)]):
                raise ValidationError(_("Mã chấm công đã tồn tại trong hệ thống!"))

    def th_check_duplicate_online_attendance(self):
        """Kiểm tra chấm công online gần trong 5 phút gần đây
        - Check In: Kiểm tra check in gần trong 5 phút
        - Check Out: Kiểm tra check out quá nhanh sau khi check in (dưới 5 phút)
        Nếu phát hiện và chưa xác nhận, trả về action mở wizard xác nhận.
        """
        self.ensure_one()
        action_date = fields.Datetime.now()
        five_minutes_ago = action_date - timedelta(minutes=5)
        today_date = action_date.date()
        th_att_code = self.env['ir.config_parameter'].sudo().get_param('th_kiosk_att')
        
        # Tìm bản ghi attendance hiện tại (chưa checkout hoặc đã checkout)
        current_attendance = self.env['hr.attendance'].search([
            ('employee_id', '=', self.id),
            ('th_att_code', '=', th_att_code),
            ('th_attendance_date', '=', today_date),
        ], order='id desc', limit=1)
        
        # Trường hợp 1: Đang chuẩn bị Check In - kiểm tra check out gần trong 5 phút
        if not current_attendance or current_attendance.check_out:
            recent_attendance = self.env['hr.attendance'].search([
                ('employee_id', '=', self.id),
                ('th_att_code', '=', th_att_code),
                ('th_attendance_date', '=', today_date),
                ('check_out', '>=', five_minutes_ago),
            ], order='id desc', limit=1)
            
            if recent_attendance and recent_attendance.check_in:
                time_diff = (action_date - recent_attendance.check_in).total_seconds() / 60
                if time_diff < 5 and not self._context.get('force_attendance'):
                    view = self.env.ref('th_attendance.view_th_attendance_confirm_wizard')
                    wizard = self.env['th.attendance.confirm.wizard'].create({
                        'employee_id': self.id,
                        'last_check_time': recent_attendance.check_in,
                        'time_difference': time_diff,
                        'action_type': 'check_in',
                        'message': f"Bạn đã chấm công vào lúc {fields.Datetime.context_timestamp(self,recent_attendance.check_in).strftime('%H:%M:%S')}."
                                  f"Khoảng cách thời gian chỉ {int(time_diff)} phút {int((time_diff % 1) * 60)} giây.\n"
                                  f"Bạn có chắc chắn muốn chấm công check in không?",
                        'next_action': self.env.context.get('th_next_action'),
                    })
                    return {
                        'name': _('Xác nhận chấm công vào liên tiếp'),
                        'type': 'ir.actions.act_window',
                        'res_model': 'th.attendance.confirm.wizard',
                        'view_mode': 'form',
                        'views': [(view.id, 'form')],
                        'view_id': view.id,
                        'res_id': wizard.id,
                        'target': 'new',
                    }
        
        # Trường hợp 2: Đang chuẩn bị Check Out - kiểm tra thời gian check in làm việc quá ngắn
        elif current_attendance and not current_attendance.check_out:
            if current_attendance.check_in:
                time_diff = (action_date - current_attendance.check_in).total_seconds() / 60
                if time_diff < 5 and not self._context.get('force_attendance'):
                    view = self.env.ref('th_attendance.view_th_attendance_confirm_wizard')
                    wizard = self.env['th.attendance.confirm.wizard'].create({
                        'employee_id': self.id,
                        'last_check_time': current_attendance.check_in,
                        'time_difference': time_diff,
                        'action_type': 'check_out',
                        'message': f"Bạn vừa chấm công vào lúc {fields.Datetime.context_timestamp(self,current_attendance.check_in).strftime('%H:%M:%S')}."
                                  f"Thời gian làm việc chỉ {int(time_diff)} phút {int((time_diff % 1) * 60)} giây.\n"
                                  f"Bạn có chắc chắn muốn chấm công check out không?",
                        'next_action': self.env.context.get('th_next_action'),
                    })
                    return {
                        'name': _('Xác nhận chấm công ra sớm'),
                        'type': 'ir.actions.act_window',
                        'res_model': 'th.attendance.confirm.wizard',
                        'view_mode': 'form',
                        'views': [(view.id, 'form')],
                        'view_id': view.id,
                        'res_id': wizard.id,
                        'target': 'new',
                    }

    def _attendance_action(self, next_action):
        """Bổ sung next_action vào context (th_next_action) để wizard lấy lại và trả về đúng action."""
        self = self.with_context(th_next_action=next_action)
        return super(HrEmployee, self)._attendance_action(next_action)

    def attendance_manual(self, next_action, entered_pin=None):
        """Kế thừa và check logic trước khi vào _attendance_action:
        - Nếu sắp Check In (đang checked_out) và trong 5 phút gần nhất đã Check In, trả về wizard xác nhận.
        - Nếu đã xác nhận (force_attendance) thì tiếp tục flow gốc.
        """
        self.ensure_one()
        # Logic quyền từ module gốc
        attendance_user_and_no_pin = self.user_has_groups(
            'hr_attendance.group_hr_attendance_user,'
            '!hr_attendance.group_hr_attendance_use_pin')
        can_check_without_pin = attendance_user_and_no_pin or (self.user_id == self.env.user and entered_pin is None)

        if can_check_without_pin or (entered_pin is not None and entered_pin == self.sudo().pin):
            # Kiểm tra chấm công trong vòng 5 phút 
            if not self._context.get('force_attendance'):
                action_confirm = self.with_context(th_next_action=next_action).th_check_duplicate_online_attendance()
                if action_confirm:
                    # Quan trọng: Trả về theo dạng {'action': action_dict} để JS KioskConfirm gọi do_action()
                    return {'action': action_confirm}
            
            return super(HrEmployee, self).attendance_manual(next_action, entered_pin)

        if not self.user_has_groups('hr_attendance.group_hr_attendance_user'):
            return {'warning': _('To activate Kiosk mode without pin code, you must have access right as an Officer or above in the Attendance app. Please contact your administrator.')}
        return {'warning': _('Wrong PIN')}

    def _attendance_action_change(self):
        client_ip = request.httprequest.environ['REMOTE_ADDR']
        """ Check In/Check Out action
            Check In: create a new attendance record
            Check Out: modify check_out field of appropriate attendance record
        """
        self.ensure_one()
        action_date = fields.Datetime.now()
        today_date = action_date.date()
        th_att_code = self.env['ir.config_parameter'].sudo().get_param('th_kiosk_att')
        attendance = self.env['hr.attendance'].search([('employee_id', '=', self.id),
                                                       ('check_out', '=', False),
                                                       ('th_att_code', '=', th_att_code),
                                                       ('th_attendance_date', '=', today_date)],
                                                      order='id desc',
                                                      limit=1)
        if attendance:
            attendance.check_out = action_date
            attendance.th_checkout_ip = client_ip
        else:
            vals = {
                'employee_id': self.id,
                'check_in': action_date,
                'th_checkin_ip': client_ip,
                'th_attendance_date': today_date,
                'th_att_code': th_att_code,
            }
            return self.env['hr.attendance'].with_context({'is_kiosk_mode': True}).create(vals)

        return attendance

    @api.depends('attendance_ids')
    def _compute_last_attendance_id(self):
        th_att_code = self.env['ir.config_parameter'].sudo().get_param('th_kiosk_att')
        for employee in self:
            employee.last_attendance_id = self.env['hr.attendance'].search([
                ('employee_id', '=', employee.id),
                ('th_att_code', '=', th_att_code),
                ('th_attendance_date', '=', date.today())
            ], order='id desc', limit=1)

    def _compute_hours_today(self):
        now = fields.Datetime.now()
        now_utc = pytz.utc.localize(now)
        th_att_code = self.env['ir.config_parameter'].sudo().get_param('th_kiosk_att')
        for employee in self:
            # start of day in the employee's timezone might be the previous day in utc
            tz = pytz.timezone(employee.tz)
            now_tz = now_utc.astimezone(tz)
            start_tz = now_tz + relativedelta(hour=0, minute=0)  # day start in the employee's timezone
            start_naive = start_tz.astimezone(pytz.utc).replace(tzinfo=None)

            attendances = self.env['hr.attendance'].search([
                ('employee_id', '=', employee.id),
                ('check_in', '<=', now),
                ('th_att_code', '=', th_att_code),
                ('check_out', '>=', start_naive),
            ])

            worked_hours = 0
            for attendance in attendances:
                delta = (attendance.check_out or now) - max(attendance.check_in, start_naive)
                worked_hours += delta.total_seconds() / 3600.0
            employee.hours_today = worked_hours

    @api.depends('department_id')
    def compute_th_report_department(self):
        for rec in self:
            rec.th_report_department = rec.department_id.name if rec.department_id else False
