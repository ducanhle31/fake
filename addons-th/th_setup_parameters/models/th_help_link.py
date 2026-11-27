# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import  UserError
class ThHelpLink(models.Model):
    _name = 'th.help.link'
    _description = 'Liên kết hướng dẫn sử dụng'

    name = fields.Char(string='Tên', required=True)
    th_url = fields.Char(string='Đường dẫn liên kết', required=True, help='Đường dẫn (URL) sẽ điều hướng khi bấm vào icon hướng dẫn')
    is_active = fields.Boolean(string='Kích hoạt', default=False, help='Chỉ duy nhất 1 bản ghi được kích hoạt')

    @api.onchange('is_active')
    def _onchange_is_active(self):
        if self.is_active:
            other_active = self.sudo().search([('is_active', '=', True), ('id', '!=', self._origin.id)])
            if other_active:
                self.is_active = False
                raise UserError("Chỉ có thể có một liên kết hướng dẫn được kích hoạt tại một thời điểm.")
    
    @api.model
    def create(self, vals):
        if vals.get('is_active'):
            self.sudo().search([('is_active', '=', True)]).write({'is_active': False})
        record = super(ThHelpLink, self).create(vals)
        self.invalidate_cache()  
        return record

    def write(self, vals):
        if 'is_active' in vals and vals['is_active']:
            other_records = self.sudo().search([('id', 'not in', self.ids), ('is_active', '=', True)])
            if other_records:
                vals['is_active'] = False
        res = super(ThHelpLink, self).write(vals)
        return res

    @api.model
    def th_get_active_url(self):
        """API nội bộ: Lấy URL của bản ghi đang active. Trả về chuỗi hoặc False.
        Dùng cho JS để điều hướng.
        """
        rec = self.sudo().search([('is_active', '=', True)], limit=1)
        return rec.th_url if rec and rec.th_url else False
