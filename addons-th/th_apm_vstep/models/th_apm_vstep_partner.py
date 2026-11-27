from odoo import api, fields, models, _

class ResPartner(models.Model):
    _inherit = 'res.partner'
    th_class_name = fields.Char(string="Lớp")
    th_cohort_code = fields.Char(string="Khóa tuyển sinh")
    th_institution = fields.Char(string='Đơn vị')
    th_student_code = fields.Char(string='Mã sinh viên')
