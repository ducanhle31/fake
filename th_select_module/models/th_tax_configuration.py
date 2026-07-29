from odoo import models, fields


class ThTaxConfiguration(models.Model):
    _name = "th.tax.configuration"
    _description = "Bảng cấu hình mã số thuế"
    _sql_constraints = [
        (
            'unique_th_origin_id',
            'unique(th_origin_id)',
            'Xuất xứ này đã có cấu hình mã số thuế.'
        ),
        (
            'unique_th_tax',
            'unique(th_tax)',
            'Mã số thuế này đã tồn tại.'
        ),
    ]

    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Xuất xứ", required=True)
    th_tax = fields.Char(string="Mã số thuế", required=True)
