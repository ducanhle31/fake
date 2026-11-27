from odoo import fields, models, api
import json
from odoo.exceptions import ValidationError


class SrmStatusDetail(models.Model):
    _inherit = "th.status.detail"

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Chi tiết tình trạng Học Tập không được trùng, kiểm tra lại!")