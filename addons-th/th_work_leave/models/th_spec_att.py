from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SpecifiedAttendance(models.Model):
    _name = "th.spec.att"
    _description = "Làm tròn công"
    _rec_name = 'name'

    name = fields.Char(string="Tên chế độ", required=1, copy=False)
    th_time_is_late = fields.Integer(string="Thời gian được đi muộn (Phút)")
    th_time = fields.Integer('Thời gian được làm tròn (Phút)')
    th_time_applies = fields.Float(string="Thời gian áp dụng (tháng)")
    th_type = fields.Selection([('manager', 'Dành cho quản lý'),
                                ('maternity', 'Dành cho thai sản'),
                                ('special', 'Trường hợp đặc biệt')],
                               string="Loại chế độ",
                               required=True)

    @api.onchange('th_time')
    def onchange_th_time(self):
        for rec in self:
            search_name = self.search([('th_time', '=', rec.th_time)])
            if search_name and not rec.ids:
                raise ValidationError("Thời gian làm tròn công đã tồn tại!")
            rec.th_time = rec.th_time
