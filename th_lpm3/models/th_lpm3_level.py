from odoo import api, fields, models
from odoo.exceptions import ValidationError

class ThLpm3Level(models.Model):
    _name = 'th.lpm3.level'
    _description = 'Cấu hình Level'
    _rec_name = 'name'
    _order = 'sequence, id'

    th_code = fields.Char(string='Mã nội bộ', required=True, copy=False)
    name = fields.Char(string='Tên Level', required=True)
    th_program_type = fields.Selection([
        ('short', 'Ngắn hạn'),
        ('long', 'Dài hạn'),
        ('assessment', 'Phiếu thẩm định'),
        ('warehouse_request', 'Phiếu duyệt cấp kho'),
        ('gv_warehouse', 'Kho GV')
    ], string='Loại', required=True)
    sequence = fields.Integer(string='Thứ tự', default=10)
    th_is_system_data = fields.Boolean(string='Dữ liệu hệ thống', default=False)

    _sql_constraints = [
        ('th_code_program_type_unique', 'unique(th_code, th_program_type)', 'Mã nội bộ đã tồn tại cho loại chương trình này!')
    ]
    @api.model
    def get_views(self, views, options=None):
        if not self.env.user.has_group('th_lpm3.group_lpm3_admin'):
            from odoo.exceptions import AccessError
            raise AccessError("Bạn không có quyền truy cập màn hình cấu hình này!")
        return super().get_views(views, options)

    def name_get(self):
        result = []
        show_type = self.env.context.get('show_level_type', False)
        for rec in self:
            if show_type:
                type_dict = dict(self._fields['th_program_type'].selection)
                type_name = type_dict.get(rec.th_program_type, '')
                name = f"{rec.name} - {type_name}" if type_name else rec.name
            else:
                name = rec.name
            result.append((rec.id, name))
        return result

    def write(self, vals):
        for rec in self:
            if rec.th_is_system_data and not self.env.context.get('allow_system_data_update') and not self.env.context.get('install_mode'):
                raise ValidationError("Bạn không thể sửa dữ liệu mẫu của hệ thống!")
        return super(ThLpm3Level, self).write(vals)

    def unlink(self):
        for rec in self:
            if rec.th_is_system_data and not self.env.context.get('install_mode'):
                raise ValidationError("Bạn không thể xóa dữ liệu mẫu của hệ thống!")
        return super(ThLpm3Level, self).unlink()
