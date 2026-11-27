from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class ThStudentSRM(models.Model):
    _inherit = "th.student"

    th_apm_id = fields.Many2one('th.apm', string='Cơ hội APM', copy=False)
    th_product_ids = fields.Many2many('product.product', string='Sản phẩm', copy=False, relation="rel_th_product_ids")
    th_date_opening = fields.Date(string='Ngày khai giảng', copy=False)

    def write(self, values):
        res = super(ThStudentSRM, self).write(values)
        for record in self:
            if 'th_student_code' in values and record.th_apm_id:
                if record.th_partner_id:
                    record.th_partner_id.th_student_code = record.th_student_code
        return res