import tempfile
import xlrd, base64
from odoo import fields, models, _
from odoo.exceptions import ValidationError


from datetime import datetime, timedelta

class ImportEmployee(models.Model):
    _name = 'th.import.employee'
    _description = 'file'

    file = fields.Binary(string='Upload File', )
    file_name = fields.Char()

    def action_import_employee(self):
        try:
            return self.import_employee()
        except ValidationError as e:
            raise ValidationError(e)
        except Exception as e:
            raise ValidationError(_("There was an error while importing attendance, please contact the administrator!"))

    def import_employee(self):
        wb = xlrd.open_workbook(file_contents=base64.decodebytes(self.file))
        sheet = wb.sheet_by_index(0)
        start_row = 2
        errors = {'success': 0}
        for i in range(start_row-1, sheet.nrows):
            row = sheet.row_values(i)
            # holiday_type = False
            holiday_type = 'employee'
            date_from = xlrd.xldate.xldate_as_datetime(row[2], wb.datemode)
            date_to = xlrd.xldate.xldate_as_datetime(row[3], wb.datemode)
            request_date_from = xlrd.xldate.xldate_as_datetime(row[4], wb.datemode).date()
            request_date_to = xlrd.xldate.xldate_as_datetime(row[5], wb.datemode).date()
            holiday_status_id = self.sudo().env['hr.leave.type'].search([('name', '=', row[1])]).id
            employee_pin = row[10]
            employee_id = self.sudo().env['hr.employee'].search([('pin', '=', employee_pin)]).id
            self.env['hr.leave'].create({
                        'holiday_type': holiday_type,
                        # 'th_emp_name': employee_name,
                        'holiday_status_id': holiday_status_id,
                        'private_name': row[9],
                        # 'employee_ids': employee_ids,
                        'employee_id': employee_id,
                        'request_date_from': request_date_from,
                        'request_date_to': request_date_to,
                })
        errors['success'] += 1
        return self.th_notifications(errors)
    def th_notifications(self, e):
        message = _("Success: %s file excel ") % (e.get('success'))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import successfully.'),
                'message': message,
                'type': 'info',
                'sticky': True,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

