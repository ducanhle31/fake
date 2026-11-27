import base64
import xlsxwriter
import xlrd
from io import BytesIO
from datetime import datetime

from odoo import models, fields, _
from odoo.exceptions import ValidationError

class ThProductionStageShortWizard(models.TransientModel):
    _name = 'th.production.stage.short.wizard'
    _description = 'Wizard Import/Export Tiến độ sản xuất khóa học'

    excel_file = fields.Binary('File Excel')
    file_name = fields.Char('Tên file')
    course_id = fields.Many2one('th.course.lpm2', string='Khóa học')

    # Export tiến độ sản xuất ra file Excel
    def th_export_production_stage(self):
        if not self.course_id:
            raise ValidationError(_('Vui lòng chọn khóa học để export'))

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

        # Headers cho tiến độ sản xuất khóa học
        headers = [
            'Giai đoạn',
            'Kế hoạch tháng',
            'Thời gian bắt đầu',
            'Kế hoạch hoàn thành',
            'Ngày hoàn thành thực tế',
            'Người phụ trách',
            'Tình trạng',
        ]

        # Viết headers
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
            worksheet.set_column(col, col, 25)  # Set column width

        # Viết dữ liệu tiến độ sản xuất
        stages = self.course_id.th_stage_ids
        for row, stage in enumerate(stages, 1):
            worksheet.write(row, 0, dict(stage._fields['th_stage'].selection).get(stage.th_stage, '') if stage.th_stage else '', data_format)
            worksheet.write(row, 1, stage.th_plan_month or '', data_format)
            worksheet.write(row, 2, stage.th_start_date.strftime('%d/%m/%Y') if stage.th_start_date else '', data_format)
            worksheet.write(row, 3, stage.th_plan_finish_date.strftime('%d/%m/%Y') if stage.th_plan_finish_date else '', data_format)
            worksheet.write(row, 4, stage.th_actual_finish_date.strftime('%d/%m/%Y') if stage.th_actual_finish_date else '', data_format)
            worksheet.write(row, 5, stage.th_responsible_id.name if stage.th_responsible_id else '', data_format)
            worksheet.write(row, 6, dict(stage._fields['th_status'].selection).get(stage.th_status, '') if stage.th_status else '', data_format)

        workbook.close()
        excel_data = output.getvalue()

        # Tạo attachment để download
        filename = f'tien_do_san_xuat_khoa_hoc_{self.course_id.th_course_code}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(excel_data),
            'res_model': 'th.production.stage.short.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    # Chuyển đổi định dạng ngày tháng từ file Excel
    def _th_parse_date(self, date_value):
        if not date_value or date_value == '':
            return False
        try:
            # Handle different date formats
            if isinstance(date_value, str):
                # Try DD/MM/YYYY format first
                try:
                    return datetime.strptime(date_value, '%d/%m/%Y').date()
                except ValueError:
                    # Try other common formats
                    for fmt in ['%Y-%m-%d', '%d-%m-%Y', '%m/%d/%Y']:
                        try:
                            return datetime.strptime(date_value, fmt).date()
                        except ValueError:
                            continue
            elif isinstance(date_value, float):
                # Excel date as float (days since 1900-01-01)
                from xlrd.xldate import xldate_as_datetime
                return xldate_as_datetime(date_value, 0).date()
        except:
            pass
        return False

    # Chuyển đổi giá trị hiển thị trở lại giá trị selection
    def _th_get_selection_value(self, field_name, display_value):
        if not display_value or display_value == '':
            return False

        # Mapping cho các trường selection của tiến độ sản xuất khóa học
        selection_mappings = {
            'th_stage': {
                'Sản xuất nội dung': 'content',
                'Quay khóa học': 'recording',
                'Biên tập': 'editing',
                'Xuất bản': 'publishing',
            },
            'th_status': {
                'Chưa bắt đầu': 'not_started',
                'Đang thực hiện': 'in_progress',
                'Hoàn thành': 'done',
            }
        }

        mapping = selection_mappings.get(field_name, {})
        return mapping.get(display_value, display_value)

    # Import tiến độ sản xuất từ file Excel
    def th_import_production_stage(self):
        if not self.excel_file:
            raise ValidationError(_('Vui lòng chọn file Excel để import'))

        if not self.course_id:
            raise ValidationError(_('Vui lòng chọn khóa học để import'))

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

            # Bỏ qua dòng tiêu đề
            for row in range(1, sheet.nrows):
                try:
                    # Đọc dữ liệu từ các cột
                    stage_value = sheet.cell_value(row, 0) if sheet.ncols > 0 else ''
                    plan_month = sheet.cell_value(row, 1) if sheet.ncols > 1 else ''
                    start_date = sheet.cell_value(row, 2) if sheet.ncols > 2 else ''
                    plan_finish_date = sheet.cell_value(row, 3) if sheet.ncols > 3 else ''
                    actual_finish_date = sheet.cell_value(row, 4) if sheet.ncols > 4 else ''
                    responsible_name = sheet.cell_value(row, 5) if sheet.ncols > 5 else ''
                    status_value = sheet.cell_value(row, 6) if sheet.ncols > 6 else ''

                    # Bỏ qua dòng trống
                    if not stage_value:
                        continue

                    # Chuyển đổi giá trị selection
                    stage_code = self._th_get_selection_value('th_stage', stage_value)
                    status_code = self._th_get_selection_value('th_status', status_value)

                    # Tìm người phụ trách
                    responsible_id = False
                    if responsible_name:
                        responsible = self.env['res.users'].search([('name', '=', responsible_name)], limit=1)
                        if responsible:
                            responsible_id = responsible.id

                    # Kiểm tra xem đã tồn tại record với giai đoạn này chưa
                    existing_stage = self.env['th.course.lpm2.stage'].search([
                        ('th_course_id', '=', self.course_id.id),
                        ('th_stage', '=', stage_code)
                    ], limit=1)

                    # Chuẩn bị dữ liệu để update/create
                    stage_vals = {
                        'th_plan_month': plan_month,
                        'th_start_date': self._th_parse_date(start_date),
                        'th_plan_finish_date': self._th_parse_date(plan_finish_date),
                        'th_actual_finish_date': self._th_parse_date(actual_finish_date),
                        'th_responsible_id': responsible_id,
                        'th_status': status_code,
                    }

                    if existing_stage:
                        # Update record đã tồn tại
                        existing_stage.write(stage_vals)
                        updated_count += 1
                    else:
                        # Tạo record mới
                        stage_vals.update({
                            'th_course_id': self.course_id.id,
                            'th_stage': stage_code,
                        })
                        self.env['th.course.lpm2.stage'].create(stage_vals)
                        imported_count += 1

                except Exception as e:
                    error_rows.append(f"Dòng {row + 1}: {str(e)}")

            # Hiển thị kết quả
            message = f"Import thành công: {imported_count} bản ghi mới, {updated_count} bản ghi cập nhật."
            if error_rows:
                message += f"\n\nCác lỗi gặp phải:\n" + "\n".join(error_rows[:5])
                if len(error_rows) > 5:
                    message += f"\n... và {len(error_rows) - 5} lỗi khác."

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
            raise ValidationError(_('Lỗi khi xử lý file Excel: %s') % str(e))
