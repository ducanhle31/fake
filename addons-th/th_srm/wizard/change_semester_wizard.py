from odoo import models, fields


class ChangeSemesterWizard(models.TransientModel):
    _name = "th.change.semester.wizard"
    _description = "Thay Đổi Kỳ Học"

    th_semester = fields.Integer('Kỳ Học', default=1)

    def action_change_semester(self):
        active_student_ids = self.env['th.student'].browse(self.env.context.get('active_ids'))
        for student in active_student_ids:
            student.th_semester = str(self.th_semester)

