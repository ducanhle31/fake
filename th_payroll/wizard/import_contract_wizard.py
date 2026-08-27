import base64
import xlrd

from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError, ValidationError


class ImportContractWizard(models.TransientModel):
    _name = 'import.contract.wizard'
    _description = "Import Contract"

    file = fields.Binary(
        string='Upload File',
    )
    file_name = fields.Char(
    )

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_payroll/static/xlsx/wage_demo.xlsx',
            'target': 'new',
        }

    def _action_import(self):
        msg = ''
        file_data = base64.decodebytes(self.file)
        book = xlrd.open_workbook(file_contents=file_data)
        sh = book.sheet_by_index(0)
        default_codes = sh.col_values(0)[1:]
        wage = sh.col_values(1)[1:]

        blanks = []
        for index, code in enumerate(default_codes):
            if not code:
                blanks.append(str(index+2))
                continue

            employee = self.env['hr.employee'].search([('registration_number', '=', str(int(code)))])
            if not employee:
                continue
            employee.contract_id.write({'wage': wage[index]})

        if blanks:
            msg += f'- Missing internal code value at line: {", ".join(blanks)}\n'

        if msg:
            raise UserError(msg)

    def action_import(self):
        if not self.file:
            raise UserError('Please upload files before importing!')
        self._action_import()
        return {
            'effect': {
                'fadeout': 'slow',
                'message': 'Entered successfully',
                'type': 'rainbow_man',
            }
        }
