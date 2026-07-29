from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class THLateEarlyRequest(models.Model):
    _name = 'th.late.early.request'
    _description = 'Phiếu Đi Muộn / Về Sớm'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'

    name = fields.Char('Tên phiếu', readonly=True)
    th_request_type = fields.Selection([
        ('late', 'Đi muộn'),
        ('early', 'Về sớm')
    ], string='Loại phiếu', tracking=True)
    th_employee_id = fields.Many2one('hr.employee', string='Nhân viên')
    th_request_date = fields.Date('Ngày yêu cầu', tracking=True)
    th_shift = fields.Selection([
        ('morning', 'Ca sáng'),
        ('afternoon', 'Ca chiều')
    ], string='Ca làm việc', tracking=True)
    th_time_from = fields.Float('Từ giờ', tracking=True)
    th_time_to = fields.Float('Đến giờ', tracking=True)
    th_reason = fields.Text('Lý do', tracking=True)
    th_status = fields.Selection([
        ('draft', 'Nháp'),
        ('waiting', 'Chờ xác nhận'),
        ('confirm1', 'Đã duyệt lần 1'),
        ('confirm', 'Đã xác nhận'),
        ('refuse', 'Bị từ chối')
    ], string='Trạng thái', default='draft', tracking=True)
    th_reason_refuse = fields.Char(string="Lý do từ chối")
    th_is_visible_button = fields.Boolean(default=False, compute='_compute_th_is_visible_button')

    # gán nhân viên khi tạo phiếu mới
    @api.model
    def default_get(self, fields_list):
        res = super(THLateEarlyRequest, self).default_get(fields_list)
        employee = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        if employee:
            res['th_employee_id'] = employee.id
        return res

    @api.model
    def create(self, vals):
        record = super(THLateEarlyRequest, self).create(vals)

        # Tự động sinh tên phiếu
        if record.th_employee_id and record.th_request_date:
            record.name = f"{record.th_employee_id.name} - {dict(record._fields['th_request_type'].selection).get(record.th_request_type)} - {record.th_request_date}"
        return record

    # Hiển thị thông báo cảnh báo người dùng nếu tạo phiếu có khoảng thời gian không hợp lệ với Ca làm việc đã chọn
    @api.constrains('th_time_from', 'th_time_to', 'th_shift', 'th_request_type')
    def _th_check_time_validity(self):
        for record in self:
            morning_start, morning_end = 8.0, 12.0
            afternoon_start, afternoon_end = 13.0, 17.0

            if record.th_shift == 'morning':
                if record.th_request_type == 'late' and not (morning_start <= record.th_time_to <= morning_end):
                    raise ValidationError(_("Giờ đi muộn phải nằm trong ca sáng (8:00 - 12:00)"))
                if record.th_request_type == 'early' and not (morning_start <= record.th_time_from <= morning_end):
                    raise ValidationError(_("Giờ về sớm phải nằm trong ca sáng (8:00 - 12:00)"))

            elif record.th_shift == 'afternoon':
                if record.th_request_type == 'late' and not (afternoon_start <= record.th_time_to <= afternoon_end):
                    raise ValidationError(_("Giờ đi muộn phải nằm trong ca chiều (13:00 - 17:00)"))
                if record.th_request_type == 'early' and not (afternoon_start <= record.th_time_from <= afternoon_end):
                    raise ValidationError(_("Giờ về sớm phải nằm trong ca chiều (13:00 - 17:00)"))

    # Gửi phê duyệt
    def action_submit(self):
        self.write({'th_status': 'waiting'})

    # Phê duyệt
    def action_confirm(self):
        """
        Duyệt phiếu đi muộn / về sớm chỉ cho phép quản lý trực tiếp của nhân viên hoặc quản lý nhân sự duyệt
        """
        param_value = self.env['ir.config_parameter'].sudo().get_param('th_l_a_manager_ids')
        hr_approve_ids = eval(param_value) if param_value else []
        th_validation_type = self.env['ir.config_parameter'].sudo().get_param('th_validation_type')

        for rec in self:
            if rec.th_employee_id.user_id.id == self.env.user.id:
                raise ValidationError(_("Bạn không được phép tự duyệt phiếu của chính mình."))

            if self.env.user.id in hr_approve_ids:
                rec.write({'th_status': 'confirm'})

            elif rec.th_employee_id.parent_id.user_id.id == self.env.user.id:
                if th_validation_type == 'twice' and rec.th_status == 'waiting':
                    rec.sudo().write({'th_status': 'confirm1'})
                else:
                    raise ValidationError(
                        _("Phiếu chấm công đã duyệt lần 1. Vui lòng chờ hành chính nhân sự hoặc quản lý nhân sự duyệt lần 2."))
            else:
                raise ValidationError(_("Bạn chỉ có thể duyệt phiếu của nhân viên mà bạn quản lý trực tiếp."))

    # Phê duyệt hàng loạt
    def th_action_many_request_confirm(self):
        """
        Duyệt nhiều phiếu đi muộn / về sớm cùng lúc
        Xử lý từng phiếu độc lập, nếu có lỗi sẽ log và tiếp tục với phiếu tiếp theo
        """
        success_count = 0
        error_count = 0
        error_messages = []
        
        for record in self:
            try:
                record.action_confirm()
                success_count += 1
            except Exception as e:
                error_count += 1
                error_msg = f"Phiếu {record.name or record.id} - Nhân viên {record.th_employee_id.name}: {str(e)}"
                error_messages.append(error_msg)
                _logger.error(f"Lỗi khi duyệt phiếu đi muộn/về sớm {record.id}: {str(e)}")
                continue
        
        if error_count > 0:
            message = f"Đã duyệt {success_count} phiếu thành công, {error_count} phiếu lỗi:\n" + "\n".join(error_messages[:5])
            if len(error_messages) > 5:
                message += f"\n... và {len(error_messages) - 5} lỗi khác"
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Cảnh báo'),
                    'message': message,
                    'type': 'warning',
                    'sticky': True,
                }
            }

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Thành công'),
                'message': f'Đã duyệt thành công {success_count} phiếu',
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.client', 'tag': 'reload'},
            }
        }

    # Từ chối
    def action_refuse(self):
        self.write({'th_status': 'refuse'})

    # Mở popup nhập lý do từ chối
    def action_refuse_open_view(self):
        self.ensure_one()
        return {
            'name': _('Reason'),
            'view_mode': 'form',
            'res_model': 'th.late.early.request',
            'views': [(self.env.ref('th_attendance.th_late_early_request_view_form_refuse').id, "form")],
            'type': 'ir.actions.act_window',
            'res_id': self.id,
            'target': 'new',
        }

    # ẩn hiện nút phê duyệt tùy theo điều kiện
    def _compute_th_is_visible_button(self):
        for rec in self:
            condition = rec.th_status in ['waiting', 'confirm1'] and (rec.sudo().th_employee_id.parent_id.user_id.id == self.env.uid or self.env.user.has_group('hr_attendance.group_hr_attendance_manager'))
            if condition:
                rec.th_is_visible_button = True
            else:
                rec.th_is_visible_button = False
