from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class InternshipConditions(models.Model):
    _name = "th.internship.conditions"
    _description = "Điều kiện thực tập"

    name = fields.Char('Trạng thái thực tập', required=True)

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Điều kiện thực tập không được trùng, kiểm tra lại!")


class ExemptedSubject(models.Model):
    _name = "th.exempted.subject"
    _description = "Tình trạng miễn môn"

    name = fields.Char('Tình trạng miễn môn', required=True)

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Tình trạng Học Tập không được trùng, kiểm tra lại!")

class StatusStudentParticular(models.Model):
    _name = "th.status.student.particular"
    _description = "Tình trạng sinh viên chi tiết"
    _rec_name = 'th_status_student_particular'

    th_status_student_particular = fields.Char('Tình trạng sinh viên chi tiết', required=True)
    th_status = fields.Selection(
        [('on_learning', 'Đang Học'),
         ('stop_learning', 'Ngưng Học'),
         ('graduated', 'Tốt Nghiệp'),
         ('defer', 'Bảo Lưu'),
         ('close_station', 'Đóng trạm'), ('finish_course', 'Kết Thúc Khóa Học')],
        string='Thuộc Tình Trạng Sinh Viên'
    )
    th_stop_learning_particular = fields.Selection([('stop_learning_decided', 'Ngưng Học Đã Có Quyết Định'),
                                                    ('stop_learning_undecided', 'Ngưng Học Chưa Có Quyết Định')],
                                                   string='Tình Trạng Ngưng Học Chi Tiết')
    th_status_vstep = fields.Selection(
        [('on_learning', 'Đang học'),
         ('stop_learning', 'Ngưng học'),
         ('completed', 'Kết thúc khóa học')],
        string="Thuộc Tính Tình Trạng Sinh Viên Vstep"
    )
    th_on_learning_vstep = fields.Selection([('learning_normal', 'Bình thường'),
                                             ('learning_risk', 'Nguy cơ')],
                                            string='Tình Trạng Đang Học Chi Tiết')
    th_stop_learning_vstep = fields.Selection([('stop_learning_by_student', 'Ngưng Học Do Vấn Đề Học Viên'),
                                               ('stop_learning_by_system', 'Ngưng Học Do Hệ Thống, Học Liệu'),
                                               ('stop_learning_by_other', 'Ngưng Học Do Các Vấn Đề Hỗ Trợ')],
                                              string='Tình Trạng Ngưng Học Chi Tiết')
    th_completed_learning_vstep = fields.Selection([('completed_learning', 'Hoàn thành khóa học'),
                                                    ('uncompleted_learning', 'Chưa hoàn thành khóa học')],
                                                   string='Tình Trạng Kết Thúc Khóa Học Chi Tiết')

    @api.constrains('th_status_student_particular')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('th_status_student_particular', '=', rec.th_status_student_particular)]) for rec in self):
            raise ValidationError("Tên Tình trạng sinh viên chi tiết không được trùng, kiểm tra lại!")

class FeeStatus(models.Model):
    _name = "th.fee.status.particular"
    _description = "Trạng thái học phí chi tiết"
    _rec_name = 'th_fee_status_particular'

    th_fee_status_particular = fields.Char('Trạng thái học phí chi tiết', required=True)
    th_fee_status = fields.Selection([('undone', 'Chưa hoàn thành'), ('done', 'Hoàn thành')],
                                     string='Thuộc Trạng Thái Học Phí')

    @api.constrains('th_fee_status_particular')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('th_fee_status_particular', '=', rec.th_fee_status_particular)]) for rec in self):
            raise ValidationError("Tên Trạng thái học phí chi tiết không được trùng, kiểm tra lại!")

class CareScheduleOfDefer(models.Model):
    _name = "th.care.schedule.of.defer"
    _description = "Lịch chăm sóc sau bảo lưu"

    name = fields.Char('Lịch chăm sóc sau bảo lưu', required=True)

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Lịch chăm sóc sau bảo lưu không được trùng, kiểm tra lại!")

class SubjectRegistrationStatus(models.Model):
    _name = "th.subject.registration.status"
    _description = "Tình trạng đăng ký môn"

    name = fields.Char('Tình trạng đăng ký môn', required=True)

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Tình trạng đăng ký môn không được trùng, kiểm tra lại!")

class CRMStatusCateg(models.Model):
    _inherit = "th.status.category"