import json
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ThProduction(models.Model):
    _name = 'th.office.production'
    _description = "Phòng sản xuất"

    name = fields.Char(string="Tên phòng")
    th_manager_id = fields.Many2one(comodel_name="res.users", string="Quản lý")
    th_user_ids = fields.Many2many(
        comodel_name='res.users',
        string="Nhân sự",
    )
    th_users_domain = fields.Char(compute='_compute_users_domain', string='Domain nhân sự')

    # Tính domain để loại trừ trưởng nhóm khỏi danh sách thành viên
    @api.depends('th_manager_id')
    def _compute_users_domain(self):
        for rec in self:
            if rec.th_manager_id:
                domain = [('id', '!=', rec.th_manager_id.id)]
            else:
                domain = []
            rec.th_users_domain = json.dumps(domain)

class ThCourseStatus(models.Model):
    _name = 'th.course.status'
    _description = "Trạng thái học liệu"

    name = fields.Char(string="Tên trạng thái")
    th_description = fields.Text(string="Mô tả")
    th_type_status = fields.Selection(
        selection=[
            ('short_status', 'Ngắn hạn'),
            ('long_status', 'Dài hạn'),
        ],
        string="Loại trạng thái áp dụng",
    )

    def unlink(self):
        for record in self:
            if record.id in [self.env.ref('th_lpm2.th_course_status_draft_long').id,
                             self.env.ref('th_lpm2.th_course_status_draft_short').id]:
                raise ValidationError("Không thể xóa trạng thái mẫu 'Nháp'.")
        return super(ThCourseStatus, self).unlink()

class ThLevelProduction(models.Model):
    _name = 'th.level.production'
    _description = "Level sản xuất"
    _rec_name = 'th_level_code'
    _order = 'th_sequence asc'

    th_level_code = fields.Char(string="Mã level")
    th_sequence = fields.Integer(string="", default=1)
    th_type_production = fields.Selection(
        selection=[
            ('short_production', 'Ngắn hạn'),
            ('long_production', 'Dài hạn'),
        ],
        string="Loại chương trình áp dụng",
    )

class ThStatusProject(models.Model):
    _name = 'th.project.status'
    _description = "Trạng thái dự án"


    name = fields.Char(string="Trạng thái")
    th_type_status = fields.Selection(
        selection=[
            ('short_status', 'Ngắn hạn'),
            ('long_status', 'Dài hạn'),
        ],
        string="Loại trạng thái áp dụng",
    )