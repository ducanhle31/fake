from odoo import fields, models, api
from odoo.exceptions import ValidationError
import json


class ThLpmCourseDetail(models.Model):
    _name = "th.course.lpm2.detail"
    _description = "Chi tiết học phần"

    th_course_lpm2_id = fields.Many2one(
        comodel_name="th.course.lpm2",
        string="Học phần",
        required=True,
        ondelete="cascade",
    )

    th_course_code = fields.Char(
        string="Mã học phần",
        related="th_course_lpm2_id.th_course_code",
        store=True,
        readonly=True,
    )

    th_project_template_id = fields.Many2one(
        comodel_name="product.template",
        string="Tên học phần",
        related="th_course_lpm2_id.th_project_template_id",
        store=True,
        readonly=True,
    )

    th_aum_code = fields.Char(
        string="Mã AUM",
        related="th_course_lpm2_id.th_aum_code",
        store=True,
        readonly=True,
    )

    th_credit = fields.Integer(
        string="Số tín chỉ",
        related="th_course_lpm2_id.th_credit",
        store=True,
        readonly=True,
    )
    th_lesson_number = fields.Char(string="Bài")
    th_lesson_name = fields.Char(string="Tên bài")
    th_section_number = fields.Char(string="Đầu mục")
    th_section_name = fields.Char(string="Tên mục")
