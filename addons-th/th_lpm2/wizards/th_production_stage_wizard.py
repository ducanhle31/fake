import base64
import xlsxwriter
import xlrd
from io import BytesIO
from datetime import datetime

from odoo import models, fields, _
from odoo.exceptions import ValidationError


class ThProductionStageWizard(models.TransientModel):
    _name = 'th.production.stage.wizard'
    _description = 'Wizard Import/Export Tiến độ sản xuất'

    excel_file = fields.Binary('File Excel')
    file_name = fields.Char('Tên file')
    course_id = fields.Many2one('th.course.lpm2', string='Học phần')

    # Export tiến độ sản xuất ra file Excel
    def th_export_production_stage(self):
        if not self.course_id:
            raise ValidationError(_('Vui lòng chọn học phần để export'))

        # Tạo file Excel
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)
        worksheet = workbook.add_worksheet('Tiến độ sản xuất')

        # Định dạng header
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D7E4BC',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        # Định dạng dữ liệu
        data_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter'
        })

        # Headers cho tiến độ sản xuất
        headers = [
            'Nội dung sản xuất',
            'Số lượng yêu cầu sản xuất',
            'Thực đạt giảng viên gửi',
            'Thực đạt biên tập',
            'Thực đạt bàn giao',
        ]

        # Viết headers
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
            worksheet.set_column(col, col, 25)  # Set column width

        # Viết dữ liệu tiến độ sản xuất
        stages = self.course_id.th_stage_ids
        for row, stage in enumerate(stages, 1):
            worksheet.write(row, 0, stage.th_content_production or '', data_format)
            worksheet.write(row, 1, stage.th_required_quantity or 0, data_format)
            worksheet.write(row, 2, stage.th_lecturer_submitted or 0, data_format)
            worksheet.write(row, 3, stage.th_editing_completed or 0, data_format)
            worksheet.write(row, 4, stage.th_delivery_completed or 0, data_format)

        workbook.close()
        excel_data = output.getvalue()

        # Tạo attachment để download
        filename = f'tien_do_san_xuat_{self.course_id.th_course_code}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(excel_data),
            'res_model': 'th.production.stage.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    # Import tiến độ sản xuất từ file Excel
    def th_import_production_stage(self):
        if not self.excel_file:
            raise ValidationError(_('Vui lòng chọn file Excel để import'))

        if not self.course_id:
            raise ValidationError(_('Vui lòng chọn học phần để import'))

        try:
            # Decode file Excel
            excel_data = base64.b64decode(self.excel_file)
            workbook = xlrd.open_workbook(file_contents=excel_data)
            sheet = workbook.sheet_by_index(0)

            if sheet.nrows < 2:
                raise ValidationError(_('File Excel không có dữ liệu để import'))

            # Import dữ liệu với logic update/create
            imported_count = 0
            updated_count = 0
            error_rows = []

            for row in range(1, sheet.nrows):
                try:
                    # Đọc dữ liệu từ các cột
                    content_production = sheet.cell_value(row, 0) if sheet.ncols > 0 else ''
                    required_quantity = int(sheet.cell_value(row, 1)) if sheet.ncols > 1 and sheet.cell_value(row,
                                                                                                              1) else 0
                    lecturer_submitted = int(sheet.cell_value(row, 2)) if sheet.ncols > 2 and sheet.cell_value(row,
                                                                                                               2) else 0
                    editing_completed = int(sheet.cell_value(row, 3)) if sheet.ncols > 3 and sheet.cell_value(row,
                                                                                                              3) else 0
                    delivery_completed = int(sheet.cell_value(row, 4)) if sheet.ncols > 4 and sheet.cell_value(row,
                                                                                                               4) else 0

                    # Bỏ qua dòng trống
                    if not content_production:
                        continue

                    # Kiểm tra xem đã tồn tại record với nội dung sản xuất này chưa
                    existing_stage = self.env['th.course.lpm2.stage'].search([
                        ('th_course_id', '=', self.course_id.id),
                        ('th_content_production', '=', content_production)
                    ], limit=1)

                    # Chuẩn bị dữ liệu để update/create
                    stage_vals = {
                        'th_required_quantity': required_quantity,
                        'th_lecturer_submitted': lecturer_submitted,
                        'th_editing_completed': editing_completed,
                        'th_delivery_completed': delivery_completed,
                    }

                    if existing_stage:
                        # Update record đã tồn tại
                        existing_stage.write(stage_vals)
                        updated_count += 1
                    else:
                        # Tạo record mới
                        stage_vals.update({
                            'th_course_id': self.course_id.id,
                            'th_content_production': content_production,
                        })
                        self.env['th.course.lpm2.stage'].create(stage_vals)
                        imported_count += 1

                except Exception as e:
                    error_rows.append(f"Dòng {row + 1} không đúng định dạng")

            # Thông báo kết quả
            message_parts = []
            if imported_count > 0:
                message_parts.append(f"Tạo mới: {imported_count} dòng")
            if updated_count > 0:
                message_parts.append(f"Cập nhật: {updated_count} dòng")

            if message_parts:
                message = f"Import thành công - {', '.join(message_parts)}."
            else:
                message = "Không có dữ liệu nào được import."

            if error_rows:
                message += f"\n\nCác lỗi:\n" + "\n".join(error_rows)

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Kết quả Import'),
                    'message': message,
                    'type': 'success' if not error_rows else 'warning',
                    'sticky': True,
                }
            }

        except Exception as e:
            raise ValidationError(_('Lỗi khi đọc file Excel: %s') % str(e))
