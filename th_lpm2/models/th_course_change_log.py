from odoo import fields, models


class ThCourseChangeLog(models.Model):
    _name = 'th.course.change.log'
    _description = 'Lịch sử thay đổi học phần'
    _order = 'create_date desc, id desc'

    th_course_id = fields.Many2one('th.course.lpm2', string='Học phần', ondelete='cascade', required=True)
    th_change_type = fields.Selection([
        ('level', 'Level'),
        ('stage', 'Tiến độ sản xuất'),
    ], string='Loại thay đổi', required=True)

    th_content = fields.Char(string='Nội dung')
    th_old_value = fields.Char(string='Giá trị cũ')
    th_new_value = fields.Char(string='Giá trị mới')
    th_changed_by = fields.Many2one('res.users', string='Người thay đổi', default=lambda self: self.env.user)
    th_changed_at = fields.Datetime(string='Thời gian', default=fields.Datetime.now)
