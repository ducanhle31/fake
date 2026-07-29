# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta
from dateutil.relativedelta import relativedelta
import logging

_logger = logging.getLogger(__name__)


class ThPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    th_mail_sent_count = fields.Integer('Đã gửi', compute='_compute_mail_statistics')
    th_mail_delivered_count = fields.Integer('Đã nhận', compute='_compute_mail_statistics')
    th_mail_opened_count = fields.Integer('Đã mở', compute='_compute_mail_statistics')
    th_mail_failed_count = fields.Integer('Lỗi', compute='_compute_mail_statistics')

    # Các trường tỷ lệ % dựa trên số email đã gửi
    th_mail_delivered_ratio = fields.Integer('Tỷ lệ đã nhận (%)', compute='_compute_mail_statistics')
    th_mail_opened_ratio = fields.Integer('Tỷ lệ đã mở (%)', compute='_compute_mail_statistics')
    th_mail_failed_ratio = fields.Integer('Tỷ lệ lỗi (%)', compute='_compute_mail_statistics')

    th_run_type = fields.Selection([('settled', 'Đợt quyết toán'),
                                    ('advance', 'Đợt tạm ứng')],
                                   required=True,
                                   string='Loại đợt lương',
                                   default='settled')
    th_advance_rate = fields.Float(string="Tỷ lệ tạm ứng")
    th_rounding_rule = fields.Selection([('none', 'Không làm tròn'),
                                         ('round_to_thousands', 'Làm tròn đến hàng nghìn'),
                                         ('round_to_tens_thousands', 'Làm tròn đến hàng chục nghìn'),
                                         ('round_to_hundred_thousands', 'Làm tròn đến hàng trăm nghìn')],
                                        string="Quy tắc làm tròn",
                                        default='none')
    th_advance_salary_id = fields.Many2one('hr.payslip.run',
                                           domain="[('th_run_type', '=', 'advance'),"
                                                  "('date_start', '>=', date_start),"
                                                  "('date_end', '<=', date_end),"
                                                  "('id', '!=', id)]",
                                           string="Đợt tạm ứng liên kết")
    th_actual_working_days = fields.Float(string='Số ngày làm việc thực tế',
                                          compute='_compute_th_actual_working_days',
                                          store=True, readonly=False, )

    th_check_approve = fields.Boolean(string='Check người được phê duyệt', compute='_compute_th_check_approve')

    def _compute_th_check_approve(self):
        for record in self:
            try:
                if eval(self.env['ir.config_parameter'].sudo().get_param('th_approver_ids')):
                    hr_approve = self.env['res.users'].sudo().search(
                        [('id', 'in', eval(self.env['ir.config_parameter'].sudo().get_param('th_approver_ids')))])
                    record.th_check_approve = self.env.user.id in hr_approve.ids
                else:
                    record.th_check_approve = False
            except Exception:
                record.th_check_approve = False
            
    @api.model
    def create(self, vals_list):
        """Override create để tự động quét dữ liệu chờ theo kỳ lương và đẩy vào phiếu lương nếu có sẵn .
        """
        records = super().create(vals_list)
        for run in records:
            try:
                run._th_process_pending_input_data()
            except Exception:
                pass
        return records

    def write(self, vals):
        _STATE_LABELS = {
            'draft': 'Mới',
            'verify': 'Đã được xác nhận',
            'close': 'Hoàn thành',
            'paid': 'Đã thanh toán',
        }
        old_states = {rec.id: rec.state for rec in self} if 'state' in vals else {}
        result = super().write(vals)
        if old_states:
            new_state = vals['state']
            new_label = _STATE_LABELS.get(new_state, new_state)
            for rec in self:
                old_state = old_states.get(rec.id)
                if old_state != new_state:
                    old_label = _STATE_LABELS.get(old_state, old_state)
                    rec.message_post(
                        body=_(
                            'Chuyển trạng thái: <b>%s</b> → <b>%s</b>',
                            old_label, new_label,
                        ),
                        message_type='notification',
                        subtype_xmlid='mail.mt_note',
                    )
        return result

    def _th_process_pending_input_data(self):
        """Tự động quét bảng th.input.data (trạng thái pending) theo kỳ lương
        của đợt và đẩy vào các phiếu lương trong đợt (nếu có).
        Cập nhật trạng thái bản ghi chờ thành 'settled' hoặc 'advance' 
        tùy theo loại đợt lương.
        """
        for run in self:
            # Tính kỳ lương từ date_start của đợt
            period = self._th_format_period_from_date(run.date_start)
            if not period or not run.slip_ids:
                continue

            # Map phiếu lương theo employee_id 
            slip_by_emp = {s.employee_id.id: s for s in run.slip_ids}

            # Tìm các bản ghi chờ khớp kỳ lương và nhân viên
            inputs = self.env['th.input.data'].search([
                ('th_period', '=', period),
                ('th_state', '=', 'pending'),
                ('th_employee_id', 'in', list(slip_by_emp.keys()) or [0])
            ])

            for inp in inputs:
                slip = slip_by_emp.get(inp.th_employee_id.id)
                if not slip:
                    continue

                amount = inp.th_total or (inp.th_quantity or 0.0) * (inp.th_price or 0.0)

                # Kiểm tra xem đã có input line nào cho input type này chưa
                existing_input = self.env['hr.payslip.input'].search([
                    ('payslip_id', '=', slip.id),
                    ('input_type_id', '=', inp.th_input_type_id.id),
                ], limit=1)

                if existing_input:
                    # Nếu đã có, cập nhật amount
                    existing_input.write({
                        'amount': amount,
                        'th_quantity': inp.th_quantity or 0.0,
                    })
                else:
                    # Nếu chưa có, tạo mới
                    self.env['hr.payslip.input'].create({
                        'payslip_id': slip.id,
                        'input_type_id': inp.th_input_type_id.id,
                        'name': inp.th_input_type_id.name,
                        'amount': amount,
                        'th_quantity': inp.th_quantity or 0.0,
                        'contract_id': slip.contract_id.id if slip.contract_id else False,
                    })

                # Cập nhật trạng thái bản ghi chờ theo loại đợt lương
                inp.th_state = 'advance' if run.th_run_type == 'advance' else 'settled'

    @api.depends('date_start')
    def _compute_th_actual_working_days(self):
        """Tính số ngày làm việc thực tế 
        """
        for run in self:
            if not run.date_start:
                run.th_actual_working_days = 0.0
                continue

            run.th_actual_working_days = run._compute_working_days_for_period(run.date_start)

    def _get_work_days_compensate_for_holidays(self, date):
        """Lấy danh sách ngày bù cho ngày lễ trong năm"""
        this_year_first_day = date.replace(day=1, month=1)
        this_year_last_day = date.replace(day=31, month=12)
        calendar_leave_ids = self.env['resource.calendar.leaves'].sudo().search([
            ('th_work_for_leave_state', '=', True)
        ]).mapped('id')

        offset_day = []
        if not calendar_leave_ids:
            return offset_day

        for record in calendar_leave_ids:
            work_for_leaves = self.env['th.work.for.leave'].sudo().search([
                ('th_calendar_leave_id', '=', record),
                ('th_wfl_date', '>=', this_year_first_day),
                ('th_wfl_date', '<=', this_year_last_day),
            ])

            if work_for_leaves:
                for rec in work_for_leaves:
                    offset_day.append({
                        'th_wfl_work_date': rec.th_wfl_date,
                        'th_work_hours': rec.th_work_hours,
                        'th_wfl_workday': rec.th_work_day,
                        'th_wfl_select_session': rec.th_wfl_select_session,
                    })

        return offset_day

    @api.model
    def _compute_working_days_for_period(self, reference_date=None):

        if not reference_date:
            reference_date = fields.Date.today()

        # Lấy ngày đầu và cuối tháng
        date_from = reference_date.replace(day=1)
        date_to = (date_from + relativedelta(months=1)) - timedelta(days=1)

        saturday = 5
        sunday = 6
        work_all_day = 1
        number_of_working_days = 0.0

        # Lấy danh sách ngày bù cho ngày lễ
        wf_leaves = self._get_work_days_compensate_for_holidays(date_from)
        saturday_all, sunday_all, sunday_half_am, sunday_half_pm = [], [], [], []

        for wf_leave in wf_leaves:
            if wf_leave['th_wfl_work_date'].weekday() == saturday and wf_leave['th_wfl_select_session'] != 'am':
                saturday_all.append(wf_leave['th_wfl_work_date'])
            if wf_leave['th_wfl_work_date'].weekday() == sunday:
                if wf_leave['th_wfl_select_session'] == 'all':
                    sunday_all.append(wf_leave['th_wfl_work_date'])
                elif wf_leave['th_wfl_select_session'] == 'pm':
                    sunday_half_pm.append(wf_leave['th_wfl_work_date'])
                elif wf_leave['th_wfl_select_session'] == 'am':
                    sunday_half_am.append(wf_leave['th_wfl_work_date'])

        # Duyệt qua từng ngày trong kỳ
        current_date = date_from
        while current_date <= date_to:
            if ((current_date.weekday() != sunday and current_date.weekday() != saturday) or
                    (current_date.weekday() == saturday and current_date in saturday_all) or
                    (current_date.weekday() == sunday and current_date in sunday_all)):
                number_of_working_days += work_all_day

            elif ((current_date.weekday() == saturday and current_date not in saturday_all) or
                  (current_date.weekday() == sunday and current_date in sunday_half_am + sunday_half_pm)):
                number_of_working_days += work_all_day / 2

            # Trừ đi ngày lễ được bù
            compensated_dates = self.env['th.work.for.leave'].search([
                ('th_compensated_date', '=', current_date)
            ])
            for compensated_date in compensated_dates:
                calendar_leave = self.env['resource.calendar.leaves'].search([
                    ('th_calendar_wfl_ids', 'in', compensated_date.id)
                ], limit=1)
                if calendar_leave:
                    number_of_working_days -= compensated_date.th_work_day

            current_date += timedelta(days=1)

        return number_of_working_days

    @api.model
    def _th_format_period_from_date(self, d):
        """Định dạng kỳ lương từ ngày về MM/YYYY"""
        if not d:
            return False
        if isinstance(d, str):
            # d có dạng 'YYYY-MM-DD'
            year, month, _day = d.split('-')
            return f"{month}/{year}"
        return f"{str(d.month).zfill(2)}/{d.year}"

    def _compute_mail_statistics(self):
        """
        Tính toán thống kê email: đã gửi, đã nhận, đã mở, lỗi
        Tính toán tỷ lệ % dựa trên tổng số email đã gửi
        """
        for run in self:
            payslip_ids = run.slip_ids.ids
            if not payslip_ids:
                run.th_mail_sent_count = 0
                run.th_mail_delivered_count = 0
                run.th_mail_opened_count = 0
                run.th_mail_failed_count = 0
                run.th_mail_delivered_ratio = 0
                run.th_mail_opened_ratio = 0
                run.th_mail_failed_ratio = 0
                continue
            mails = self.env['th.payslip.mail.sent'].sudo().search([
                ('th_payslip_id', 'in', payslip_ids)
            ])
            sent_count = len(mails)
            delivered_count = len(mails.filtered(lambda m: m.state == 'sent'))
            failed_count = len(mails.filtered(lambda m: m.state == 'exception'))
            opened_count = 0

            run.th_mail_sent_count = sent_count
            run.th_mail_delivered_count = delivered_count
            run.th_mail_opened_count = opened_count
            run.th_mail_failed_count = failed_count

            if sent_count > 0:
                run.th_mail_delivered_ratio = int(100.0 * delivered_count / sent_count)
                run.th_mail_opened_ratio = int(100.0 * opened_count / sent_count)
                run.th_mail_failed_ratio = int(100.0 * failed_count / sent_count)
            else:
                run.th_mail_delivered_ratio = 0
                run.th_mail_opened_ratio = 0
                run.th_mail_failed_ratio = 0

    def th_action_view_sent_mails(self):
        """Xem danh sách tất cả email đã được tạo cho đợt lương này"""
        self.ensure_one()
        return {
            'name': _('Email đã gửi'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.payslip.mail.sent',
            'view_mode': 'tree,form',
            'domain': [('th_payslip_id', 'in', self.slip_ids.ids)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def th_action_view_delivered_mails(self):
        """Xem danh sách email đã gửi thành công (đã nhận)"""
        self.ensure_one()
        return {
            'name': _('Email đã nhận'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.payslip.mail.sent',
            'view_mode': 'tree,form',
            'domain': [
                ('th_payslip_id', 'in', self.slip_ids.ids),
                ('state', '=', 'sent')
            ],
            'context': {'create': False, 'edit': False, 'delete': 'False'}
        }

    def th_action_view_failed_mails(self):
        """Xem danh sách email bị lỗi"""
        self.ensure_one()
        return {
            'name': _('Email lỗi'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.payslip.mail.sent',
            'view_mode': 'tree,form',
            'domain': [
                ('th_payslip_id', 'in', self.slip_ids.ids),
                ('state', '=', 'exception')
            ],
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_send_payslip_by_email(self):
        """Tạo queue job để gửi phiếu lương cho tất cả nhân viên trong đợt lương."""
        self.ensure_one()
        payslips_to_send = self.slip_ids.filtered(lambda p: p.employee_id.work_email)
        if not payslips_to_send:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Gửi phiếu lương'),
                    'message': _('Không có phiếu lương nào cần gửi.'),
                    'sticky': False,
                }
            }
        batch_size = 50
        if len(payslips_to_send) > batch_size:
            for i in range(0, len(payslips_to_send), batch_size):
                batch_payslips = payslips_to_send[i:i + batch_size]
                batch_ids = batch_payslips.ids
                self.env['hr.payslip'].sudo().with_delay(priority=20).send_payslip_email_batch(batch_ids)
        else:
            batch_ids = payslips_to_send.ids
            self.env['hr.payslip'].sudo().with_delay(priority=20).send_payslip_email_batch(batch_ids)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Gửi phiếu lương'),
                'message': _('Đã đưa tác vụ gửi phiếu lương cho %s nhân viên vào hàng đợi.', len(payslips_to_send)),
                'sticky': False,
            }
        }
