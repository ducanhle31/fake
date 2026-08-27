from odoo import fields, models, api, exceptions

class ThCohort(models.Model):
    _name = "th.cohort"
    _description = "Khóa tuyển sinh"

    name = fields.Char(string="Tên", required=True)
    th_cohort_code = fields.Char(string="Mã khóa tuyển sinh", required=True)
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True)
    th_class_ids = fields.One2many("th.cohort.class", "th_cohort_id", string="Danh sách lớp học")
    th_cohort_mode = fields.Char(string="Hình thức")
    th_cohort_status = fields.Selection([('draft', 'Nháp'), ('approved', 'Đã duyệt')], string='Trạng thái', default='draft')
    th_origin_id = fields.Many2one('th.origin', string='Loại sản phẩm', required=True, domain="[('th_module_ids.name', '=', 'APM')]")


    @api.onchange('th_origin_id')
    def _th_onchange_th_origin_id(self):
        for record in self:
            if record.th_origin_id:
                record.th_class_ids = [(5, 0, 0)]  # Xóa tất cả lines


