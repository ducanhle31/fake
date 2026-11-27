from odoo import models, fields, _
import xlrd
from odoo.exceptions import UserError
import base64
from io import BytesIO
import openpyxl


class TuitionPeriodWizard(models.TransientModel):
    _name = "th.tuition.period.wizard"
    _description = "Import Đợt Thu Học Phí"

    file = fields.Binary(string='Upload File')
    file_name = fields.Char()

    def action_import_student_list(self):
        if not self.file:
            raise UserError("Vui lòng tải lên tập tin của bạn !!!")
        try:
            # Giải mã dữ liệu file
            decoded_data = base64.decodebytes(self.file)
            # Đọc file Excel bằng openpyxl
            workbook = openpyxl.load_workbook(BytesIO(decoded_data), data_only=True)
        except Exception:
            raise UserError('Tính năng chỉ hỗ trợ các tập tin dạng excel !!!')

        sheet = workbook.active
        line_vals = []

        for row_idx in range(2, sheet.max_row + 1):
            row_values = [cell.value for cell in sheet[row_idx]]
            if not row_values[1]:
                continue
            tuition_period = self.env['th.tuition.period'].browse(self._context.get('active_id'))
            if tuition_period:
                if not self.env['product.product'].search([('default_code', '=', row_values[6])]):
                    raise UserError(
                        "Hệ thống không tìm thấy sản phẩm. Vui lòng kiểm tra lại và bổ sung mã sản phẩm !!!")
                if not isinstance(row_values[7], (int, float)):
                    raise UserError('Vui lòng nhập kiểu dữ liệu số cho cột Số lượng!')
                if not isinstance(row_values[9], (int, float)):
                    raise UserError('Vui lòng nhập kiểu dữ liệu số cho cột Giá vốn!')
                if len(self.env['res.users'].sudo().search([('name', '=', row_values[11])])) > 1:
                    raise UserError(
                        'Đang có nhiều hơn 1 tài khoản có tên %r trên hệ thống, vui lòng kiểm tra lại' % row_values[11])
                if len(self.env['th.student'].sudo().search([('th_student_code', '=', str(row_values[2]))])) > 1:
                    raise UserError('Sinh viên có mã %r đang bị trùng mã sinh viên' % row_values[2])
                if not self.env['th.student'].sudo().search([('th_student_code', '=', str(row_values[2]))]).id:
                    raise UserError('Bản ghi có mã sinh viên %r đang không có trên hệ thống, vui lòng kiểm tra lại' % row_values[2])
                tuition = tuition_period.th_list_student_in_tuition_period_ids.sudo().create({
                        'th_student_id': self.env['th.student'].sudo().search([('th_student_code', '=', str(row_values[2]))]).id,
                        'th_code': row_values[0],
                        'th_identifier_code': row_values[3],
                        'th_class': row_values[4],
                        'th_product_id': self.env['product.product'].search([('default_code', '=', row_values[6])]).id,
                        'th_quantity': row_values[7],
                        'th_uom': row_values[8],
                        'th_amount': row_values[9],
                        'th_semester': row_values[10],
                        'th_caregiver': self.env['res.users'].sudo().search([('name', '=', row_values[11])]).id,
                        'th_tuition_period_id': tuition_period.id,
                })
                tuition.th_student_id.th_fee_status = False
                line_vals.append((4, tuition.id))
        tuition_period.sudo().write({'th_list_student_in_tuition_period_ids': line_vals})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': ('Import thành công !!!'),
                'message': 'Tập tin đã được import thành công.',
                'type': 'info',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

    def get_tuition_fee_template(self):
        return {
            'type': 'ir.actions.act_url',
            'name': _('Student List'),
            'url': 'th_srm/static/src/excel/importHocPhi.xlsx',
            'target': 'self',
        }
