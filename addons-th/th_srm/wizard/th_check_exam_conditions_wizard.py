from odoo import fields, models, api, _
import json


class ThCheckExamConditions(models.TransientModel):
    _name = 'th.check.exam.conditions.wizard'
    _description = 'Kiểm tra điều kiện thi của sinh viên'

    th_subject_id = fields.Many2one('th.subject', string='Môn học')
    th_exam_conditions = fields.Selection([('eligible', 'Đạt'), ('ineligible', 'Chưa đạt')], string='Điều kiện thi')
    th_study_result_ids = fields.Many2many('th.study.result')

    @api.onchange('th_subject_id', 'th_exam_conditions')
    def check_exam_conditions(self):
        filter_student_by_subject_with_conditions = [('th_subject_id', '=', self.th_subject_id.id),
                                                     ('th_exam_conditions', '=', self.th_exam_conditions)]
        if self.th_subject_id and self.th_exam_conditions:
            check_exam_conditions = self.env['th.study.result'].sudo().search(filter_student_by_subject_with_conditions)
            self.write({"th_study_result_ids": [(6, 0, check_exam_conditions.ids)]})
