# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

# Trạng thái của cấu hình mapping
STATE_SELECTION = [
    ('draft', 'Nháp'),
    ('active', 'Hoạt động'),
    ('archived', 'Lưu trữ'),
]


class ThConverterMapping(models.Model):
    _name = 'th.converter.mapping'
    _description = 'Cấu hình chuyển đổi dữ liệu (Data Converter Mapping)'
    _inherit = ['th.converter.engine', 'mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(
        string='Tên cấu hình',
        required=True,
        tracking=True,
    )
    th_source_model_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model nguồn',
        required=True,
        ondelete='cascade',
        tracking=True,
        help='Model Odoo chứa dữ liệu gốc cần chuyển đổi.',
    )
    th_target_model_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model đích',
        required=True,
        ondelete='cascade',
        tracking=True,
        help='Model Odoo sẽ nhận dữ liệu sau chuyển đổi.',
    )
    th_state = fields.Selection(
        selection=STATE_SELECTION,
        string='Trạng thái',
        default='draft',
        tracking=True,
    )
    th_batch_size = fields.Integer(
        string='Kích thước batch',
        default=100,
        help='Số bản ghi xử lý trong mỗi lần. Khuyến nghị: 100-500.',
    )
    th_sync_only_new = fields.Boolean(
        string='Chỉ đồng bộ bản ghi mới',
        default=False,
        help='Nếu bật, hệ thống sẽ loại bỏ các bản ghi nguồn đã chuyển đổi thành công trước đó khỏi danh sách quét để tối ưu tốc độ.',
    )
    th_create_chatter_on_sync = fields.Boolean(
        string='Cho phép tạo mới bản ghi chatter',
        default=True,
        help='Nếu bật, hệ thống sẽ sao chép tin nhắn chatter và file đính kèm sang bản ghi đích, giữ nguyên ở bản ghi nguồn. Nếu tắt, hệ thống sẽ di chuyển chúng (làm trống ở bản ghi nguồn).',
    )
    th_limit_run_records = fields.Integer(
        string='Giới hạn mỗi lần chạy',
        default=0,
        help='Số lượng bản ghi tối đa xử lý trong một lần chạy chuyển đổi. Điền 0 hoặc để trống để chạy cho đến khi hết dữ liệu.',
    )
    th_start_offset = fields.Integer(
        string='Bắt đầu từ',
        default=0,
        help='Vị trí dòng bắt đầu quét dữ liệu nguồn (offset). Điền 0 để bắt đầu từ đầu.',
    )
    th_domain_filter = fields.Char(
        string='Bộ lọc Domain',
        help=(
            'Domain Odoo để lọc dữ liệu nguồn. Ví dụ: [(\'active\', \'=\', True)]. '
            'Để trống sẽ lấy tất cả bản ghi.'
        ),
    )
    th_field_map_ids = fields.One2many(
        comodel_name='th.converter.field_map',
        inverse_name='mapping_id',
        string='Ánh xạ trường',
    )
    th_last_run_date = fields.Datetime(
        string='Lần chạy cuối',
        readonly=True,
        tracking=True,
    )
    th_description = fields.Text(
        string='Mô tả',
    )
    th_relation_count = fields.Integer(
        string='Tổng quan hệ ID',
        compute='_compute_relation_count',
    )

    # Thống kê log (computed)
    th_total_success = fields.Integer(
        string='Tổng thành công',
        compute='_compute_log_stats',
    )
    th_total_fail = fields.Integer(
        string='Tổng thất bại',
        compute='_compute_log_stats',
    )
    th_log_count = fields.Integer(
        string='Tổng log',
        compute='_compute_log_stats',
    )
    th_success_ratio = fields.Float(
        string='Tỷ lệ thành công',
        compute='_compute_log_stats',
        floats_digits=(5, 2),
    )
    th_fail_ratio = fields.Float(
        string='Tỷ lệ thất bại',
        compute='_compute_log_stats',
        floats_digits=(5, 2),
    )

    def _compute_relation_count(self):
        """Tính tổng số bản ghi quan hệ ID của cấu hình."""
        for rec in self:
            rec.th_relation_count = self.env['th.converter.relation'].search_count([
                ('mapping_id', '=', rec.id)
            ])

    @api.depends('name')
    def _compute_log_stats(self):
        """Tính toán thống kê từ bảng log để hiển thị trên form."""
        for rec in self:
            logs = self.env['th.converter.log'].search([('mapping_id', '=', rec.id)])
            rec.th_log_count = len(logs)
            rec.th_total_success = len(logs.filtered(lambda l: l.th_status == 'success'))
            rec.th_total_fail = len(logs.filtered(lambda l: l.th_status == 'fail'))
            if rec.th_log_count:
                rec.th_success_ratio = round((rec.th_total_success * 100.0) / rec.th_log_count, 2)
                rec.th_fail_ratio = round((rec.th_total_fail * 100.0) / rec.th_log_count, 2)
            else:
                rec.th_success_ratio = 0.0
                rec.th_fail_ratio = 0.0


    @api.constrains('th_batch_size')
    def _check_batch_size(self):
        """Batch size phải nằm trong khoảng hợp lý."""
        for rec in self:
            if rec.th_batch_size < 1 or rec.th_batch_size > 2000:
                raise ValidationError(_(
                    'Kích thước batch phải từ 1 đến 2000 bản ghi.'
                ))

    @api.constrains('th_domain_filter')
    def _check_domain_filter(self):
        """Kiểm tra domain filter hợp lệ."""
        for rec in self:
            if rec.th_domain_filter:
                try:
                    domain = safe_eval(rec.th_domain_filter)
                    if not isinstance(domain, list):
                        raise ValueError('Domain phải là một list')
                except Exception as e:
                    raise ValidationError(_(
                        'Bộ lọc Domain không hợp lệ: %s\n'
                        'Ví dụ hợp lệ: [(\'active\', \'=\', True)]'
                    ) % str(e))

    @api.constrains('th_start_offset')
    def _check_start_offset(self):
        """Kiểm tra vị trí bắt đầu hợp lệ."""
        for rec in self:
            if rec.th_start_offset < 0:
                raise ValidationError(_(
                    'Vị trí bắt đầu (offset) không được nhỏ hơn 0.'
                ))


    def action_activate(self):
        """Chuyển trạng thái sang Hoạt động sau khi kiểm tra cấu hình."""
        for rec in self:
            if rec.th_state != 'draft':
                raise ValidationError(_('Chỉ có thể kích hoạt từ trạng thái Nháp.'))
            if not rec.th_field_map_ids:
                raise ValidationError(_(
                    'Cấu hình mapping "%s" chưa có ánh xạ trường nào. '
                    'Vui lòng thêm ít nhất một trường trước khi kích hoạt.'
                ) % rec.name)
            rec.write({'th_state': 'active'})

    def action_draft(self):
        """Chuyển về trạng thái Nháp."""
        for rec in self:
            if rec.th_state not in ('active', 'archived'):
                raise ValidationError(_('Không thể chuyển về Nháp từ trạng thái hiện tại.'))
            rec.write({'th_state': 'draft'})

    def action_archive_mapping(self):
        """Lưu trữ cấu hình (dừng sử dụng nhưng giữ lại lịch sử)."""
        for rec in self:
            rec.write({'th_state': 'archived'})


    def action_run_conversion(self):
        """
        Khởi động chuyển đổi bằng queue_job để chạy ngầm.
        Mapping phải ở trạng thái 'active'.
        """
        self.ensure_one()
        if self.th_state != 'active':
            raise ValidationError(_(
                'Chỉ có thể chạy chuyển đổi khi cấu hình ở trạng thái "Hoạt động".'
            ))
        if not self.th_field_map_ids:
            raise ValidationError(_('Chưa có ánh xạ trường nào được cấu hình.'))

        _logger.info(
            '[ThConverterMapping] Đẩy job chuyển đổi mapping "%s" | dry_run=False',
            self.name
        )

        # Đẩy vào queue job để chạy ngầm, không block UI
        self.with_delay(
            description=f'Chuyển đổi dữ liệu: {self.name}',
            priority=10,
        ).th_run_batch(mapping_id=self.id, offset=self.th_start_offset, processed_count=0, dry_run=False)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _(
                    'Đã đưa vào hàng đợi xử lý. Vui lòng kiểm tra log sau khi hoàn tất.'
                ),
                'type': 'info',
                'sticky': False,
            },
        }

    def action_dry_run(self):
        """
        Chạy chuyển đổi ở chế độ Dry Run (mô phỏng, không ghi thật).
        Tạm thời bật is_dry_run, sau khi chạy xong sẽ tắt lại.
        """
        self.ensure_one()
        # Tạm bật dry_run bất kể cấu hình hiện tại
        _logger.info('[ThConverterMapping] Chạy Dry Run cho mapping "%s"', self.name)

        # Chạy đồng bộ để admin thấy kết quả ngay (không qua queue_job)
        self.th_run_batch(mapping_id=self.id, offset=self.th_start_offset, processed_count=0, dry_run=True)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Dry Run hoàn tất. Kiểm tra Log để xem kết quả dự kiến.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_view_relations(self):
        """Mở danh sách quan hệ ID liên quan đến cấu hình này."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Quan hệ ID - %s') % self.name,
            'res_model': 'th.converter.relation',
            'view_mode': 'tree,form',
            'domain': [('mapping_id', '=', self.id)],
            'context': {'default_mapping_id': self.id},
        }

    def action_view_logs(self):
        """Mở danh sách log liên quan đến mapping này."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nhật ký - %s') % self.name,
            'res_model': 'th.converter.log',
            'view_mode': 'tree,form',
            'domain': [('mapping_id', '=', self.id)],
            'context': {'default_mapping_id': self.id},
        }
        
    def action_th_view_logs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nhật ký - %s') % self.name,
            'res_model': 'th.converter.log',
            'view_mode': 'tree,form',
            'domain': [('mapping_id', '=', self.id)],
            'context': {'default_mapping_id': self.id},
        }
        
    def action_th_view_success_logs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nhật ký thành công - %s') % self.name,
            'res_model': 'th.converter.log',
            'view_mode': 'tree,form',
            'domain': [('mapping_id', '=', self.id), ('th_status', '=', 'success')],
            'context': {'default_mapping_id': self.id},
        }
        
    def action_th_view_fail_logs(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nhật ký thất bại - %s') % self.name,
            'res_model': 'th.converter.log',
            'view_mode': 'tree,form',
            'domain': [('mapping_id', '=', self.id), ('th_status', '=', 'fail')],
            'context': {'default_mapping_id': self.id},
        }

    def action_open_field_map_wizard(self):
        """Mở popup chọn nhiều trường để tạo mapping theo tên."""
        self.ensure_one()
        if not self.th_source_model_id or not self.th_target_model_id:
            raise ValidationError(_(
                'Vui lòng chọn Model nguồn và Model đích trước khi thêm nhiều trường.'
            ))

        return {
            'type': 'ir.actions.act_window',
            'name': _('Thêm nhiều trường'),
            'res_model': 'th.converter.field_map_wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_mapping_id': self.id,
                'show_field_name_with_label': True,
            },
        }

    def action_clear_logs(self):
        """Xóa toàn bộ log của mapping này (để dọn dẹp sau khi kiểm tra)."""
        self.ensure_one()
        logs = self.env['th.converter.log'].search([('mapping_id', '=', self.id)])
        count = len(logs)
        logs.unlink()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Đã xóa %s bản ghi log.') % count,
                'type': 'success',
                'sticky': False,
            },
        }


    @api.onchange('th_source_model_id')
    def _onchange_source_model(self):
        """Xóa toàn bộ field map khi đổi model nguồn để tránh domain sai."""
        if self.th_field_map_ids:
            self.th_field_map_ids = [(5, 0, 0)]

    @api.onchange('th_target_model_id')
    def _onchange_target_model(self):
        """Xóa toàn bộ field map khi đổi model đích."""
        if self.th_field_map_ids:
            self.th_field_map_ids = [(5, 0, 0)]

    def action_export_excel(self):
        """
        Khởi tạo wizard và xuất Excel cấu hình của cấu hình Mapping này.
        """
        self.ensure_one()
        wizard = self.env['th.data.converter.export.wizard'].create({})
        return wizard.with_context(active_model=self._name, active_id=self.id).action_export_excel()


