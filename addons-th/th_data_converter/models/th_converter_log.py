# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

# Trạng thái kết quả của từng bản ghi log
STATUS_SELECTION = [
    ('success', 'Thành công'),
    ('fail', 'Thất bại'),
    ('skipped', 'Bỏ qua'),
]


class ThConverterLog(models.Model):

    _name = 'th.converter.log'
    _description = 'Nhật ký chuyển đổi dữ liệu (Data Converter Log)'
    _order = 'id desc'

    mapping_id = fields.Many2one(
        comodel_name='th.converter.mapping',
        string='Cấu hình Mapping',
        ondelete='cascade',
        index=True,
        readonly=True,
    )
    relation_id = fields.Many2one(
        comodel_name='th.converter.relation',
        string='Quan hệ chuyển đổi',
        ondelete='set null',
        readonly=True,
        index=True,
        help='Liên kết tới quan hệ ID chuyển đổi tương ứng của bản ghi này.',
    )
    th_status = fields.Selection(
        selection=STATUS_SELECTION,
        string='Kết quả',
        required=True,
        readonly=True,
        index=True,
    )
    th_is_dry_run = fields.Boolean(
        string='Dry Run',
        readonly=True,
        help='True nếu đây là log từ lần chạy mô phỏng (không ghi thật vào DB).',
    )
    # Thông tin bản ghi nguồn
    th_source_id = fields.Integer(
        string='ID nguồn',
        readonly=True,
        help='ID của bản ghi ở model nguồn.',
    )
    th_source_model = fields.Char(
        string='Model nguồn',
        readonly=True,
        help='Tên kỹ thuật của model nguồn (lưu string để log tồn tại dù model bị xóa).',
    )
    th_source_name = fields.Char(
        string='Tên nguồn',
        readonly=True,
        help='Tên hiển thị của bản ghi nguồn.',
    )
    # Thông tin bản ghi đích
    th_target_id = fields.Integer(
        string='ID đích',
        readonly=True,
        help='ID của bản ghi được tạo ở model đích. Rỗng nếu thất bại hoặc dry-run.',
    )
    th_target_model = fields.Char(
        string='Model đích',
        readonly=True,
    )
    th_target_name = fields.Char(
        string='Tên đích',
        readonly=True,
        help='Tên hiển thị của bản ghi đích.',
    )
    # Chi tiết lỗi
    th_error_msg = fields.Text(
        string='Chi tiết lỗi',
        readonly=True,
    )
    # Thời gian
    th_start_date = fields.Datetime(
        string='Bắt đầu',
        readonly=True,
    )
    th_end_date = fields.Datetime(
        string='Kết thúc',
        readonly=True,
    )
    th_duration = fields.Float(
        string='Thời gian xử lý (giây)',
        compute='_compute_duration',
        digits=(10, 3),
    )
    th_values_preview = fields.Text(
        string='Giá trị dự kiến (JSON)',
        readonly=True,
        help='Preview dict values sẽ được ghi vào model đích. Chỉ lưu khi dry-run hoặc thất bại.',
    )

    @api.depends('th_start_date', 'th_end_date')
    def _compute_duration(self):
        """Tính thời gian xử lý từng bản ghi."""
        for rec in self:
            if rec.th_start_date and rec.th_end_date:
                delta = rec.th_end_date - rec.th_start_date
                rec.th_duration = delta.total_seconds()
            else:
                rec.th_duration = 0.0

    def action_open_source_record(self):
        """Mở bản ghi nguồn trong một cửa sổ mới (nếu model còn tồn tại)."""
        self.ensure_one()
        if not self.th_source_model or not self.th_source_id:
            return {}
        return {
            'type': 'ir.actions.act_window',
            'res_model': self.th_source_model,
            'res_id': self.th_source_id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'create': False, 'edit': False, 'delete': False}
        }

    def action_open_target_record(self):
        """Mở bản ghi đích trong một cửa sổ mới (nếu tạo thành công)."""
        self.ensure_one()
        if not self.th_target_model or not self.th_target_id:
            return {}
        return {
            'type': 'ir.actions.act_window',
            'res_model': self.th_target_model,
            'res_id': self.th_target_id,
            'view_mode': 'form',
            'target': 'new',
            'context': {'create': False, 'edit': False, 'delete': False}
        }
