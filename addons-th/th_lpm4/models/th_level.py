# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ThLpm4Level(models.Model):
    _name = 'th.lpm4.level'
    _description = 'Cấu hình Level LPM4'
    _rec_name = 'th_name'
    _order = 'th_sequence, id'

    th_code = fields.Char(string='Mã nội bộ', required=True, copy=False)
    th_name = fields.Char(string='Tên Level', required=True)
    th_description = fields.Char(string='Ý nghĩa / Diễn giải')
    th_program_type = fields.Selection([
        ('long', 'Hợp đồng Dài hạn'),
        ('short', 'Hợp đồng Ngắn hạn'),
        ('payment_long', 'Thanh toán Dài hạn'),
    ], string='Phân loại', required=True)
    th_sequence = fields.Integer(string='Thứ tự', default=10)
    th_is_system_data = fields.Boolean(string='Dữ liệu hệ thống', default=False)
    th_is_clickable = fields.Boolean(
        string='Cho phép chuyển trực tiếp',
        default=True,
        help='Nếu bật, cho phép người dùng click trực tiếp trên thanh statusbar. Nếu tắt, việc chuyển Level phải dựa vào Trạng thái Level hoặc hành động hệ thống.'
    )
    th_default_state_id = fields.Many2one(
        'th.lpm4.level.state',
        string='Trạng thái mặc định',
        domain="[('th_level_id', '=', id)]",
        help='Trạng thái mặc định khi hợp đồng chuyển sang Level này.'
    )
    th_state_ids = fields.One2many(
        'th.lpm4.level.state',
        'th_level_id',
        string='Danh sách Trạng thái'
    )
    th_state_count = fields.Integer(
        string='Số trạng thái',
        compute='_compute_state_count',
        store=False
    )

    @api.depends('th_state_ids')
    def _compute_state_count(self):
        for rec in self:
            rec.th_state_count = len(rec.th_state_ids)

    def name_get(self):
        result = []
        show_type = self.env.context.get('show_level_type', False)
        show_desc = self.env.context.get('show_level_desc', False)
        for rec in self:
            name = rec.th_name
            if show_desc and rec.th_description:
                name = f"{name}: {rec.th_description}"
            if show_type:
                type_dict = dict(self._fields['th_program_type'].selection)
                type_name = type_dict.get(rec.th_program_type, '')
                name = f"{name} ({type_name})" if type_name else name
            result.append((rec.id, name))
        return result

    def write(self, vals):
        if not self.env.context.get('install_mode') and not self.env.context.get('allow_system_data_update') and not self.env.su:
            for rec in self:
                if rec.th_is_system_data:
                    # Cho phép cập nhật trạng thái, cấu hình chuyển tiếp và mô tả trên dữ liệu hệ thống
                    allowed_keys = {'th_name', 'th_description', 'th_sequence', 'th_is_clickable', 'th_default_state_id', 'th_state_ids'}
                    if not set(vals.keys()).issubset(allowed_keys):
                        raise ValidationError(_("Bạn không thể sửa thông tin cốt lõi (Mã, Phân loại) của dữ liệu mẫu hệ thống!"))
        return super(ThLpm4Level, self).write(vals)

    def unlink(self):
        if not self.env.context.get('install_mode') and not self.env.context.get('allow_system_data_update') and not self.env.su:
            for rec in self:
                if rec.th_is_system_data:
                    raise ValidationError(_("Bạn không thể xóa dữ liệu mẫu của hệ thống!"))
        return super(ThLpm4Level, self).unlink()


class ThLpm4LevelState(models.Model):
    _name = 'th.lpm4.level.state'
    _description = 'Trạng thái Level LPM4'
    _order = 'sequence, id'

    name = fields.Char(string='Tên trạng thái', required=True)
    th_level_id = fields.Many2one('th.lpm4.level', string='Level', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Thứ tự', default=10)
    active = fields.Boolean(string='Hoạt động', default=True)
    th_target_level_id = fields.Many2one(
        'th.lpm4.level',
        string='Level chuyển tiếp',
        help='Khi chọn trạng thái này, hợp đồng sẽ tự động chuyển sang Level được cấu hình.'
    )
    th_target_state_id = fields.Many2one(
        'th.lpm4.level.state',
        string='Trạng thái đích tương ứng',
        domain="[('th_level_id', '=', th_target_level_id)]",
        help='Trạng thái của Level đích tương ứng.'
    )
