from odoo import models, fields, api
from odoo.exceptions import ValidationError


class thFeedbackStage(models.Model):
    _name = 'th.feedback.stage'
    _description = 'Giai đoạn feedback'
    _order = 'sequence'

    name = fields.Char(string='Tên', required=True)
    description = fields.Text(string='Mô tả')
    sequence = fields.Integer(string='Trình tự')
    th_ticket_stage = fields.Selection([('new', 'Mới'),
                                        ('cancel', 'Đã hủy'),
                                        ('error_classify', 'Phân loại'),
                                        ('error_processing', 'Xử lý'),
                                        ('wait_for_response', 'Chờ phản hồi'),
                                        ('solved_error', 'Đã xử lý'),
                                        ('close', 'Đóng')],
                                       string='Giai đoạn phiếu')
    fold = fields.Boolean(string='Đóng trong kanban')
    ticket_count = fields.Integer(string='Số lượng phiếu')
    legend_normal = fields.Char(string='Trạng thái mặc định', default='Đang thực hiện')
    legend_blocked = fields.Char(string='Trạng thái bị chặn', default='Đã bị khóa')
    legend_done = fields.Char(string='Trạng thái hoàn tất', default='Sẵn sàng')

    def action_open_feedback_ticket(self):
        pass
        return {}

    @api.onchange('name')
    def check_duplicate_name(self):
        if self.name and self.env['th.feedback.stage'].search([('name', '=', self.name)]):
            raise ValidationError(f'Giai đoạn {self.name} đã tồn tại')
