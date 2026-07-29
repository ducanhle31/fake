from odoo import models, fields, _
import xlrd
from odoo.exceptions import UserError
import base64


class importlearningresultsWizard(models.TransientModel):
    _name = "import.learning.results.wizard"
    _description = "Import Kết Quả Học tập "

    file = fields.Binary(string='Upload File')
    file_name = fields.Char()

    def th_import_learning_results(self):
        try:
            wb = xlrd.open_workbook(file_contents=base64.decodebytes(self.file))
        except xlrd.biffh.XLRDError:
            raise UserError('Chỉ hỗ trợ các tập tin excel.')

        sheet = wb.sheet_by_index(0)

        for row in range(1, sheet.nrows):
            row_values = sheet.row_values(row)

            if not row_values[0]:
                continue

            student = self.env['th.student'].sudo().search(
                ['|', ('th_student_code', '=', row_values[2]), ('th_code', '=', str(row_values[0]))])
            subject = self.env['th.subject'].sudo().search([('subject_code', '=', str(row_values[5]))], limit=1)

            if student:
                # existing_study_result = student.th_study_result_ids.filtered(
                #     lambda r: r.th_subject == row_values[5] and r.th_semester == str(row_values[9]))
                # if existing_study_result and subject:
                #     existing_study_result.write({
                #         'th_attendance_score': row_values[6],
                #         'th_test_score_1': row_values[7],
                #         'th_test_score_2': row_values[8],
                #         'th_semester': row_values[9],
                #     })
                # elif not existing_study_result and subject:
                #     student.write({'th_study_result_ids': [(0, 0, {
                #         'th_subject': subject.name,
                #         'th_attendance_score': row_values[6],
                #         'th_test_score_1': row_values[7],
                #         'th_test_score_2': row_values[8],
                #         'th_semester': row_values[9],
                #     })]})
                student.write({'th_study_result_ids': [(0, 0, {
                    'th_subject_id': subject.id,
                    'th_attendance_score': row_values[7],
                    'th_test_score_1': row_values[8],
                    'th_test_score_2': row_values[9],
                    'th_exam_conditions': 'eligible' if row_values[10] == 'Đạt' else 'ineligible',
                })]})
            elif not subject:
                continue
            else:
                continue


        return {
            'type': 'ir.actions.client',
            'tag': 'reload'
        }

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'name': _('Student List'),
            'url': 'th_srm/static/src/excel/KqHocTapNhieuSv.xlsx',
            'target': 'self',
        }
