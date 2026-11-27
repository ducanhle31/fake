# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class ThDataConverter(models.Model):
    _name = 'th.data.converter'
    _description = 'Bộ chuyển đổi dữ liệu tuần tự'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(
        string='Tên bộ chuyển đổi',
        required=True,
        tracking=True,
    )
    th_state = fields.Selection(
        selection=[
            ('draft', 'Nháp'),
            ('running', 'Đang chạy'),
            ('done', 'Hoàn thành'),
            ('cancel', 'Đã hủy'),
        ],
        string='Trạng thái',
        default='draft',
        tracking=True,
        readonly=True,
    )
    converter_line_ids = fields.One2many(
        comodel_name='th.data.converter.line',
        inverse_name='converter_id',
        string='Chi tiết cấu hình chuyển đổi',
        copy=True,
    )
    th_current_line_id = fields.Many2one(
        comodel_name='th.data.converter.line',
        string='Dòng hiện tại đang chạy',
        readonly=True,
    )
    th_description = fields.Text(
        string='Mô tả',
    )
    th_last_run_date = fields.Datetime(
        string='Lần chạy cuối',
        readonly=True,
        tracking=True,
    )

    def action_run_converter(self):
        """
        Bắt đầu tiến trình chạy tuần tự các mapping cấu hình trong cụm.
        """
        self.ensure_one()
        if self.th_state == 'running':
            raise ValidationError(_('Bộ chuyển đổi này đang trong tiến trình chạy.'))

        if not self.converter_line_ids:
            raise ValidationError(_('Vui lòng thêm ít nhất một cấu hình chuyển đổi.'))

        # Đặt trạng thái của tất cả các dòng về nháp
        self.converter_line_ids.write({'th_state': 'draft'})

        # Sắp xếp các dòng theo sequence và id để tìm dòng đầu tiên
        sorted_lines = self.converter_line_ids.sorted(key=lambda l: (l.sequence, l.id))
        first_line = sorted_lines[0]

        # Cập nhật trạng thái của Bộ chuyển đổi và dòng đầu tiên
        self.write({
            'th_state': 'running',
            'th_current_line_id': first_line.id,
        })
        first_line.write({'th_state': 'running'})

        mapping = first_line.mapping_id
        _logger.info(
            '[ThDataConverter] Bắt đầu chạy Bộ chuyển đổi "%s". Kích hoạt dòng đầu tiên: %s (mapping: %s)',
            self.name, first_line.id, mapping.name
        )

        mapping.sudo().with_delay(
            description=f'Chuyển đổi dữ liệu: {mapping.name} (Bộ chuyển đổi: {self.name})',
            priority=10,
        ).th_run_batch(
            mapping_id=mapping.id,
            offset=mapping.th_start_offset,
            processed_count=0,
            dry_run=False,
            converter_run_id=self.id
        )

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Bộ chuyển đổi đã được đưa vào hàng đợi xử lý tuần tự.'),
                'type': 'info',
                'sticky': False,
            },
        }

    def action_cancel(self):
        """
        Hủy tiến trình chạy của Bộ chuyển đổi.
        """
        for rec in self:
            if rec.th_state == 'running':
                # Chuyển trạng thái các dòng đang chạy hoặc nháp về nháp
                rec.converter_line_ids.filtered(lambda l: l.th_state in ('draft', 'running')).write({'th_state': 'draft'})
                rec.write({
                    'th_state': 'cancel',
                    'th_current_line_id': False,
                })
                _logger.info('[ThDataConverter] Đã hủy tiến trình chạy của Bộ chuyển đổi "%s".', rec.name)
        return True

    def action_draft(self):
        """
        Chuyển Bộ chuyển đổi về trạng thái Nháp để có thể cấu hình lại hoặc chạy lại.
        """
        for rec in self:
            if rec.th_state in ('done', 'cancel'):
                rec.converter_line_ids.write({'th_state': 'draft'})
                rec.write({
                    'th_state': 'draft',
                    'th_current_line_id': False,
                })
        return True

    def action_export_excel(self):
        """
        Khởi tạo wizard và xuất Excel cấu hình của toàn bộ Bộ chuyển đổi.
        """
        self.ensure_one()
        wizard = self.env['th.data.converter.export.wizard'].create({})
        return wizard.with_context(active_model=self._name, active_id=self.id).action_export_excel()





class ThDataConverterLine(models.Model):
    _name = 'th.data.converter.line'
    _description = 'Chi tiết dòng cấu hình của Bộ chuyển đổi'
    _order = 'sequence, id'

    converter_id = fields.Many2one(
        comodel_name='th.data.converter',
        string='Bộ chuyển đổi',
        ondelete='cascade',
        required=True,
    )
    mapping_id = fields.Many2one(
        comodel_name='th.converter.mapping',
        string='Cấu hình chuyển đổi (Mapping)',
        required=True,
        ondelete='cascade',
    )
    sequence = fields.Integer(
        string='Thứ tự',
        default=10,
    )
    th_state = fields.Selection(
        selection=[
            ('draft', 'Nháp'),
            ('running', 'Đang chạy'),
            ('done', 'Hoàn thành'),
            ('fail', 'Thất bại'),
        ],
        string='Trạng thái',
        default='draft',
        readonly=True,
    )

    # Hiển thị thông tin tên model nguồn và đích của mapping cho dễ nhìn trên giao diện
    th_source_model_id = fields.Many2one(
        comodel_name='ir.model',
        related='mapping_id.th_source_model_id',
        string='Model nguồn',
        readonly=True,
    )
    th_target_model_id = fields.Many2one(
        comodel_name='ir.model',
        related='mapping_id.th_target_model_id',
        string='Model đích',
        readonly=True,
    )
