# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThConverterFieldMap(models.Model):
    _name = 'th.converter.field_map'
    _description = 'Chi tiết ánh xạ trường (Field Mapping)'
    _order = 'sequence asc, id asc'

    mapping_id = fields.Many2one(
        comodel_name='th.converter.mapping',
        string='Cấu hình Mapping',
        required=True,
        ondelete='cascade',
        index=True,
    )
    sequence = fields.Integer(
        string='Thứ tự xử lý',
        default=10,
        help='Trường có sequence nhỏ hơn sẽ được xử lý trước.',
    )

    th_source_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường nguồn',
        domain="[('model_id', '=', parent.th_source_model_id), ('name', 'not in', ['id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update'])]",
        context="{'show_field_name_with_label': True}",
        ondelete='set null',
        help='Trường dữ liệu ở model nguồn cần lấy giá trị.',
    )

    th_target_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường đích',
        required=True,
        domain="[('model_id', '=', parent.th_target_model_id), ('name', 'not in', ['id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update'])]",
        context="{'show_field_name_with_label': True}",
        ondelete='cascade',
        help='Trường ở model đích sẽ nhận giá trị.',
    )

    th_default_value = fields.Char(
        string='Giá trị mặc định',
        help='Sử dụng giá trị này nếu trường nguồn rỗng hoặc không có.',
    )

    th_m2o_match_field = fields.Char(
        string='Trường tìm kiếm m2o',
        help=(
            'Dùng cho trường Many2one: tên trường ở comodel để tìm kiếm bản ghi. '
            'Ví dụ: "email", "ref", "code". Để trống sẽ dùng ID trực tiếp.'
        ),
    )

    th_is_required = fields.Boolean(
        string='Bắt buộc',
        default=False,
        help='Nếu True, bản ghi sẽ bị đánh fail nếu không có giá trị sau khi transform.',
    )

    th_notes = fields.Text(
        string='Ghi chú',
    )

    th_source_field_type = fields.Char(
        string='Kiểu trường nguồn',
        compute='_compute_field_types',
    )
    th_target_field_type = fields.Char(
        string='Kiểu trường đích',
        compute='_compute_field_types',
    )


    th_child_field_map_ids = fields.One2many(
        comodel_name='th.converter.child_field_map',
        inverse_name='parent_field_map_id',
        string='Ánh xạ trường con',
        help='Cấu hình ánh xạ trường cho bản ghi con (one2many/many2many). '
             'Thay thế việc phải tạo mapping riêng cho model con.',
    )

    th_source_comodel_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model nguồn con',
        compute='_compute_comodel_ids',
        store=True,
        help='Model con nguồn — lấy tự động từ trường nguồn kiểu one2many/many2many.',
    )
    th_target_comodel_id = fields.Many2one(
        comodel_name='ir.model',
        string='Model đích con',
        compute='_compute_comodel_ids',
        store=True,
        help='Model con đích — lấy tự động từ trường đích kiểu one2many/many2many.',
    )

    th_o2m_delete_orphans = fields.Boolean(
        string='Xóa con dư thừa',
        default=True,
        help='Nếu bật, các bản ghi con ở đích không còn tồn tại ở nguồn sẽ bị xóa khi đồng bộ.',
    )

    th_m2m_mode = fields.Selection(
        selection=[
            ('direct', 'Trực tiếp (dùng ID nguồn)'),
            ('relation', 'Tra bảng quan hệ (Relation)'),
            ('match_field', 'Tìm theo trường khớp'),
        ],
        string='Chế độ M2M',
        default='direct',
        help='Cách tìm ID đích cho trường Many2many:\n'
             '- Trực tiếp: Dùng IDs nguồn làm IDs đích (khi cùng DB)\n'
             '- Tra bảng quan hệ: Tìm ID đích qua bảng th.converter.relation\n'
             '- Tìm theo trường khớp: Dùng trường tìm kiếm m2o để tìm từng bản ghi',
    )

    th_child_field_count = fields.Integer(
        string='Số trường con',
        compute='_compute_child_field_count',
    )

    @api.depends('th_child_field_map_ids')
    def _compute_child_field_count(self):
        """Đếm số trường con đã cấu hình inline."""
        for rec in self:
            rec.th_child_field_count = len(rec.th_child_field_map_ids)

    @api.depends('th_source_field_id', 'th_target_field_id')
    def _compute_comodel_ids(self):
        """Tự động xác định model con nguồn và đích từ relation của trường one2many/many2many."""
        IrModel = self.env['ir.model']
        for rec in self:
            source_comodel = False
            target_comodel = False
            # Lấy comodel nguồn từ relation của trường nguồn
            if rec.th_source_field_id and rec.th_source_field_id.relation:
                source_comodel = IrModel.search([
                    ('model', '=', rec.th_source_field_id.relation)
                ], limit=1)
            # Lấy comodel đích từ relation của trường đích
            if rec.th_target_field_id and rec.th_target_field_id.relation:
                target_comodel = IrModel.search([
                    ('model', '=', rec.th_target_field_id.relation)
                ], limit=1)
            rec.th_source_comodel_id = source_comodel.id if source_comodel else False
            rec.th_target_comodel_id = target_comodel.id if target_comodel else False

    @api.depends('th_source_field_id', 'th_target_field_id')
    def _compute_field_types(self):
        """Hiển thị kiểu dữ liệu của trường nguồn và đích để admin dễ cấu hình."""
        for rec in self:
            rec.th_source_field_type = rec.th_source_field_id.ttype or ''
            rec.th_target_field_type = rec.th_target_field_id.ttype or ''

    @api.constrains('th_target_field_id', 'mapping_id')
    def _check_unique_target_field(self):
        """Một trường đích chỉ được ánh xạ một lần trong cùng một mapping."""
        for rec in self:
            duplicate = self.search([
                ('mapping_id', '=', rec.mapping_id.id),
                ('th_target_field_id', '=', rec.th_target_field_id.id),
                ('id', '!=', rec.id),
            ], limit=1)
            if duplicate:
                raise ValidationError(_(
                    'Trường đích "%s" đã được ánh xạ trong cấu hình này. '
                    'Mỗi trường đích chỉ được ánh xạ một lần.'
                ) % rec.th_target_field_id.field_description)

    @api.onchange('mapping_id')
    def _onchange_mapping_id(self):
        """Reset trường khi thay đổi mapping để tránh domain không hợp lệ."""
        self.th_source_field_id = False
        self.th_target_field_id = False

    @api.onchange('th_target_field_id')
    def _onchange_target_field(self):
        """Tự động gợi ý trường nguồn theo tên/nhãn khi chọn trường đích."""
        IrModelFields = self.env['ir.model.fields']
        for rec in self:
            if rec.th_target_field_id and rec.th_target_field_id.ttype != 'many2one':
                rec.th_m2o_match_field = False

            if (not rec.th_target_field_id
                    or rec.th_source_field_id
                    or not rec.mapping_id
                    or not rec.mapping_id.th_source_model_id):
                continue

            source_field = IrModelFields.search([
                ('model_id', '=', rec.mapping_id.th_source_model_id.id),
                ('name', '=', rec.th_target_field_id.name),
            ], limit=1)
            if not source_field and rec.th_target_field_id.field_description:
                source_field = IrModelFields.search([
                    ('model_id', '=', rec.mapping_id.th_source_model_id.id),
                    ('field_description', '=', rec.th_target_field_id.field_description),
                ], limit=1)

            if source_field:
                rec.th_source_field_id = source_field.id

    def action_open_child_field_map(self):
        """Mở popup form view để cấu hình ánh xạ trường con inline."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cấu hình trường con: %s') % (
                self.th_target_field_id.field_description or self.th_target_field_id.name
            ),
            'res_model': 'th.converter.field_map',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('th_data_converter.th_converter_field_map_child_form').id,
            'target': 'new',
            'context': {
                'show_field_name_with_label': True,
                'form_view_initial_mode': 'edit',
            },
        }

    def action_auto_map_child_fields(self):
        """
        Tự động quét và bắt cặp trường con theo tên kỹ thuật / nhãn.
        Tương tự wizard chọn nhiều trường nhưng cho child field map.
        """
        self.ensure_one()
        if not self.th_source_comodel_id or not self.th_target_comodel_id:
            raise ValidationError(_(
                'Chưa xác định được model con nguồn và đích. '
                'Vui lòng chọn trường nguồn và trường đích kiểu one2many/many2many trước.'
            ))

        # Xóa cấu hình con cũ
        self.th_child_field_map_ids.unlink()

        ignored_fields = [
            'id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update',
            'message_follower_ids', 'message_ids', 'message_partner_ids', 'message_main_attachment_id',
            'message_has_error', 'message_has_error_counter', 'message_needaction', 'message_needaction_counter',
            'message_unread', 'message_unread_counter', 'message_attachment_count',
            'activity_ids', 'activity_state', 'activity_user_id', 'activity_type_id', 'activity_type_icon',
            'activity_summary', 'activity_date_deadline', 'activity_exception_decoration', 'activity_exception_icon',
            'website_message_ids',
        ]

        # Lấy trường đích con
        target_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', self.th_target_comodel_id.id),
            ('name', 'not in', ignored_fields),
        ])
        # Lấy trường nguồn con
        source_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', self.th_source_comodel_id.id),
            ('name', 'not in', ignored_fields),
        ])

        source_by_name = {f.name: f.id for f in source_fields}
        source_by_label = {
            (f.field_description or '').strip().lower(): f.id
            for f in source_fields
            if f.field_description
        }

        # Nếu trường đích là one2many, loại bỏ trường relation_field (M2O ngược về cha)
        # vì nó sẽ được engine tự gán
        skip_target_fields = set()
        if self.th_target_field_id and self.th_target_field_id.ttype == 'one2many':
            relation_field = self.th_target_field_id.relation_field
            if relation_field:
                skip_target_fields.add(relation_field)

        line_values = []
        seq = 0
        for tgt_f in target_fields:
            if tgt_f.name in skip_target_fields:
                continue
            # Tìm trường nguồn tương ứng
            src_field_id = source_by_name.get(tgt_f.name)
            if not src_field_id:
                if tgt_f.name.startswith('th_'):
                    src_field_id = source_by_name.get(tgt_f.name[3:])
                else:
                    src_field_id = source_by_name.get(f"th_{tgt_f.name}")
            if not src_field_id and tgt_f.field_description:
                src_field_id = source_by_label.get(
                    (tgt_f.field_description or '').strip().lower()
                )
            seq += 10
            line_values.append((0, 0, {
                'sequence': seq,
                'th_target_field_id': tgt_f.id,
                'th_source_field_id': src_field_id or False,
            }))

        self.write({'th_child_field_map_ids': line_values})

        return self.action_open_child_field_map()

    def action_remove_unmatched_child_fields(self):
        """Xóa các dòng trường con chưa được ghép trường nguồn."""
        self.ensure_one()
        unmatched = self.th_child_field_map_ids.filtered(lambda l: not l.th_source_field_id)
        if unmatched:
            unmatched.unlink()
        return self.action_open_child_field_map()

