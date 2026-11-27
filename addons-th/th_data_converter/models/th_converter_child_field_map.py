# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ThConverterChildFieldMap(models.Model):
    _name = 'th.converter.child_field_map'
    _description = 'Ánh xạ trường con (One2many/Many2many)'
    _order = 'sequence asc, id asc'

    parent_field_map_id = fields.Many2one(
        comodel_name='th.converter.field_map',
        string='Field Map cha',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(
        string='Thứ tự',
        default=10,
    )
    th_source_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường nguồn con',
        context="{'show_field_name_with_label': True}",
        ondelete='set null',
        help='Trường dữ liệu ở model con nguồn cần lấy giá trị.',
    )
    th_target_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường đích con',
        required=True,
        context="{'show_field_name_with_label': True}",
        ondelete='cascade',
        help='Trường ở model con đích sẽ nhận giá trị.',
    )
    th_default_value = fields.Char(
        string='Giá trị mặc định',
        help='Sử dụng giá trị này nếu trường nguồn con rỗng hoặc không có.',
    )
    th_m2o_match_field = fields.Char(
        string='Trường tìm kiếm m2o',
        help=(
            'Dùng cho trường Many2one con: tên trường ở comodel để tìm kiếm bản ghi. '
            'Ví dụ: "email", "ref", "code". Để trống sẽ dùng ID trực tiếp.'
        ),
    )
    th_is_required = fields.Boolean(
        string='Bắt buộc',
        default=False,
        help='Nếu True, bản ghi con sẽ bị đánh fail nếu không có giá trị sau khi transform.',
    )

    # Computed fields hiển thị kiểu trường
    th_source_field_type = fields.Char(
        string='Kiểu nguồn',
        compute='_compute_field_types',
    )
    th_target_field_type = fields.Char(
        string='Kiểu đích',
        compute='_compute_field_types',
    )

    # Related fields lấy comodel từ parent để phục vụ domain trên view
    th_source_comodel_id = fields.Many2one(
        related='parent_field_map_id.th_source_comodel_id',
        string='Model nguồn con',
        readonly=True,
    )
    th_target_comodel_id = fields.Many2one(
        related='parent_field_map_id.th_target_comodel_id',
        string='Model đích con',
        readonly=True,
    )

    @api.depends('th_source_field_id', 'th_target_field_id')
    def _compute_field_types(self):
        """Hiển thị kiểu dữ liệu của trường nguồn và đích để dễ cấu hình."""
        for rec in self:
            rec.th_source_field_type = rec.th_source_field_id.ttype or ''
            rec.th_target_field_type = rec.th_target_field_id.ttype or ''

    @api.onchange('th_target_field_id')
    def _onchange_target_field(self):
        """Tự động gợi ý trường nguồn con khi chọn trường đích con."""
        IrModelFields = self.env['ir.model.fields']
        for rec in self:
            # Xóa trường tìm kiếm m2o nếu trường đích không phải Many2one
            if rec.th_target_field_id and rec.th_target_field_id.ttype != 'many2one':
                rec.th_m2o_match_field = False

            if (not rec.th_target_field_id
                    or rec.th_source_field_id
                    or not rec.parent_field_map_id
                    or not rec.th_source_comodel_id):
                continue

            # Ưu tiên map theo tên kỹ thuật
            source_field = IrModelFields.search([
                ('model_id', '=', rec.th_source_comodel_id.id),
                ('name', '=', rec.th_target_field_id.name),
            ], limit=1)
            # Thử theo nhãn nếu không có
            if not source_field and rec.th_target_field_id.field_description:
                source_field = IrModelFields.search([
                    ('model_id', '=', rec.th_source_comodel_id.id),
                    ('field_description', '=', rec.th_target_field_id.field_description),
                ], limit=1)

            if source_field:
                rec.th_source_field_id = source_field.id
