from datetime import datetime, timedelta
from odoo.exceptions import ValidationError
from odoo import fields, models, _
import xlrd
import base64


class ImportAllocationWizard(models.TransientModel):
    _name = 'th.import.allocation'
    _description = 'Import allocation'

    file = fields.Binary(string='Upload File', )

    def action_import_allocation(self):
        try:
            return self.import_allocation()
        except ValidationError as e:
            raise ValidationError(e)
        except Exception as e:
            raise ValidationError(_("There was an error while importing allocation, please contact the administrator!"))

    def import_allocation(self):
        wb = xlrd.open_workbook(file_contents=base64.decodebytes(self.file))
        sheet = wb.sheet_by_index(0)
        start_row = 2
        errors = {'success': 0}
        for i in range(start_row - 1, sheet.nrows):
            row = sheet.row_values(i)
            reg = 'regular'
            acc = 'accrual'
            allocation_type = False
            accrual_plan_id = False
            plan_id = self.sudo().env['hr.leave.accrual.plan'].search([('name', '=', row[5])]).id
            if row[3] == 'Regular Allocation' or row[3] == 'Phân bổ thường xuyên':
                allocation_type = reg
            elif row[3] == 'Accrual Allocation' or row[3] == 'Phân bổ cộng dồn':
                allocation_type = acc
                accrual_plan_id = plan_id
            self.env['hr.leave.allocation'].create({
                'employee_id': self.sudo().env['hr.employee'].search([('pin', '=', row[7]), '|', ('active', '=', True), ('active', '=', False)]).id,
                'holiday_status_id': self.sudo().env['hr.leave.type'].search([('name', '=', row[1])]).id,
                'name': row[2],
                'allocation_type': allocation_type,
                'accrual_plan_id': accrual_plan_id,
                'number_of_days': row[4],
                'employee_ids': [
                    (6, 0, {self.sudo().env['hr.employee'].search([('pin', '=', row[7]), '|', ('active', '=', True), ('active', '=', False)]).id})
                ],
            })
        return self.th_notifications(errors)

    def th_notifications(self, e):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import successfully.'),
                'type': 'info',
                'sticky': True,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }
