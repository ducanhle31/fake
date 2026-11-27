# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThConverterFieldMapWizard(models.TransientModel):
    _name = 'th.converter.field_map_wizard'
    _description = 'Wizard chọn nhiều trường để tạo mapping'

    mapping_id = fields.Many2one(
        comodel_name='th.converter.mapping',
        string='Cấu hình Mapping',
        required=True,
        ondelete='cascade',
    )
    th_source_model_id = fields.Many2one(
        related='mapping_id.th_source_model_id',
        string='Model nguồn',
        readonly=True,
    )
    th_target_model_id = fields.Many2one(
        related='mapping_id.th_target_model_id',
        string='Model đích',
        readonly=True,
    )
    line_ids = fields.One2many(
        comodel_name='th.converter.field_map_wizard.line',
        inverse_name='wizard_id',
        string='Danh sách các trường',
    )

    @api.model
    def default_get(self, fields_list):
        """Tự động quét và bắt cặp các trường nguồn - đích khi mở wizard."""
        res = super(ThConverterFieldMapWizard, self).default_get(fields_list)
        mapping_id = self.env.context.get('default_mapping_id') or res.get('mapping_id')
        if not mapping_id:
            return res

        mapping = self.env['th.converter.mapping'].browse(mapping_id)
        if not mapping.exists():
            return res

        ignored_fields = [
            'id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update',
            'message_follower_ids', 'message_ids', 'message_partner_ids', 'message_main_attachment_id',
            'message_has_error', 'message_has_error_counter', 'message_needaction', 'message_needaction_counter',
            'message_unread', 'message_unread_counter', 'message_attachment_count',
            'activity_ids', 'activity_state', 'activity_user_id', 'activity_type_id', 'activity_type_icon',
            'activity_summary', 'activity_date_deadline', 'activity_exception_decoration', 'activity_exception_icon',
            'website_message_ids'
        ]
        mapped_target_field_ids = mapping.th_field_map_ids.mapped('th_target_field_id').ids
        target_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', mapping.th_target_model_id.id),
            ('name', 'not in', ignored_fields),
            ('id', 'not in', mapped_target_field_ids)
        ])

        # Lấy danh sách các trường nguồn
        source_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', mapping.th_source_model_id.id),
            ('name', 'not in', ignored_fields)
        ])

        source_by_name = {f.name: f.id for f in source_fields}
        source_by_label = {
            (f.field_description or '').strip().lower(): f.id 
            for f in source_fields 
            if f.field_description
        }

        line_values = []
        for tgt_f in target_fields:
            # Tìm trường nguồn tương ứng theo tên hoặc nhãn hiển thị
            src_field_id = source_by_name.get(tgt_f.name)
            if not src_field_id:
                if tgt_f.name.startswith('th_'):
                    src_field_id = source_by_name.get(tgt_f.name[3:])
                else:
                    src_field_id = source_by_name.get(f"th_{tgt_f.name}")

            if not src_field_id and tgt_f.field_description:
                src_field_id = source_by_label.get((tgt_f.field_description or '').strip().lower())

            line_values.append((0, 0, {
                'th_target_field_id': tgt_f.id,
                'th_source_field_id': src_field_id or False,
            }))

        res['line_ids'] = line_values
        return res

    def action_auto_map(self):
        """Bấm nút tự động dò tìm và bắt cặp lại toàn bộ các trường."""
        self.ensure_one()
        # Xóa các dòng bắt cặp tạm thời hiện tại
        self.line_ids.unlink()

        mapping = self.mapping_id
        ignored_fields = [
            'id', 'create_date', 'create_uid', 'write_date', 'write_uid', '__last_update',
            'message_follower_ids', 'message_ids', 'message_partner_ids', 'message_main_attachment_id',
            'message_has_error', 'message_has_error_counter', 'message_needaction', 'message_needaction_counter',
            'message_unread', 'message_unread_counter', 'message_attachment_count',
            'activity_ids', 'activity_state', 'activity_user_id', 'activity_type_id', 'activity_type_icon',
            'activity_summary', 'activity_date_deadline', 'activity_exception_decoration', 'activity_exception_icon',
            'website_message_ids'
        ]
        # Loại bỏ các trường đích đã được ánh xạ trước đó để tránh nhầm lẫn
        mapped_target_field_ids = mapping.th_field_map_ids.mapped('th_target_field_id').ids
        target_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', mapping.th_target_model_id.id),
            ('name', 'not in', ignored_fields),
            ('id', 'not in', mapped_target_field_ids)
        ])
        source_fields = self.env['ir.model.fields'].search([
            ('model_id', '=', mapping.th_source_model_id.id),
            ('name', 'not in', ignored_fields)
        ])

        source_by_name = {f.name: f.id for f in source_fields}
        source_by_label = {
            (f.field_description or '').strip().lower(): f.id 
            for f in source_fields 
            if f.field_description
        }

        line_values = []
        for tgt_f in target_fields:
            src_field_id = source_by_name.get(tgt_f.name)
            if not src_field_id:
                if tgt_f.name.startswith('th_'):
                    src_field_id = source_by_name.get(tgt_f.name[3:])
                else:
                    src_field_id = source_by_name.get(f"th_{tgt_f.name}")

            if not src_field_id and tgt_f.field_description:
                src_field_id = source_by_label.get((tgt_f.field_description or '').strip().lower())

            line_values.append((0, 0, {
                'th_target_field_id': tgt_f.id,
                'th_source_field_id': src_field_id or False,
            }))

        self.write({'line_ids': line_values})

        # Mở lại chính popup wizard này để cập nhật UI
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': dict(self.env.context, show_field_name_with_label=True),
        }

    def action_remove_unmatched(self):
        """Xóa tất cả các dòng tạm thời không tự bắt cặp được trường nguồn."""
        self.ensure_one()
        unmatched_lines = self.line_ids.filtered(lambda l: not l.th_source_field_id)
        if unmatched_lines:
            unmatched_lines.unlink()

        # Mở lại chính popup wizard này để cập nhật UI
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
            'context': dict(self.env.context, show_field_name_with_label=True),
        }

    def action_apply(self):
        """Lưu toàn bộ các dòng bắt cặp tạm thời thành cấu hình ánh xạ trường thật."""
        self.ensure_one()
        if not self.mapping_id.th_source_model_id or not self.mapping_id.th_target_model_id:
            raise ValidationError(_(
                'Vui lòng chọn Model nguồn và Model đích trước khi thêm nhiều trường.'
            ))
        if self.mapping_id.th_state == 'archived':
            raise ValidationError(_('Không thể thêm mapping khi cấu hình đang ở trạng thái Lưu trữ.'))

        valid_lines = self.line_ids.filtered(lambda l: l.th_target_field_id and l.th_source_field_id)
        if not valid_lines:
            raise ValidationError(_('Vui lòng chọn ít nhất một cặp trường nguồn - đích để áp dụng.'))

        existing_target_ids = set(self.mapping_id.th_field_map_ids.mapped('th_target_field_id').ids)
        sequence = max(self.mapping_id.th_field_map_ids.mapped('sequence') or [0])
        created = 0
        skipped_exist = 0

        for line in valid_lines:
            if line.th_target_field_id.id in existing_target_ids:
                skipped_exist += 1
                continue

            sequence += 10
            self.env['th.converter.field_map'].create({
                'mapping_id': self.mapping_id.id,
                'sequence': sequence,
                'th_source_field_id': line.th_source_field_id.id,
                'th_target_field_id': line.th_target_field_id.id,
            })
            created += 1

        message = _(
            'Đã tạo thành công %s dòng ánh xạ trường. Bỏ qua %s trường đích đã tồn tại.'
        ) % (created, skipped_exist)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': message,
                'type': 'success' if created else 'warning',
                'sticky': False,
            },
        }


class ThConverterFieldMapWizardLine(models.TransientModel):
    _name = 'th.converter.field_map_wizard.line'
    _description = 'Dòng tạm thời để chọn trường map'

    wizard_id = fields.Many2one(
        comodel_name='th.converter.field_map_wizard',
        string='Wizard',
        required=True,
        ondelete='cascade',
    )
    th_target_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường đích',
        context="{'show_field_name_with_label': True}",
        ondelete='cascade',
    )
    th_target_field_type = fields.Char(
        string='Kiểu đích',
        compute='_compute_field_types',
        readonly=True,
    )
    th_source_field_id = fields.Many2one(
        comodel_name='ir.model.fields',
        string='Trường nguồn',
        context="{'show_field_name_with_label': True}",
        ondelete='set null',
    )
    th_source_field_type = fields.Char(
        string='Kiểu nguồn',
        compute='_compute_field_types',
        readonly=True,
    )

    @api.depends('th_target_field_id', 'th_source_field_id')
    def _compute_field_types(self):
        """Hiển thị kiểu dữ liệu của trường nguồn và đích dạng chuỗi."""
        for rec in self:
            rec.th_target_field_type = rec.th_target_field_id.ttype or ''
            rec.th_source_field_type = rec.th_source_field_id.ttype or ''
