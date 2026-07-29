from odoo import models, fields, api
import json


class ChangeStatusStudentWizard(models.TransientModel):
    _name = "th.change.status.student.wizard"
    _description = "Thay Đổi Trạng Thái Sinh Viên"

    th_status = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'),
         ('graduated', 'Tốt Nghiệp'), ('defer', 'Bảo Lưu'),
         ('close_station', 'Đóng trạm'), ('finish_course', 'Kết Thúc Khóa Học')], string='Tình Trạng Sinh Viên')
    is_vstep = fields.Boolean(string="VSTEP", store=True, default=False)
    th_status_vstep = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'), ('completed', 'Kết thúc khóa học')],
        string='Tình Trạng Sinh Viên Vstep', tracking=True)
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
    th_student_status_particular = fields.Many2one('th.status.student.particular',
                                                   string='Tình trạng chi tiết sinh viên')
    th_domain_student_status_particular = fields.Char(compute="student_status_particular_domain")
    th_care_schedule_of_defer = fields.Many2one('th.care.schedule.of.defer', string='Lịch chăm sóc bảo lưu/ngừng học')
    th_reason_stop_learning = fields.Char('Lý do ngưng học')

    def action_change_status_student(self):
        active_student_ids = self.env['th.student'].browse(self.env.context.get('active_ids'))
        for student in active_student_ids:
            student.sudo().write({'th_status': self.th_status if self.th_status else False,
                                  'th_student_status_particular': self.th_student_status_particular if self.th_student_status_particular else False,
                                  'th_status_vstep': self.th_status_vstep if self.th_status_vstep else False,
                                  'th_care_schedule_of_defer': self.th_care_schedule_of_defer if self.th_care_schedule_of_defer else False,
                                  'th_reason_stop_learning': self.th_reason_stop_learning if self.th_status else False,
                                  'th_on_learning_vstep': self.th_on_learning_vstep if self.th_on_learning_vstep else False,
                                  'th_stop_learning_vstep': self.th_stop_learning_vstep if self.th_stop_learning_vstep else False,
                                  'th_completed_learning_vstep': self.th_completed_learning_vstep if self.th_completed_learning_vstep else False
                                  })
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Cập nhật trạng thái sinh viên thành công',
                'message': '',
                'type': 'info',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

    @api.depends('th_status')
    def student_status_particular_domain(self):
        for rec in self:
            domain = []
            if rec.th_status:
                student_status_particular = self.env['th.status.student.particular'].search(
                    [('th_status', '=', rec.th_status)]).ids
                domain.append(('id', 'in', student_status_particular))
            rec.th_domain_student_status_particular = json.dumps(domain)

    @api.onchange('th_status')
    def onchange_th_status(self):
        if self.th_student_status_particular:
            self.th_student_status_particular = False
            self.th_care_schedule_of_defer = False

    @api.onchange('th_status_vstep', 'th_on_learning_vstep', 'th_stop_learning_vstep', 'th_completed_learning_vstep')
    def _onchange_th_status_vstep(self):
        if self.th_status_vstep:
            domain = [('th_status_vstep', '=', self.th_status_vstep)]
            if self.th_status_vstep == 'on_learning' and self.th_on_learning_vstep:
                domain.append(('th_on_learning_vstep', '=', self.th_on_learning_vstep))
            elif self.th_status_vstep == 'stop_learning' and self.th_stop_learning_vstep:
                domain.append(('th_stop_learning_vstep', '=', self.th_stop_learning_vstep))
            elif self.th_status_vstep == 'completed' and self.th_completed_learning_vstep:
                domain.append(('th_completed_learning_vstep', '=', self.th_completed_learning_vstep))

            return {'domain': {'th_student_status_particular': domain}}
        else:
            return {'domain': {'th_student_status_particular': []}}