import datetime
import re

from odoo import models, fields, _
import base64
import xlsxwriter
import xlrd
from io import BytesIO

from odoo.exceptions import ValidationError

import json


class ThUpdateCourseWizard(models.TransientModel):
    _name = 'th.update.course.wizard'
    _description = 'Wizard cập nhật học phần'

    excel_file = fields.Binary('File Excel')
    file_name = fields.Char('File Name')

    def th_download_template(self):
        # tạo file excel mẫu để tải về
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output)

        # Format cho dòng tiêu đề
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D7E4BC',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter'
        })

        # Format cho dữ liệu thường
        data_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter'
        })

        # Format cho dữ liệu ngày tháng
        date_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter',
            'num_format': 'dd/mm/yyyy'
        })

        def setup_sheet(sheet_name, headers):
            """
            Tạo sheet và ghi dòng header.
                :param sheet_name: Tên sheet
                :param headers: Danh sách tiêu đề cột
                :return: worksheet đã được tạo
            """
            sheet = workbook.add_worksheet(sheet_name)
            for col, header in enumerate(headers):
                sheet.write(0, col, header, header_format)
                # Set độ rộng cột tối thiểu 15, nếu header dài thì tăng theo header
                sheet.set_column(col, col, max(len(header) + 5, 15))
            return sheet

        # Header sheet 1: Danh sách học phần
        headers_course = [
            'Mã học phần',
            'Tên học phần',
            'Mã AUM',
            'Số tín chỉ',
            'Tiêu chuẩn sản xuất',
            'Loại',
            'Ngôn ngữ',
            'Phân loại môn',
            'Đơn vị sử dụng',
            'Người phụ trách chính',
            'Ngành học',
            'Ngày bắt đầu sản xuất',
            'Ngày kết thúc sản xuất',
            'Ngày lên môn',
            'Giảng viên phụ trách',
            'Level',
            'Tình trạng giảng viên',
            'Tình trạng sản xuất',
            'Tình trạng thẩm định',
            'Tình trạng in ấn',
            'Người phụ trách phụ',
            'Ngày bắt đầu sản xuất điều chỉnh',
            'Ngày kết thúc sản xuất điều chỉnh',
            'Số Quyết định phê duyệt',
            'Đường dẫn lưu trữ học liệu',
            'Người phụ trách giảng viên',
        ]

        # Header sheet 2: Tiến độ sản xuất
        headers_stage = [
            'Mã học phần',
            'Tên học phần',
            'Mã AUM',
            'Số tín chỉ',
            'Nội dung sản xuất',
            'Số lượng yêu cầu sản xuất',
            'Thực đạt giảng viên gửi',
            'Thực đạt biên tập',
            'Thực đạt bàn giao',
        ]

        # Header sheet 3: Chi tiết học phần
        headers_detail = [
            'Mã học phần',
            'Tên học phần',
            'Mã AUM',
            'Số tín chỉ',
            'Bài',
            'Tên bài',
            'Đầu mục',
            'Tên mục',
        ]

        # Tạo 3 sheet trong file Excel
        sheet_course = setup_sheet('Danh sách học phần', headers_course)
        sheet_stage = setup_sheet('Tiến độ sản xuất', headers_stage)
        sheet_detail = setup_sheet('Chi tiết học phần', headers_detail)

        # Lấy danh sách học phần đang được chọn từ context
        active_ids = self.env.context.get('active_ids', [])
        courses = self.env['th.course.lpm2'].browse(active_ids)

        def get_selection_display(field_name, value):
            """
                Lấy nhãn hiển thị của field selection.
                Ví dụ:
                th_type = 'theory' -> 'Lý thuyết'
            """
            if not value:
                return ''
            field = courses._fields.get(field_name)
            if field and hasattr(field, 'selection'):
                return dict(field.selection).get(value, value)
            return value

        def write_date(sheet, row, col, value):
            """
                Ghi dữ liệu ngày tháng ra Excel theo format dd/mm/yyyy.
                Nếu không có giá trị thì ghi rỗng.
            """
            if value:
                sheet.write_datetime(row, col, value, date_format)
            else:
                sheet.write(row, col, '', data_format)

        def clean_html(value):
            """
                Xóa thẻ HTML khỏi nội dung HTML field.
                Dùng cho trường Tiêu chuẩn sản xuất.
            """
            return re.sub('<[^<]+?>', '', value or '')

        row_course = 1
        row_stage = 1
        row_detail = 1

        for course in courses:
            # ==========================
            # SHEET 1: DANH SÁCH HỌC PHẦN
            # ==========================
            col = 0
            sheet_course.write(row_course, col, course.th_course_code or '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_project_template_id.name if course.th_project_template_id else '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_aum_code or '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_credit or 0, data_format); col += 1
            sheet_course.write(row_course, col, clean_html(course.th_production_standard), data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_type', course.th_type), data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_language', course.th_language), data_format); col += 1
            sheet_course.write(row_course, col, course.th_type_object or '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_origin_id.name if course.th_origin_id else '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_user_id.name if course.th_user_id else '', data_format); col += 1
            sheet_course.write(row_course, col, ', '.join(course.th_major_ids.mapped('name')), data_format); col += 1
            write_date(sheet_course, row_course, col, course.th_production_start_date); col += 1
            write_date(sheet_course, row_course, col, course.th_production_end_date); col += 1
            write_date(sheet_course, row_course, col, course.th_opening_date); col += 1
            sheet_course.write(row_course, col, course.th_lecturer_id.name if course.th_lecturer_id else '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_level_production_id.th_level_code if course.th_level_production_id else '', data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_lecturer_status', course.th_lecturer_status), data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_production_status', course.th_production_status), data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_evaluation_status', course.th_evaluation_status), data_format); col += 1
            sheet_course.write(row_course, col, get_selection_display('th_printing_status', course.th_printing_status), data_format); col += 1
            sheet_course.write(row_course, col, ', '.join(course.th_support_user_ids.mapped('name')), data_format); col += 1
            write_date(sheet_course, row_course, col, course.th_adjusted_production_start_date); col += 1
            write_date(sheet_course, row_course, col, course.th_adjusted_production_end_date); col += 1
            sheet_course.write(row_course, col, course.th_approval_decision_number or '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_learning_material_storage_path or '', data_format); col += 1
            sheet_course.write(row_course, col, course.th_lecturer_responsible_id.name if course.th_lecturer_responsible_id else '', data_format)

            row_course += 1

            # ==========================
            # SHEET 2: TIẾN ĐỘ SẢN XUẤT
            # ==========================
            for stage in course.th_stage_ids:
                values = [
                    course.th_course_code or '',
                    course.th_project_template_id.name if course.th_project_template_id else '',
                    course.th_aum_code or '',
                    course.th_credit or 0,
                    stage.th_content_production or '',
                    stage.th_required_quantity or 0,
                    stage.th_lecturer_submitted or 0,
                    stage.th_editing_completed or 0,
                    stage.th_delivery_completed or 0,
                ]
                for col, value in enumerate(values):
                    sheet_stage.write(row_stage, col, value, data_format)
                row_stage += 1

            # ==========================
            # SHEET 3: CHI TIẾT HỌC PHẦN
            # ==========================
            for detail in course.th_course_detail_ids:
                values = [
                    course.th_course_code or '',
                    course.th_project_template_id.name if course.th_project_template_id else '',
                    course.th_aum_code or '',
                    course.th_credit or 0,
                    detail.th_lesson_number or '',
                    detail.th_lesson_name or '',
                    detail.th_section_number or '',
                    detail.th_section_name or '',
                ]
                for col, value in enumerate(values):
                    if col in [4, 6]:  # Bài, Đầu mục
                        sheet_detail.write_string(row_detail, col, str(value or ''), data_format)
                    else:
                        sheet_detail.write(row_detail, col, value, data_format)
                row_detail += 1

        # Đóng workbook để ghi dữ liệu vào output
        workbook.close()
        excel_data = output.getvalue()

        # Tạo attachment trong Odoo để người dùng tải file về
        attachment = self.env['ir.attachment'].create({
            'name': 'template_danh_sach_hoc_phan_dai_han.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(excel_data),
            'res_model': 'th.update.course.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        })

        # trả về action để tải file về
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'self',
        }

    # chuyển đổi định dạng ngày tháng từ file Excel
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

    # chuyển đổi giá trị hiển thị trở lại giá trị selection
    def _th_get_selection_value(self, field_name, display_value):
        if not display_value or display_value == '':
            return False

        # đinh nghĩa các mapping cho các trường selection
        selection_mappings = {
            'th_type': {
                'Lý thuyết': 'theory',
                'Thực hành': 'practice',
                'Đồ án': 'project'
            },
            'th_language': {
                'Tiếng Việt': 'vietnamese',
                'Tiếng Anh': 'english'
            },
            'th_lecturer_status': {
                'Đã có': 'available',
                'Chưa có': 'not_available'
            },
            'th_production_status': {
                'Chưa sản xuất': 'not_started',
                'Đang sản xuất': 'in_progress',
                'Đã sản xuất': 'done'
            },
            'th_evaluation_status': {
                'Chưa gửi': 'not_sent',
                'Đang thẩm định lần 1': 'evaluating_round_1',
                'Đang thẩm định lần 2': 'evaluating_round_2',
                'Đã phê duyệt': 'approved',
                'Đã có quyết định phê duyệt': 'decision_approved',
            },
            'th_printing_status': {
                'Chưa in': 'not_printed',
                'Đã in': 'printed',
                'Bàn giao trường': 'delivered_school',
                'Bàn giao kế toán': 'delivered_accounting'
            }
        }

        mapping = selection_mappings.get(field_name, {})
        return mapping.get(display_value, display_value)

    # tìm kiếm bản ghi Many2one dựa trên tên
    def _th_find_many2one_record(self, model_name, name_value):
        if not name_value or name_value == '':
            return False

        try:
            record = self.env[model_name].search([('name', '=', name_value)], limit=1)
            return record.id if record else False
        except:
            return False
            
    def _th_get_cell_text(self, sheet, row, col):
        """
        Đọc cell Excel và trả về dạng text ổn định.
        Dùng cho các cột mã/đánh số như: Bài, Đầu mục.
        """
        if col >= sheet.ncols:
            return ""

        cell = sheet.cell(row, col)
        value = cell.value

        if value in (None, ""):
            return ""

        # Nếu Excel đọc là số
        if cell.ctype == xlrd.XL_CELL_NUMBER:
            # 1.0 -> 1
            if float(value).is_integer():
                return str(int(value))

            # 2.1 -> 2.1
            return str(value).rstrip("0").rstrip(".")

        return str(value).strip()

    def th_update_courses(self):
        if not self.excel_file:
            return {'type': 'ir.actions.act_window_close'}

        try:
            # Read Excel file
            workbook = xlrd.open_workbook(file_contents=base64.b64decode(self.excel_file))
            sheet = workbook.sheet_by_index(0)

            # Define column mapping (based on download template headers)
            column_mapping = {
                0: 'th_course_code',  # Mã học phần (not updated)
                1: 'th_project_template_id',  # Tên học phần (read-only - not updated)
                2: 'th_aum_code',  # Mã AUM (read-only - not updated)
                3: 'th_credit',  # Số tín chỉ
                4: 'th_production_standard',  # Tiêu chuẩn sản xuất
                5: 'th_type',  # Loại
                6: 'th_language',  # Ngôn ngữ
                7: 'th_type_object',  # Phân loại môn
                8: 'th_origin_id',  # Đơn vị sử dụng
                9: 'th_user_id',  # Người phụ trách
                10: 'th_major_ids',  # Ngành học
                11: 'th_production_start_date',  # Ngày bắt đầu sản xuất
                12: 'th_production_end_date',  # Ngày kết thúc sản xuất
                13: 'th_opening_date',  # Ngày lên môn
                14: 'th_lecturer_id',  # Giảng viên phụ trách
                15: 'th_level_production_id',  # Level
                16: 'th_lecturer_status',  # Tình trạng giảng viên
                17: 'th_production_status',  # Tình trạng sản xuất
                18: 'th_evaluation_status',  # Tình trạng thẩm định
                19: 'th_printing_status',  # Tình trạng in ấn
                20: 'th_support_user_ids',  # Người phụ trách phụ
                21: 'th_adjusted_production_start_date',  # Ngày bắt đầu sản xuất điều chỉnh
                22: 'th_adjusted_production_end_date',  # Ngày kết thúc sản xuất điều chỉnh
                23: 'th_approval_decision_number',  # Số Quyết định phê duyệt
                24: 'th_learning_material_storage_path',  # Đường dẫn lưu trữ học liệu
                25: 'th_lecturer_responsible_id',  # Người phụ trách giảng viên
            }

            # các trường này sẽ không được cập nhật từ file Excel
            readonly_fields = {'th_course_code', 'th_project_template_id', 'th_aum_code'}

            updated_count = 0
            error_rows = []

            # bỏ qua dòng tiêu đề
            for row in range(1, sheet.nrows):
                try:
                    # lấy mã học phần để xác định
                    course_code = sheet.cell_value(row, 0)
                    if not course_code:
                        continue

                    # tìm kiếm bản ghi học phần dựa trên mã học phần
                    course = self.env['th.course.lpm2'].search([('th_course_code', '=', course_code)], limit=1)
                    if not course:
                        error_rows.append(f"Dòng {row + 1} của sheet Danh sách học phần: Không tìm thấy học phần với mã '{course_code}'")
                        continue

                    update_vals = {}

                    # truy câp từng cột trong dòng và cập nhật giá trị tương ứng
                    for col, field_name in column_mapping.items():
                        if field_name in readonly_fields:
                            continue

                        try:
                            cell_value = sheet.cell_value(row, col) if col < sheet.ncols else ''

                            # Handle different field types
                            if field_name == 'th_credit':
                                if cell_value and cell_value != '':
                                    credit = int(float(cell_value))
                                    if credit <= 0:
                                        error_rows.append(f"Dòng {row + 1} của sheet Danh sách học phần: Số tín chỉ phải lớn hơn 0")
                                        update_vals = {}
                                        break
                                    update_vals[field_name] = int(float(cell_value))
                            elif field_name == 'th_production_standard':
                                # Handle HTML field
                                if cell_value and cell_value != '':
                                    update_vals[field_name] = str(cell_value)
                            elif field_name in ['th_production_start_date', 'th_production_end_date',
                                                'th_opening_date']:
                                parsed_date = self._th_parse_date(cell_value)
                                if parsed_date is not False:
                                    update_vals[field_name] = parsed_date

                            elif field_name == 'th_lecturer_id':
                                lecturer_id = self._th_find_many2one_record('res.partner', cell_value)
                                if lecturer_id:
                                    update_vals[field_name] = lecturer_id

                            elif field_name == 'th_level_production_id':
                                if cell_value and cell_value != '':
                                    level_record = self.env['th.level.production'].search(
                                        [('th_level_code', '=', cell_value)], limit=1)
                                    if level_record:
                                        update_vals[field_name] = level_record.id
                            elif field_name in ['th_type', 'th_language']:
                                selection_value = self._th_get_selection_value(field_name, cell_value)
                                if selection_value:
                                    update_vals[field_name] = selection_value

                            elif field_name == 'th_origin_id':
                                origin_id = self._th_find_many2one_record('th.origin', cell_value)
                                if origin_id:
                                    update_vals[field_name] = origin_id

                            elif field_name == 'th_user_id':
                                # Cập nhật người phụ trách chính theo tên
                                if cell_value and cell_value.strip():
                                    # Lấy tên user cần import
                                    user_name = cell_value.strip()
                                    # Lấy đội nhóm phụ trách có thể chọn
                                    domain = json.loads(course.th_support_user_ids_domain or '[]')
                                    select_user_id = self.env['res.users'].sudo().search([
                                        *domain, ("name", "=", user_name)
                                    ]).id
                                # Nếu tìm thấy thì cập nhật
                                if select_user_id:
                                    update_vals[field_name] = select_user_id
                                else:
                                    error_rows.append(f"Dòng {row + 1} của sheet Danh sách học phần: Không thể gán người phụ trách chính vì không tìm thấy trong danh sách lựa chọn")
                                    update_vals = {}
                                    break

                            elif field_name == 'th_major_ids':
                                if cell_value and cell_value.strip():
                                    major_names = [name.strip() for name in str(cell_value).split(',')]
                                    major_ids = []
                                    for major_name in major_names:
                                        if major_name:
                                            major_record = self.env['th.major'].search([('name', '=', major_name)],
                                                                                       limit=1)
                                            if major_record:
                                                major_ids.append(major_record.id)
                                    if major_ids:
                                        update_vals[field_name] = [(6, 0, major_ids)]

                            elif field_name in ['th_lecturer_status', 'th_production_status', 'th_evaluation_status',
                                                'th_printing_status']:
                                selection_value = self._th_get_selection_value(field_name, cell_value)
                                if selection_value:
                                    update_vals[field_name] = selection_value

                            elif field_name == 'th_type_object':
                                # Cập nhật phân loại môn
                                if cell_value and cell_value != '':
                                    update_vals[field_name] = str(cell_value)

                            elif field_name == 'th_support_user_ids':
                                # Cập nhật danh sách người phụ trách phụ theo tên
                                if cell_value and cell_value.strip():
                                    # Lấy danh sách tên user cần import
                                    user_names = [name.strip() for name in str(cell_value).split(',') if name.strip()]
                                    # Lấy đội nhóm phụ trách có thể chọn
                                    domain = json.loads(course.th_support_user_ids_domain or '[]')
                                    select_user_ids = self.env['res.users'].sudo().search([
                                        *domain, ("name", "in", user_names)
                                    ]).ids
                                    # Nếu có danh sách user để chọn thì kiểm tra trong Import có user cần chọn không
                                    if select_user_ids:
                                        update_vals[field_name] = [(6, 0, select_user_ids)]
                                    else:
                                        error_rows.append(f"Dòng {row + 1} của sheet Danh sách học phần: Không thể gán người phụ trách phụ vì không tìm thấy trong danh sách lựa chọn")
                                        update_vals = {}
                                        break

                            elif field_name in ['th_adjusted_production_start_date', 'th_adjusted_production_end_date']:
                                # Cập nhật ngày sản xuất điều chỉnh
                                adjusted_production_date = self._th_parse_date(cell_value)
                                if adjusted_production_date is not False:
                                    update_vals[field_name] = adjusted_production_date

                            elif field_name == 'th_approval_decision_number':
                                # Cập nhật số quyết định phê duyệt
                                if cell_value and cell_value != '':
                                    approval_decision_number = int(cell_value)
                                    if approval_decision_number <= 0:
                                        error_rows.append(f"Dòng {row + 1} của sheet Danh sách học phần: Số quyết định phê duyệt phải lớn hơn 0")
                                        update_vals = {}
                                        break
                                    update_vals[field_name] = approval_decision_number

                            elif field_name == 'th_learning_material_storage_path':
                                # Cập nhật đường dẫn lưu trữ học liệu
                                if cell_value and cell_value != '':
                                    update_vals[field_name] = str(cell_value)

                            elif field_name == 'th_lecturer_responsible_id':
                                # Cập nhật người phụ trách giảng viên
                                lecturer_responsible_id = self._th_find_many2one_record('res.users', cell_value)
                                if lecturer_responsible_id:
                                    update_vals[field_name] = lecturer_responsible_id

                        except Exception as field_error:
                            error_rows.append(f"Dòng {row + 1}, cột {col + 1} của sheet Danh sách học phần: Lỗi xử lý trường không đúng định dạng")

                    # Update the course if there are values to update
                    if update_vals:
                        course.write(update_vals)
                        updated_count += 1

                except Exception as row_error:
                    error_rows.append(f"Dòng {row + 1} sheet Danh sách học phần không đúng định dạng ({row_error})")

            stage_updated_count = self._th_update_stage_sheet(workbook, error_rows)
            detail_updated_count = self._th_update_detail_sheet(workbook, error_rows)

            message = (
                f"Đã cập nhật thành công {updated_count} học phần.\n"
                f"Đã cập nhật/tạo {stage_updated_count} dòng tiến độ sản xuất.\n"
                f"Đã cập nhật/tạo {detail_updated_count} dòng chi tiết học phần."
            )
            if error_rows:
                message += f"\n\nCác lỗi gặp phải:\n" + "\n".join(error_rows[:10])  # Show first 10 errors
                if len(error_rows) > 10:
                    message += f"\n... và {len(error_rows) - 10} lỗi khác."

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Kết quả cập nhật'),
                    'message': message,
                    'type': 'success' if not error_rows else 'warning',
                    'sticky': True,
                }
            }

        except Exception as e:
            raise ValidationError(_('Lỗi khi xử lý file: %s') % str(e))

    # Hàm tìm học phần theo mã học phần
    def _th_find_course_by_code(self, course_code):
        if not course_code:
            return False

        return self.env['th.course.lpm2'].search([
            ('th_course_code', '=', str(course_code).strip())
        ], limit=1)

    # Hàm update Tab Tiến độ sản xuất trong Sheet
    def _th_update_stage_sheet(self, workbook, error_rows):
        if workbook.nsheets < 2:
            return 0

        sheet = workbook.sheet_by_index(1)
        updated_count = 0

        for row in range(1, sheet.nrows):
            try:
                # Lấy nội dung cột mã học phần, nếu không có thì bỏ qua
                course_code = sheet.cell_value(row, 0)
                if not course_code:
                    continue
                
                # Tìm học phần theo mã học phần, nếu không có hiện lỗi và bỏ qua
                course = self._th_find_course_by_code(course_code)
                if not course:
                    error_rows.append(f"Dòng {row + 1} sheet Tiến độ sản xuất: Không tìm thấy học phần '{course_code}'")
                    continue
                
                # Lấy nội dung cột nội dung sản xuất, nếu không có thì hiện lỗi bỏ qua
                content = str(sheet.cell_value(row, 4)).strip()
                if not content:
                    error_rows.append(f"Dòng {row + 1} sheet Tiến độ sản xuất: Thiếu nội dung sản xuất")
                    continue
                
                # Tìm tiến độ sản xuất theo học phần và nội dung sản xuất
                stage = self.env['th.course.lpm2.stage'].search([
                    ('th_course_id', '=', course.id),
                    ('th_content_production', '=', content),
                ], limit=1)

                vals = {
                    'th_course_id': course.id,
                    'th_content_production': content,
                }

                # Lấy giá trị của các cột Số lượng yêu cầu sản xuất, Thực đạt giảng viên gửi, Thực đạt biên tập, Thực đạt bàn giao
                if sheet.ncols > 5 and sheet.cell_value(row, 5) != '':
                    vals['th_required_quantity'] = int(float(sheet.cell_value(row, 5)))

                if sheet.ncols > 6 and sheet.cell_value(row, 6) != '':
                    vals['th_lecturer_submitted'] = int(float(sheet.cell_value(row, 6)))

                if sheet.ncols > 7 and sheet.cell_value(row, 7) != '':
                    vals['th_editing_completed'] = int(float(sheet.cell_value(row, 7)))

                if sheet.ncols > 8 and sheet.cell_value(row, 8) != '':
                    vals['th_delivery_completed'] = int(float(sheet.cell_value(row, 8)))

                # Nếu tìm được tiến độ thì cập nhật, không thì tạo mới
                if stage:
                    stage.write(vals)
                else:
                    self.env['th.course.lpm2.stage'].create(vals)

                updated_count += 1

            except Exception as e:
                error_rows.append(f"Dòng {row + 1} sheet Tiến độ sản xuất: Lỗi xử lý dữ liệu")

        return updated_count

    # Hàm update Tab Chi tiết học phần trong Sheet
    def _th_update_detail_sheet(self, workbook, error_rows):
        if workbook.nsheets < 3:
            return 0

        sheet = workbook.sheet_by_index(2)
        updated_count = 0

        for row in range(1, sheet.nrows):
            try:
                # Lấy nội dung cột mã học phần, nếu không có thì bỏ qua
                course_code = sheet.cell_value(row, 0)
                if not course_code:
                    continue
                
                # Tìm học phần theo mã học phần, nếu không có hiện lỗi và bỏ qua
                course = self._th_find_course_by_code(course_code)
                if not course:
                    error_rows.append(f"Dòng {row + 1} sheet Chi tiết học phần: Không tìm thấy học phần '{course_code}'")
                    continue

                # Lấy giá trị các cột Bài, Tên bài, Đầu mục, Tên mục
                lesson_number = self._th_get_cell_text(sheet, row, 4)
                lesson_name = self._th_get_cell_text(sheet, row, 5)
                section_number = self._th_get_cell_text(sheet, row, 6)
                section_name = self._th_get_cell_text(sheet, row, 7)

                # Nếu tất cả cột không có giá trị thì bỏ qua
                if not lesson_number and not lesson_name and not section_number and not section_name:
                    continue
                
                # Tìm Chi tiết học phần theo học phần, bài và đầu mục
                detail = self.env['th.course.lpm2.detail'].search([
                    ('th_course_lpm2_id', '=', course.id),
                    ('th_lesson_number', '=', lesson_number),
                    ('th_section_number', '=', section_number),
                ], limit=1)

                vals = {
                    'th_course_lpm2_id': course.id,
                    'th_lesson_number': lesson_number,
                    'th_lesson_name': lesson_name,
                    'th_section_number': section_number,
                    'th_section_name': section_name,
                }

                # Nếu tìm được chi tiết học phần thì cập nhật, không thì tạo mới
                if detail:
                    detail.write(vals)
                else:
                    self.env['th.course.lpm2.detail'].create(vals)

                updated_count += 1

            except Exception:
                error_rows.append(f"Dòng {row + 1} sheet Chi tiết học phần: Lỗi xử lý dữ liệu")

        return updated_count

