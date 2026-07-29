# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
import xlrd
import base64
from datetime import datetime, timedelta
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError


class ImportStudyResult(models.TransientModel):
    _name = 'th.import.study.result'
    _description = 'Import'

    file = fields.Binary(string='Tải lên tập tin của bạn',)
    file_name = fields.Char()

    def action_import_study_result(self):
        try:
            return self.import_srm()
        except ValidationError as e:
            raise ValidationError(e)
        except Exception as e:
            raise ValidationError(_("Đã xảy ra lỗi khi nhập SRM, vui lòng liên hệ với quản trị viên!"))

    def import_srm(self):
        try:
            wb = xlrd.open_workbook(file_contents=base64.decodebytes(self.file))
        except xlrd.biffh.XLRDError:
            raise UserError('Only excel files are supported.')
        sheet = wb.sheet_by_index(0)
        for row in range(1, sheet.nrows):
            row_values = sheet.row_values(row)
            if not row_values[0]:
                continue
            student = self.env['th.student'].search([('id', '=', self._context['active_id'])])
            subject = self.env['th.subject'].sudo().search([('subject_code', '=', str(row_values[5]))], limit=1)
            #row_values[0] == student.th_code or row_values[2] == student.th_student_code
            if student and subject:
                # existing_study_result = student.th_study_result_ids.filtered(
                #     lambda r: r.th_subject == row_values[3] and r.th_semester == str(row_values[7]))
                # if existing_study_result and subject:
                #     existing_study_result.write({
                #         'th_attendance_score': row_values[4],
                #         'th_test_score_1': row_values[5],
                #         'th_test_score_2': row_values[6],
                #         'th_semester': row_values[7],
                #     })
                # elif not existing_study_result and subject:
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
    def action_download_template_study_result_individual(self):
        return {
            'type': 'ir.actions.act_url',
            'name': _('Student List'),
            'url': 'th_srm/static/src/excel/kqhoctap1sv.xlsx',
            'target': 'self',
        }