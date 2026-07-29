# -*- coding: utf-8 -*-
from odoo import models, fields, api

class IrModelFields(models.Model):
    _inherit = 'ir.model.fields'

    def name_get(self):
        # Kiểm tra nếu context yêu cầu hiển thị tên trường dạng Nhãn (tên kỹ thuật)
        if self.env.context.get('show_field_name_with_label'):
            res = []
            for field in self:
                res.append((field.id, f"{field.field_description} ({field.name})"))
            return res
        return super(IrModelFields, self).name_get()
