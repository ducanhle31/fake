import datetime
import re

from odoo import models, fields, _
import base64
import xlsxwriter
import xlrd
from io import BytesIO
import json
import pytz

from odoo.exceptions import ValidationError


class ThUpdateCourseShortWizard(models.TransientModel):
    _name = 'th.update.course.short.wizard'
    _description = 'Wizard cập nhật khóa học'

    excel_file = fields.Binary('File Excel')
    file_name = fields.Char('File Name')

    def th_download_template(self):
        # Khởi tạo file Excel
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        # =========================
        # Format Excel
        # =========================
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D7E4BC',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'text_wrap': True,
        })

        data_format = workbook.add_format({
            'border': 1,
            'align': 'left',
            'valign': 'vcenter',
            'text_wrap': True,
        })

        number_format = workbook.add_format({
            'border': 1,
            'align': 'right',
            'valign': 'vcenter',
        })

        date_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'num_format': 'dd/mm/yyyy',
        })

        datetime_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'num_format': 'dd/mm/yyyy hh:mm:ss',
        })

        text_datetime_format = workbook.add_format({
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'num_format': '@',
        })

        # Xóa HTML trong trường Html
        def _clean_html(value):
            return re.sub('<[^<]+?>', '', value) if value else ''

        # Lấy label hiển thị của field selection
        def _display_selection(record, field_name):
            value = record[field_name]
            if not value:
                return ''

            field = record._fields.get(field_name)
            if field and getattr(field, 'selection', None):
                selection = field.selection
                if callable(selection):
                    selection = selection(record.env[record._name])
                return dict(selection).get(value, value)

            return value

        # Ghi cell theo đúng kiểu dữ liệu
        def _write_cell(sheet, row, col, value):
            # Ghi cell theo đúng kiểu dữ liệu
            if value is None or value is False:
                sheet.write(row, col, '', data_format)

            elif isinstance(value, datetime.datetime):
                # Convert UTC của Odoo về timezone người dùng và giữ đủ giờ:phút:giây
                local_datetime = fields.Datetime.context_timestamp(self, value).replace(tzinfo=None)
                sheet.write_datetime(row, col, local_datetime, datetime_format)

            elif isinstance(value, datetime.date):
                sheet.write_datetime(
                    row,
                    col,
                    datetime.datetime.combine(value, datetime.time()),
                    date_format
                )

            elif isinstance(value, (int, float)):
                sheet.write_number(row, col, value, number_format)

            else:
                sheet.write(row, col, value, data_format)

        # Thiết lập header, độ rộng cột, freeze và filter
        def _setup_sheet(sheet, headers, widths=None):
            for col, header in enumerate(headers):
                sheet.write(0, col, header, header_format)
                width = widths[col] if widths and col < len(widths) else max(len(header) + 5, 15)
                sheet.set_column(col, col, width)

            sheet.freeze_panes(1, 0)
            sheet.autofilter(0, 0, 0, len(headers) - 1)

        # Lấy tên khóa học
        def _course_name(course):
            return course.th_project_template_id.name if course.th_project_template_id else ''

        # Lấy giảng viên phụ trách từ th_lecturer_id
        def _lecturer_name(course):
            return course.th_lecturer_id.name if course.th_lecturer_id else ''

        # Format datetime thành text để Excel không tự đổi AM/PM
        def _datetime_text(value):
            if not value:
                return ''

            local_datetime = fields.Datetime.context_timestamp(self, value).replace(tzinfo=None)
            return local_datetime.strftime('%d/%m/%Y %H:%M:%S')

        # Lấy danh sách khóa học đang chọn
        active_ids = self.env.context.get('active_ids', [])
        courses = self.env['th.course.lpm2'].browse(active_ids)

        # =========================
        # Sheet 1: Danh sách khóa học
        # =========================
        sheet_course = workbook.add_worksheet('Danh sách khóa học')

        course_headers = [
            'Mã khóa học',
            'Tên khóa học',
            'Dòng giải pháp',
            'Bộ môn',
            'Chuyên đề',
            'Đơn vị sử dụng',
            'Loại',
            'Người phụ trách',
            'Khóa học được đề xuất sản xuất',
            'Tình trạng giảng viên',
            'Quay khóa học',
            'Sản xuất nội dung',
            'Biên tập',
            'Xuất bản',
            'Level',
            'Tiêu chuẩn sản xuất',
            'Giảng viên phụ trách',
            'Phân loại định mức',
            'Ngày duyệt kịch bản',
            'Khai thác',
            'Đường dẫn lưu trữ dữ liệu',
        ]

        _setup_sheet(
            sheet_course,
            course_headers,
            [16, 45, 22, 22, 22, 18, 16, 24, 30, 22,
            20, 20, 18, 18, 14, 60, 24, 22, 22, 18, 35]
        )

        for row, course in enumerate(courses, 1):
            values = [
                course.th_course_code or '',
                _course_name(course),
                course.th_solution_line or '',
                course.th_subject or '',
                course.th_topic or '',
                course.th_origin_id.name if course.th_origin_id else '',
                _display_selection(course, 'th_type'),
                course.th_user_id.name if course.th_user_id else '',
                _display_selection(course, 'th_production_proposed'),
                _display_selection(course, 'th_lecturer_status'),
                _display_selection(course, 'th_course_recording'),
                _display_selection(course, 'th_content_production_status'),
                _display_selection(course, 'th_editing'),
                _display_selection(course, 'th_publishing'),
                course.th_level_production_id.th_level_code if course.th_level_production_id else '',
                _clean_html(course.th_production_standard),
                _lecturer_name(course),
                course.th_standard_classified or '',
                _datetime_text(course.th_script_approval_date),
                _display_selection(course, 'th_exploit'),
                course.th_file_path or '',
            ]

            for col, value in enumerate(values):
                if col == 18:
                    # Ghi Ngày duyệt kịch bản dạng text, tránh Excel tự đổi AM/PM
                    sheet_course.write_string(row, col, value or '', text_datetime_format)
                else:
                    _write_cell(sheet_course, row, col, value)

        # =========================
        # Sheet 2: Sản xuất nội dung
        # =========================
        sheet_content = workbook.add_worksheet('Sản xuất nội dung')

        content_headers = [
            'Mã khóa học',
            'Tên khóa học',
            'Nội dung sản xuất',
            'Số lượng yêu cầu sản xuất',
            'Thực đạt giảng viên gửi',
            'Thực đạt biên tập',
            'Thực đạt bàn giao',
            'Phát sinh ngày',
        ]

        _setup_sheet(
            sheet_content,
            content_headers,
            [16, 45, 28, 26, 24, 20, 20, 16]
        )

        row = 1
        for course in courses:
            for stage in course.th_content_stage_ids:
                values = [
                    course.th_course_code or '',
                    _course_name(course),
                    stage.th_content_production or '',
                    stage.th_required_quantity,
                    stage.th_lecturer_submitted,
                    stage.th_editing_completed,
                    stage.th_delivery_completed,
                    stage.th_daily_quantity,
                ]

                for col, value in enumerate(values):
                    _write_cell(sheet_content, row, col, value)
                row += 1

        # =========================
        # Sheet 3: Quay khóa học
        # =========================
        sheet_recording = workbook.add_worksheet('Quay khóa học')

        recording_headers = [
            'Mã khóa học',
            'Tên khóa học',
            'Chương | Bài',
            'Số lượng yêu cầu sản xuất',
            'Thực đạt quay',
            'Thực đạt biên tập',
            'Thực đạt bàn giao biên tập',
            'Tổng thời gian video',
            'Phát sinh ngày',
        ]

        _setup_sheet(
            sheet_recording,
            recording_headers,
            [16, 45, 24, 26, 18, 20, 28, 24, 16]
        )

        row = 1
        for course in courses:
            for stage in course.th_recording_stage_ids:
                values = [
                    course.th_course_code or '',
                    _course_name(course),
                    stage.th_content_production or '',
                    stage.th_required_quantity,
                    stage.th_recording_completed,
                    stage.th_editing_completed,
                    stage.th_delivery_completed,
                    stage.th_total_video_duration,
                    stage.th_daily_quantity,
                ]

                for col, value in enumerate(values):
                    _write_cell(sheet_recording, row, col, value)
                row += 1

        # =========================
        # Sheet 4: Biên tập khóa học
        # =========================
        sheet_editing = workbook.add_worksheet('Biên tập khóa học')

        editing_headers = [
            'Mã khóa học',
            'Tên khóa học',
            'Nội dung sản xuất',
            'Số lượng yêu cầu sản xuất',
            'Số lượng kế hoạch tuần',
            'Thực đạt biên tập',
            'Thực đạt bàn giao',
            'Phát sinh ngày',
        ]

        _setup_sheet(
            sheet_editing,
            editing_headers,
            [16, 45, 28, 26, 24, 20, 20, 16]
        )

        row = 1
        for course in courses:
            for stage in course.th_editing_stage_ids:
                values = [
                    course.th_course_code or '',
                    _course_name(course),
                    stage.th_content_production or '',
                    stage.th_required_quantity,
                    stage.th_week_plan_qty,
                    stage.th_editing_completed,
                    stage.th_delivery_completed,
                    stage.th_daily_quantity,
                ]

                for col, value in enumerate(values):
                    _write_cell(sheet_editing, row, col, value)
                row += 1

        # Đóng workbook và tạo file tải xuống
        workbook.close()
        excel_data = output.getvalue()
        output.close()

        attachment = self.env['ir.attachment'].create({
            'name': 'ngan_han.template_danh_sach_hoc_phan.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(excel_data),
            'res_model': 'th.update.course.short.wizard',
            'res_id': self.id,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }

    # chuyển đổi giá trị hiển thị trở lại giá trị selection
    def _th_get_selection_value(self, field_name, display_value):
        if not display_value or display_value == '':
            return False

        # đinh nghĩa các mapping cho các trường selection của khóa học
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
            'th_object_type': {
                'Cơ sở': 'base',
                'Chuyên ngành': 'specialized',
                'Đại cương': 'outline',
                'Thực tập': 'internship',
                'Đề án,đồ án': 'project',
                'Thực tập - rèn luyện': 'practice'
            },
            'th_production_proposed': {
                'Đã duyệt': 'approved',
                'Không duyệt': 'not_approved',
                'Chưa xử lí': 'pending'
            },
            'th_lecturer_status': {
                'Đã có': 'available',
                'Chưa có': 'not_available'
            },
            'th_course_recording': {
                'Đã được duyệt': 'approved',
                'Chưa được duyệt': 'not_approved',
                'Chưa xử lý': 'pending'
            },
            'th_content_production_status': {
                'Đã duyệt': 'approved',
                'Chưa được duyệt': 'not_approved',
                'Chưa xử lý': 'pending'
            },
            'th_editing': {
                'Đã được duyệt': 'approved',
                'Chưa được duyệt': 'not_approved',
                'Chưa xử lý': 'pending'
            },
            'th_publishing': {
                'Đã hoàn thành': 'done',
                'Chưa hoàn thành': 'not_done',
                'Chưa xử lý': 'pending'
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

    def th_update_courses(self):
        if not self.excel_file:
            return {'type': 'ir.actions.act_window_close'}

        try:
            # Đọc file Excel người dùng upload
            workbook = xlrd.open_workbook(file_contents=base64.b64decode(self.excel_file))

            Course = self.env['th.course.lpm2']
            Stage = self.env['th.course.lpm2.stage']

            updated_course_count = 0
            updated_stage_count = 0
            created_stage_count = 0
            error_rows = []

            # =========================
            # Helper đọc dữ liệu Excel
            # =========================
            def _get_sheet(sheet_name):
                # Lấy sheet theo tên, không có thì bỏ qua
                return workbook.sheet_by_name(sheet_name) if sheet_name in workbook.sheet_names() else False

            def _cell_value(sheet, row, col):
                # Lấy giá trị cell an toàn
                return sheet.cell_value(row, col) if col < sheet.ncols else ''

            def _is_empty(value):
                # Kiểm tra giá trị rỗng
                return value is None or value == '' or (isinstance(value, str) and not value.strip())

            def _to_text(value):
                # Convert text, tránh mã khóa học bị thành dạng 1.0
                if _is_empty(value):
                    return ''
                if isinstance(value, float) and value.is_integer():
                    return str(int(value))
                return str(value).strip()

            def _to_number(value):
                # Convert số từ Excel
                if _is_empty(value):
                    return None
                return float(value)

            def _to_datetime(sheet, row, col):
                # Convert ngày giờ Excel từ timezone người dùng về UTC để lưu vào Odoo
                if col >= sheet.ncols:
                    return None

                cell = sheet.cell(row, col)
                value = cell.value

                if _is_empty(value):
                    return None

                # Lấy timezone người dùng
                user_tz_name = self.env.user.tz or 'UTC'
                user_tz = pytz.timezone(user_tz_name)

                # Nếu Excel lưu dạng date number
                if cell.ctype == xlrd.XL_CELL_DATE:
                    local_dt = xlrd.xldate_as_datetime(value, workbook.datemode)
                else:
                    text_value = _to_text(value)

                    date_formats = [
                        '%d/%m/%Y %H:%M:%S',
                        '%d/%m/%Y %H:%M',
                        '%Y-%m-%d %H:%M:%S',
                        '%Y-%m-%d %H:%M',
                        '%d/%m/%Y',
                        '%Y-%m-%d',
                    ]

                    local_dt = None
                    for fmt in date_formats:
                        try:
                            local_dt = datetime.datetime.strptime(text_value, fmt)
                            break
                        except Exception:
                            continue

                    if not local_dt:
                        raise ValidationError(_("Không đúng định dạng ngày: %s") % text_value)

                # Excel là giờ local -> localize -> convert UTC -> bỏ timezone để Odoo lưu đúng
                if local_dt.tzinfo:
                    utc_dt = local_dt.astimezone(pytz.UTC)
                else:
                    utc_dt = user_tz.localize(local_dt).astimezone(pytz.UTC)

                return utc_dt.replace(tzinfo=None)

            def _selection_value(model, field_name, display_value):
                # Convert label selection trên Excel về key trong Odoo
                text_value = _to_text(display_value)
                if not text_value:
                    return False

                field = model._fields.get(field_name)
                if not field or not getattr(field, 'selection', None):
                    return text_value

                selection = field.selection
                if isinstance(selection, str):
                    selection = getattr(model, selection)()
                elif callable(selection):
                    selection = selection(model)

                for key, label in selection:
                    if text_value == label or text_value == key:
                        return key

                raise ValidationError(_("Giá trị không hợp lệ cho %s: %s") % (field_name, text_value))

            def _find_by_name(model_name, name_value):
                # Tìm bản ghi Many2one theo tên
                text_value = _to_text(name_value)
                if not text_value:
                    return False

                record = self.env[model_name].search([('name', '=', text_value)], limit=1)
                return record.id if record else False

            def _find_level(level_value):
                # Tìm level theo mã level
                text_value = _to_text(level_value)
                if not text_value:
                    return False

                level = self.env['th.level.production'].search([('th_level_code', '=', text_value)], limit=1)
                return level.id if level else False

            def _find_course(sheet, row):
                # Mã khóa học và Tên khóa học chỉ dùng để tìm/đối chiếu, không cập nhật
                course_code = _to_text(_cell_value(sheet, row, 0))
                course_name = _to_text(_cell_value(sheet, row, 1))

                if not course_code and not course_name:
                    return False, '', ''

                domain = []
                if course_code:
                    domain.append(('th_course_code', '=', course_code))
                if course_name:
                    domain.append(('th_origin_id.th_module_ids', '=', 'APM'))

                course = Course.search(domain, limit=1)
                return course, course_code, course_name

            # =========================
            # Sheet 1: Danh sách khóa học
            # =========================
            sheet_course = _get_sheet('Danh sách khóa học')

            if sheet_course:
                for row in range(1, sheet_course.nrows):
                    try:
                        course, course_code, course_name = _find_course(sheet_course, row)

                        if not course_code and not course_name:
                            continue

                        if not course:
                            error_rows.append(
                                "Sheet Danh sách khóa học - Dòng %s: Không tìm thấy khóa học với Mã '%s'"
                                % (row + 1, course_code, course_name)
                            )
                            continue

                        update_vals = {}

                        # Cột 0 - Mã khóa học và cột 1 - Tên khóa học không cập nhật
                        text_fields = {
                            2: 'th_solution_line',
                            3: 'th_subject',
                            4: 'th_topic',
                            15: 'th_production_standard',
                            17: 'th_standard_classified',
                            20: 'th_file_path',
                        }

                        # Cập nhật các field text
                        for col, field_name in text_fields.items():
                            value = _to_text(_cell_value(sheet_course, row, col))
                            if value:
                                update_vals[field_name] = value


                        # Cập nhật loại
                        type_value = _cell_value(sheet_course, row, 6)
                        if not _is_empty(type_value):
                            update_vals['th_type'] = _selection_value(Course, 'th_type', type_value)

                        # Cập nhật người phụ trách
                        user_value = _cell_value(sheet_course, row, 7)
                        if not _is_empty(user_value):
                            # Lấy tên user cần import
                            user_name = user_value.strip()
                            # Lấy đội nhóm phụ trách có thể chọn
                            domain = json.loads(course.th_support_user_ids_domain or '[]')
                            # Tìm xem có trong đội nhóm chọn không
                            select_user_id = self.env['res.users'].sudo().search([
                                *domain, ("name", "=", user_name)
                            ]).id
                            # Nếu tìm thấy thì cập nhật
                            if select_user_id:
                                update_vals['th_user_id'] = select_user_id
                            else:
                                error_rows.append(
                                    "Sheet Danh sách khóa học - Dòng %s: Không tìm thấy Người phụ trách '%s' trong danh sách hợp lệ"
                                    % (row + 1, _to_text(user_value))
                                )
                        else:
                            error_rows.append(
                                "Sheet Danh sách khóa học - Dòng %s: Không tìm thấy Người phụ trách '%s'"
                                % (row + 1, _to_text(user_value))
                            )

                        # Cập nhật các field selection
                        selection_fields = {
                            8: 'th_production_proposed',
                            9: 'th_lecturer_status',
                            10: 'th_course_recording',
                            11: 'th_content_production_status',
                            12: 'th_editing',
                            13: 'th_publishing',
                            19: 'th_exploit',
                        }

                        for col, field_name in selection_fields.items():
                            value = _cell_value(sheet_course, row, col)
                            if not _is_empty(value):
                                update_vals[field_name] = _selection_value(Course, field_name, value)

                        # Cập nhật level
                        level_value = _cell_value(sheet_course, row, 14)
                        if not _is_empty(level_value):
                            level_id = _find_level(level_value)
                            if level_id:
                                update_vals['th_level_production_id'] = level_id
                            else:
                                error_rows.append(
                                    "Sheet Danh sách khóa học - Dòng %s: Không tìm thấy Level '%s'"
                                    % (row + 1, _to_text(level_value))
                                )

                        # Cập nhật giảng viên phụ trách
                        lecturer_value = _cell_value(sheet_course, row, 16)
                        if not _is_empty(lecturer_value):
                            lecturer_id = _find_by_name('res.partner', lecturer_value)
                            if lecturer_id:
                                update_vals['th_lecturer_id'] = lecturer_id
                            else:
                                error_rows.append(
                                    "Sheet Danh sách khóa học - Dòng %s: Không tìm thấy Giảng viên '%s'"
                                    % (row + 1, _to_text(lecturer_value))
                                )

                        # Cập nhật ngày duyệt kịch bản
                        script_date = _to_datetime(sheet_course, row, 18)
                        if script_date:
                            update_vals['th_script_approval_date'] = script_date

                        # Ghi dữ liệu khóa học
                        if update_vals:
                            course.write(update_vals)
                            updated_course_count += 1

                    except Exception as row_error:
                        error_rows.append(
                            "Sheet Danh sách khóa học - Dòng %s: %s"
                            % (row + 1, str(row_error))
                        )

            # =========================
            # Helper cập nhật các tab tiến độ
            # =========================
            def _update_stage_sheet(sheet_name, stage_key, content_col, field_mapping):
                nonlocal updated_stage_count, created_stage_count

                sheet = _get_sheet(sheet_name)
                if not sheet:
                    return

                for row in range(1, sheet.nrows):
                    try:
                        course, course_code, course_name = _find_course(sheet, row)
                        content_name = _to_text(_cell_value(sheet, row, content_col))

                        # Bỏ qua dòng trống
                        if not course_code and not course_name and not content_name:
                            continue

                        if not course:
                            error_rows.append(
                                "Sheet %s - Dòng %s: Không tìm thấy khóa học với Mã '%s' và Tên '%s'"
                                % (sheet_name, row + 1, course_code, course_name)
                            )
                            continue

                        if not content_name:
                            error_rows.append(
                                "Sheet %s - Dòng %s: Thiếu nội dung sản xuất"
                                % (sheet_name, row + 1)
                            )
                            continue

                        # Tìm dòng tiến độ theo khóa học + giai đoạn + nội dung
                        stage = Stage.search([
                            ('th_course_id', '=', course.id),
                            ('th_stage', '=', stage_key),
                            ('th_content_production', '=', content_name),
                        ], limit=1)

                        stage_vals = {}

                        # Map cột Excel sang field tiến độ
                        for col, field_name in field_mapping.items():
                            if field_name not in Stage._fields:
                                error_rows.append(
                                    "Sheet %s - Dòng %s: Field '%s' chưa tồn tại trên th.course.lpm2.stage"
                                    % (sheet_name, row + 1, field_name)
                                )
                                continue

                            value = _cell_value(sheet, row, col)
                            if not _is_empty(value):
                                stage_vals[field_name] = _to_number(value)

                        # Cập nhật nếu đã có, chưa có thì tạo mới
                        if stage:
                            if stage_vals:
                                stage.write(stage_vals)
                                updated_stage_count += 1
                        else:
                            stage_vals.update({
                                'th_course_id': course.id,
                                'th_stage': stage_key,
                                'th_content_production': content_name,
                            })
                            Stage.create(stage_vals)
                            created_stage_count += 1

                    except Exception as row_error:
                        error_rows.append(
                            "Sheet %s - Dòng %s: %s"
                            % (sheet_name, row + 1, str(row_error))
                        )

            # =========================
            # Sheet 2: Sản xuất nội dung
            # =========================
            _update_stage_sheet(
                sheet_name='Sản xuất nội dung',
                stage_key='content',
                content_col=2,
                field_mapping={
                    3: 'th_required_quantity',
                    4: 'th_lecturer_submitted',
                    5: 'th_editing_completed',
                    6: 'th_delivery_completed',
                    7: 'th_daily_quantity',
                }
            )

            # =========================
            # Sheet 3: Quay khóa học
            # =========================
            _update_stage_sheet(
                sheet_name='Quay khóa học',
                stage_key='recording',
                content_col=2,
                field_mapping={
                    3: 'th_required_quantity',
                    4: 'th_recording_completed',
                    5: 'th_editing_completed',
                    6: 'th_delivery_completed',
                    7: 'th_total_video_duration',
                    8: 'th_daily_quantity',
                }
            )

            # =========================
            # Sheet 4: Biên tập khóa học
            # =========================
            _update_stage_sheet(
                sheet_name='Biên tập khóa học',
                stage_key='editing',
                content_col=2,
                field_mapping={
                    3: 'th_required_quantity',
                    4: 'th_week_plan_qty',
                    5: 'th_editing_completed',
                    6: 'th_delivery_completed',
                    7: 'th_daily_quantity',
                }
            )

            # =========================
            # Trả kết quả cập nhật
            # =========================
            message = (
                "Đã cập nhật thành công:\n"
                "- %s dòng thông tin khóa học\n"
                "- %s dòng tiến độ sản xuất\n"
                "- %s dòng tiến độ được tạo mới"
            ) % (updated_course_count, updated_stage_count, created_stage_count)

            if error_rows:
                message += "\n\nCác lỗi gặp phải:\n" + "\n".join(error_rows[:15])
                if len(error_rows) > 15:
                    message += "\n... và %s lỗi khác." % (len(error_rows) - 15)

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
