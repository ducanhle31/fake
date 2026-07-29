from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
import re
import json
from odoo.http import request

class ThCourseLpm2(models.Model):
    _name = 'th.course.lpm2'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Khóa học LPM2'
    _rec_name = 'th_project_template_id'

    # Xác định trạng thái mặc định dựa trên loại khóa học
    def _th_get_default_course_status(self):
        # Lấy giá trị th_type_course từ context (khi tạo mới record)
        course_type = self.env.context.get('default_th_type_course', 'long')
        if course_type == 'short':
            return self.env.ref('th_lpm2.th_course_status_draft_short')
        else:
            return self.env.ref('th_lpm2.th_course_status_draft_long')

    # các trương thông tin chung của khóa học và học phần
    th_project_template_id = fields.Many2one(comodel_name='product.template',string ="Tên")
    th_course_code = fields.Char(string='Mã')
    th_production_standard = fields.Html(string='Tiêu chuẩn sản xuất', tracking=True)
    th_level_production_id = fields.Many2one('th.level.production', string='Level')
    th_course_status_id = fields.Many2one('th.course.status', string='Trạng thái học liệu', default=lambda self: self._th_get_default_course_status())

    # các trường thông tin liên quan đến khóa học
    th_solution_line = fields.Char(string='Dòng giải pháp (C1)')
    th_subject = fields.Char(string='Bộ môn (C2)')
    th_topic = fields.Char(string='Chuyên đề (C3)')
    th_production_proposed = fields.Selection([
        ('approved', 'Đã duyệt'),
        ('not_approved', 'Không duyệt'),
        ('pending', 'Chưa xử lí')
    ], string='Khóa học được đề xuất sản xuất')
    th_course_recording = fields.Selection([
        ('approved', 'Đã được duyệt'),
        ('not_approved', 'Chưa được duyệt'),
        ('pending', 'Chưa xử lý')
    ], string='Quay khóa học')
    th_content_production_status = fields.Selection([
        ('approved', 'Đã duyệt'),
        ('not_approved', 'Chưa được duyệt'),
        ('pending', 'Chưa xử lý')
    ], string='Sản xuất nội dung')
    th_editing = fields.Selection([
        ('approved', 'Đã được duyệt'),
        ('not_approved', 'Chưa được duyệt'),
        ('pending', 'Chưa xử lý')
    ], string='Biên tập')
    th_publishing = fields.Selection([
        ('done', 'Đã hoàn thành'),
        ('not_done', 'Chưa hoàn thành'),
        ('pending', 'Chưa xử lý')
    ], string='Xuất bản')
    th_project_id = fields.Many2one('th.project.lpm2', string='Dự án')
    th_stage_ids = fields.One2many('th.course.lpm2.stage', 'th_course_id', string='Tiến độ sản xuất')

    # Add new fields for responsible persons
    th_content_responsible_ids = fields.Many2many(
        'res.users',
        'th_course_lpm2_content_res_users_rel',
        'course_id',
        'user_id',
        string='Người phụ trách nội dung',
        compute='_compute_stage_responsible_ids',
        store=True,
    )
    th_recording_responsible_ids = fields.Many2many(
        'res.users',
        'th_course_lpm2_recording_res_users_rel',
        'course_id',
        'user_id',
        string='Người phụ trách quay',
        compute='_compute_stage_responsible_ids',
        store=True,
    )
    th_editing_responsible_ids = fields.Many2many(
        'res.users',
        'th_course_lpm2_editing_res_users_rel',
        'course_id',
        'user_id',
        string='Người phụ trách biên tập',
        compute='_compute_stage_responsible_ids',
        store=True,
    )
    th_publishing_responsible_ids = fields.Many2many(
        'res.users',
        'th_course_lpm2_publishing_res_users_rel',
        'course_id',
        'user_id',
        string='Người phụ trách xuất bản',
        compute='_compute_stage_responsible_ids',
        store=True,
    )

    # các trường thông tin liên quan đến học phần
    th_aum_code = fields.Char(string='Mã AUM')
    th_credit = fields.Integer(string='Số tín chỉ', tracking=True)
    th_production_start_date = fields.Date(string='Ngày bắt đầu sản xuất')
    th_production_end_date = fields.Date(string='Ngày kết thúc sản xuất')
    th_opening_date = fields.Date(string='Ngày lên môn')
    th_lecturer_id = fields.Many2one('res.partner', string='Giảng viên phụ trách', tracking=True)
    th_lecturer_status = fields.Selection([
        ('available', 'Đã có'),
        ('not_available', 'Chưa có'),
        ('contract_signed', 'Đã ký hợp đồng'),
    ], string='Tình trạng giảng viên', tracking=True)
    th_production_status = fields.Selection([
        ('not_started', 'Chưa sản xuất'),
        ('in_progress', 'Đang sản xuất'),
        ('done', 'Đã sản xuất')
    ], string='Tình trạng sản xuất', tracking=True, compute="th_compute_production_status", store=True)
    th_evaluation_status = fields.Selection([
        ('not_sent', 'Chưa gửi'),
        ('evaluating_round_1', 'Đang thẩm định lần 1'),
        ('evaluating_round_2', 'Đang thẩm định lần 2'),
        ('approved', 'Đã phê duyệt'),
        ('decision_approved', 'Đã có quyết định phê duyệt'),
    ], string='Tình trạng thẩm định', tracking=True, default="not_sent")
    th_printing_status = fields.Selection([
        ('not_printed', 'Chưa in'),
        ('printed', 'Đã in'),
        ('delivered_school', 'Bàn giao trường'),
        ('delivered_accounting', 'Bàn giao kế toán')
    ], string='Tình trạng in ấn', tracking=True)
    th_progress = fields.Float(string='Tiến độ (%)', compute='th_compute_rates', store=True)

    # Các trường đồng bộ từ lpm1
    th_type = fields.Selection([('theory', 'Lý thuyết'),
                                ('practice', 'Thực hành'),
                                ('project', 'Đồ án')], string="Loại", tracking=True)
    th_origin_id = fields.Many2one('th.origin', string='Đơn vị sử dụng', tracking=True)
    th_language = fields.Selection([('vietnamese', 'Tiếng Việt'),
                                    ('english', 'Tiếng Anh')], string="Ngôn ngữ", tracking=True)
    th_type_object = fields.Char(string="Phân loại môn", tracking=True)
    th_object_type = fields.Selection([('base', 'Cơ sở'),
                                       ('specialized', 'Chuyên ngành'),
                                       ('outline', 'Đại cương'),
                                       ('internship', 'Thực tập'),
                                       ('project', 'Đề án,đồ án'),
                                       ('practice', 'Thực tập - rèn luyện')], string="Phân loại môn", tracking=True)
    th_user_id = fields.Many2one('res.users', string='Người phụ trách chính', tracking=True)
    th_support_user_ids = fields.Many2many(comodel_name='res.users', string='Người phụ trách phụ')
    th_major_ids = fields.Many2many('th.major', string='Ngành học')
    th_user_id_domain = fields.Char(compute='_compute_user_id_domain', string='Domain người phụ trách')
    th_support_user_ids_domain = fields.Char(compute='th_compute_support_user_ids_domain', string='Domain người phụ trách phụ')

    # Trường đánh dấu khóa học đã hoàn thành
    th_status_course = fields.Selection([
        ('not_started', 'Chưa bắt đầu'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
    ], string='Tình trạng khóa học')

    th_type_course = fields.Selection([
        ('short', 'Ngắn hạn'),
        ('long', 'Dài hạn'),
    ], string='Loại khóa học')
    th_level_date = fields.Date(string='Ngày lên level')
    th_is_course_lpm1 = fields.Boolean(string='Học liệu từ LPM1', default=False)
    readonly_domain = fields.Char(compute="_compute_readonly_domain")
    th_number_of_articles = fields.Float(string="Số lượng bài")
    th_lesson_name = fields.Char(string="Tên bài")
    th_payment_status = fields.Selection(
        selection=[("unpaid", "Chưa thanh toán"), ("paid", "Đã thanh toán")],
        string="Tình trạng thanh toán"
    )
    th_adjusted_production_start_date = fields.Date(string="Ngày bắt đầu sản xuất điều chỉnh")
    th_adjusted_production_end_date = fields.Date(string="Ngày kết thúc sản xuất điều chỉnh")
    th_approval_decision_number = fields.Integer(string="Số quyết định phê duyệt")
    th_learning_material_storage_path = fields.Char(string="Đường dẫn lưu trữ học liệu")
    th_lecturer_responsible_id = fields.Many2one("res.users", string="Người phụ trách giảng viên")

    th_evaluation_sent_date = fields.Date(string="Ngày gửi thẩm định")
    th_evaluation_result_date = fields.Date(string="Ngày nhận kết quả")
    th_evaluation_result = fields.Selection([
        ("passed", "Đạt thẩm định"),
        ("passed_with_revision", "Đạt thẩm định cần sửa"),
        ("failed", "Chưa đạt thẩm định"),
    ], string="Kết quả thẩm định")
    th_evaluation_revision_status = fields.Selection([
        ("revised", "Đã sửa"),
        ("revising", "Đang sửa"),
        ("not_revised", "Chưa sửa"),
    ], string="Điều chỉnh thẩm định")
    th_evaluation_revision_deadline = fields.Date(string="Thời hạn điều chỉnh thẩm định")

    th_print_plan_date = fields.Date(string="Kế hoạch in")
    th_print_status = fields.Selection([
        ("not_printed", "Chưa in"),
        ("printing", "Đang in"),
        ("printed", "Đã in"),
    ], string="Trạng thái in")
    th_school_delivery_status = fields.Selection([
        ("not_delivered", "Chưa bàn giao"),
        ("delivered", "Đã bàn giao"),
    ], string="Bàn giao nhà trường")
    th_accounting_delivery_status = fields.Selection([
        ("not_delivered", "Chưa bàn giao kế toán"),
        ("delivered", "Đã bàn giao kế toán"),
    ], string="Hồ sơ bản cứng")
    
    th_lecturer_submitted_rate = fields.Float(string="Thực đạt giảng viên gửi (%)", compute="th_compute_rates", store=True)
    th_editing_completed_rate = fields.Float(string="Thực đạt biên tập (%)", compute="th_compute_rates", store=True)
    th_delivery_completed_rate = fields.Float(string="Thực đạt bàn giao (%)", compute="th_compute_rates", store=True)

    th_change_log_ids = fields.One2many(
        "th.course.change.log",
        "th_course_id",
        string="Lịch sử thay đổi"
    )
    th_production_finish_date = fields.Date(
        string='Ngày hoàn thành thực tế',
        tracking=True
    )
    th_schedule_status = fields.Selection([
        ('late', 'Chậm'),
        ('ahead', 'Nhanh'),
        ('on_time', 'Đúng tiến độ'),
    ], string='Tiến độ sản xuất', compute='th_compute_schedule_status', store=True)

    th_course_detail_ids = fields.One2many(comodel_name="th.course.lpm2.detail", inverse_name="th_course_lpm2_id", string="Danh sách chi tiết học phần")

    th_standard_classified = fields.Char(string="Phân loại định mức")
    th_script_approval_date = fields.Datetime(string="Ngày duyệt kịch bản")
    th_exploit = fields.Selection(
        [   
            ('not_exploited', 'Chưa khai thác'),
            ('exploiting', 'Đang khai thác'),
            ('pause', 'Tạm dừng')
        ], 
        string='Khai thác'
    )
    th_file_path = fields.Char(string="Đường dẫn lưu trữ dữ liệu")

    th_content_stage_ids = fields.One2many(
        "th.course.lpm2.stage",
        "th_course_id",
        string="Sản xuất nội dung",
        domain=[("th_stage", "=", "content")],
    )
    th_recording_stage_ids = fields.One2many(
        "th.course.lpm2.stage",
        "th_course_id",
        string="Quay khóa học",
        domain=[("th_stage", "=", "recording")],
    )
    th_editing_stage_ids = fields.One2many(
        "th.course.lpm2.stage",
        "th_course_id",
        string="Biên tập khóa học",
        domain=[("th_stage", "=", "editing")],
    )
    th_publishing_stage_ids = fields.One2many(
        "th.course.lpm2.stage",
        "th_course_id",
        string="Xuất bản và khai thác",
        domain=[("th_stage", "=", "publishing")],
    )
    # thêm đường file đính kèm

    th_attachment = fields.Binary(string="File")
    th_attachment_name = fields.Char(string="Tên file")

    # Hàm tính tỷ lệ thực đạt giảng viên gửi, thực đạt biên tập và thực đạt bàn giao theo tiến độ sản xuất
    @api.depends(
        "th_stage_ids.th_required_quantity",
        "th_stage_ids.th_lecturer_submitted",
        "th_stage_ids.th_editing_completed",
        "th_stage_ids.th_delivery_completed",
    )
    def th_compute_rates(self):
        for rec in self:
            # Tổng số lượng yêu cầu sản xuất
            required = sum(rec.th_stage_ids.mapped("th_required_quantity")) or 0
            # Tổng thực đạt giảng viên gửi
            lecturer = sum(rec.th_stage_ids.mapped("th_lecturer_submitted")) or 0
            # Tổng thực đạt biên tập
            editing = sum(rec.th_stage_ids.mapped("th_editing_completed")) or 0
            # Tổng thực đạt bàn giao
            delivery = sum(rec.th_stage_ids.mapped("th_delivery_completed")) or 0

            if required:
                rec.th_lecturer_submitted_rate = round(lecturer / required * 100)
                rec.th_editing_completed_rate = round(editing / required * 100)
                rec.th_delivery_completed_rate = round(delivery / required * 100)
                rec.th_progress = round(delivery / required * 100)
            else:
                rec.th_lecturer_submitted_rate = 0
                rec.th_editing_completed_rate = 0
                rec.th_delivery_completed_rate = 0
                rec.th_progress = 0
    
    # Ràng buộc trạng thái in và trạng thái bàn giao nhà trường
    @api.constrains("th_print_status", "th_school_delivery_status")
    def th_check_print_and_school_delivery(self):
        for rec in self:
            if rec.th_print_status != "printed" and rec.th_school_delivery_status == "delivered":
                raise ValidationError("Chỉ được bàn giao nhà trường khi đã in xong!")

    # Ràng buộc trạng thái bàn giao nhà trường và trạng thái hồ sơ bản cứng
    @api.constrains("th_school_delivery_status", "th_accounting_delivery_status")
    def th__check_school_and_accounting_delivery(self):
        for rec in self:
            if rec.th_school_delivery_status != "delivered" and rec.th_accounting_delivery_status == "delivered":
                raise ValidationError("Phải bàn giao nhà trường trước khi bàn giao kế toán!")

    # Thay đổi UI trạng thái bàn giao nhà trường và hồ sơ bản cứng theo trạng thái in
    @api.onchange("th_print_status")
    def th_check_print_status(self):
        for rec in self:
            if rec.th_print_status in ["not_printed", "printing"]:
                rec.th_school_delivery_status = "not_delivered"
                rec.th_accounting_delivery_status = "not_delivered"

    # Thay đổi UI trạng thái hồ sơ bản cứng theo trạng thái bàn giao nhà trường
    @api.onchange("th_school_delivery_status")
    def th_check_school_delivery_status(self):
        for rec in self:
            if rec.th_school_delivery_status == "not_delivered":
                rec.th_accounting_delivery_status = "not_delivered"

    # Ràng buộc số quyết đinh phê duyệt
    @api.constrains("th_approval_decision_number")
    def th_check_approval_decision_number(self):
        for rec in self:
            if rec.th_approval_decision_number < 0:
                raise ValidationError("Số quyết định phê duyệt không được phép âm (<0).")

    # Ràng buộc ngày bắt đầu và ngày kết thúc sản xuất điều chỉnh
    @api.constrains("th_adjusted_production_start_date", "th_adjusted_production_end_date")
    def th_check_adjusted_production(self):
        for rec in self:
            start_date = rec.th_adjusted_production_start_date
            end_date = rec.th_adjusted_production_end_date
            if start_date and end_date and start_date > end_date:
                raise ValidationError("Ngày bắt đầu sản xuất điều chỉnh không được lớn hơn ngày kết thúc sản xuất điều chỉnh")

    # Tự động cập nhật giá trị tình trạng sản xuất theo level, số lượng yêu cầu sản xuất, thực đạt bàn giao
    @api.depends("th_level_production_id", "th_stage_ids.th_required_quantity", "th_stage_ids.th_delivery_completed")
    def th_compute_production_status(self):
        for rec in self:
            # Lấy tổng số lượng yêu cầu và thực đạt bàn giao
            required = sum(rec.th_stage_ids.mapped("th_required_quantity")) or 0
            delivery = sum(rec.th_stage_ids.mapped("th_delivery_completed")) or 0

            # Lấy level
            level = rec.th_level_production_id

            # Cập nhật tình trạng sản xuất theo level 2 hoặc 3
            if level and level.id == self.env.ref('th_lpm2.th_level_production_l2').id:
                rec.th_production_status = "not_started"
            elif level and level.id == self.env.ref('th_lpm2.th_level_production_l3').id:
                rec.th_production_status = "in_progress"
            
            # Cập nhật tình trạng sản xuất theo tổng số lượng yêu cầu và thực đạt bàn giao theo từng nội dung sản xuất
            rs = any(
                stage.th_required_quantity != 0
                and stage.th_required_quantity != stage.th_delivery_completed
                for stage in rec.th_stage_ids
            )
            if not rs:
                rec.th_production_status = "done"

    # Cập nhật trường tiến độ sản xuất theo ngày hoàn thành thực tế, ngày kết thúc sản xuất điều chỉnh và ngày kết thúc sản xuất
    @api.depends(
        'th_production_status',
        'th_production_end_date',
        'th_adjusted_production_end_date',
        'th_production_finish_date',
    )
    def th_compute_schedule_status(self):
        today = fields.Date.context_today(self)

        for rec in self:
            # Ưu tiên ngày kết thúc điều chỉnh, nếu không có thì lấy ngày kết thúc sản xuất
            deadline = rec.th_adjusted_production_end_date or rec.th_production_end_date

            # Không có deadline thì không xác định được tiến độ
            if not deadline:
                rec.th_schedule_status = False
                continue

            # Trường hợp đã hoàn thành nhưng chưa có ngày hoàn thành thực tế
            if not rec.th_production_finish_date:
                rec.th_schedule_status = False
                continue

            # Trường hợp đã hoàn thành và có ngày hoàn thành thực tế
            if rec.th_production_finish_date < deadline:
                rec.th_schedule_status = 'ahead'
            elif rec.th_production_finish_date == deadline:
                rec.th_schedule_status = 'on_time'
            else:
                rec.th_schedule_status = 'late'

    def _compute_readonly_domain(self):
        for rec in self:
            if rec.th_is_course_lpm1 == True:
                rec.readonly_domain = json.dumps([])
            else:
                rec.readonly_domain = False
   
    @api.depends('th_user_id')
    def _compute_user_id_domain(self):
        for record in self:
            if record.th_project_id:
                # Lấy danh sách người phụ trách từ dự án
                user_ids = record.th_project_id.th_production_office_ids.th_user_ids.ids
                record.th_user_id_domain = json.dumps([('id', 'in', user_ids)])
            else:
                record.th_user_id_domain = json.dumps([])

    # Domain người phụ trách phụ
    @api.depends('th_support_user_ids')
    def th_compute_support_user_ids_domain(self):
        for record in self:
            if record.th_project_id:
                # Lấy danh sách người phụ trách từ dự án
                user_ids = record.th_project_id.th_production_office_ids.th_user_ids.ids
                record.th_support_user_ids_domain = json.dumps([('id', 'in', user_ids)])
            else:
                record.th_support_user_ids_domain = json.dumps([])


    @api.depends('th_stage_ids.th_stage', 'th_stage_ids.th_responsible_ids')
    def _compute_stage_responsible_ids(self):
        # Map loại giai đoạn với field phụ trách tương ứng
        stage_map = {
            'content': 'th_content_responsible_ids',
            'recording': 'th_recording_responsible_ids',
            'editing': 'th_editing_responsible_ids',
            'publishing': 'th_publishing_responsible_ids',
        }

        for record in self:
            # Khởi tạo danh sách user theo từng giai đoạn
            result = {
                'content': [],
                'recording': [],
                'editing': [],
                'publishing': [],
            }
            # Gom toàn bộ người phụ trách từ tất cả dòng tiến độ theo từng Tab
            for stage in record.th_stage_ids:
                if stage.th_stage in result:
                    result[stage.th_stage].extend(stage.th_responsible_ids.ids)

            # Gán người phụ trách vào từng field, loại trùng user
            for stage_key, field_name in stage_map.items():
                # Loại trùng user, giữ nguyên thứ tự
                user_ids = list(dict.fromkeys(result[stage_key]))
                record[field_name] = [(6, 0, user_ids)]

    # Kiểm tra mã và tên khóa học có trùng lặp không
    @api.constrains('th_course_code', 'th_aum_code')
    def _check_th_code_constraints(self):
        for record in self:
            # Check for special characters
            pattern = r'^[a-zA-Z0-9-_]+$'

            if record.th_course_code:
                # Check uniqueness for course code
                domain = [('id', '!=', record.id), ('th_course_code', '=', record.th_course_code), ('th_project_id', '=', record.th_project_id.id)]
                if self.search_count(domain):
                    raise ValidationError(_('Mã này đã tồn tại, vui lòng nhập mã khác'))

            if record.th_aum_code:
                # Check uniqueness for AUM code
                domain = [('id', '!=', record.id), ('th_aum_code', '=', record.th_aum_code), ('th_project_id', '=', record.th_project_id.id)]
                if self.search_count(domain):
                    raise ValidationError(_('Mã AUM đã tồn tại, vui lòng nhập mã khác'))

    # kiểm tra số tín chỉ là số nguyên dương
    @api.constrains('th_credit')
    def _th_check_positive_credit(self):
        for record in self:
            # Chỉ kiểm tra số tín chỉ cho khóa học dài hạn
            for module in record.th_project_id.th_origin_id.th_module_ids:
                if module.name == 'CRM' and record.th_credit and record.th_credit <= 0:
                    raise ValidationError(_('Số tín chỉ phải lớn hơn 0'))

    def write(self, values):
        # Cập nhật trạng thái bàn giao nhà trường và hồ sơ bản cứng theo trạng thái in dành cho Import (nếu có)
        if values.get("th_print_status") in ["not_printed", "printing"]:
            values["th_school_delivery_status"] = "not_delivered"
            values["th_accounting_delivery_status"] = "not_delivered"
        # Cập nhật trạng thái hồ sơ bản cứng theo trạng thái bàn giao nhà trường dành cho Import (nếu có)
        if values.get("th_school_delivery_status") == "not_delivered":
            values["th_accounting_delivery_status"] = "not_delivered"

        for rec in self:
            # Lấy số quyết định phê duyệt và kết quả thẩm định
            decision = values.get("th_approval_decision_number", rec.th_approval_decision_number)
            result = values.get("th_evaluation_result", rec.th_evaluation_result)

            if decision and decision > 0:
                # Cập nhật tình trạng thẩm định theo số quyết định phê duyệt
                values["th_evaluation_status"] = "decision_approved"
            elif result == "passed":
                # Cập nhật tình trạng thẩm định theo kết quả thẩm định
                values["th_evaluation_status"] = "approved"

        # Ghi thay đổi level vào Tab "Lịch sử thay đổi"
        if "th_level_production_id" in values:
            old_level = rec.th_level_production_id.th_level_code or ""
            new_level = ""
            if values.get('th_level_production_id'):
                new_level = self.env['th.level.production'].browse(values['th_level_production_id']).th_level_code or ""

            # Không thay đổi thì bỏ qua
            if old_level != new_level:
                self.env['th.course.change.log'].create({
                    'th_course_id': rec.id,
                    'th_change_type': 'level',
                    'th_content': f'Thay đổi Level: {old_level} ➜ {new_level}',
                    'th_old_value': old_level,
                    'th_new_value': new_level,
                })
        
        return super().write(values)

    # kiểm tra các trường bắt buộc khi import dữ liệu
    @api.model
    def create(self, vals):
        is_import = '__import_row__' in vals or self.env.context.get('import_file')
        if is_import:
            if not self.env.user.has_group('th_lpm2.th_role_lpm2_center_manager'):
                raise ValidationError(_('Chỉ quản lý trung tâm mới có quyền import dữ liệu.'))

            # Xác định loại khóa học từ các trường đặc trưng
            course_type = vals.get('th_type_course')
            if not course_type:
                # Nếu có số tín chỉ hoặc giảng viên -> dài hạn
                if vals.get('th_credit') or vals.get('th_lecturer_id'):
                    course_type = 'long'
                    vals['th_type_course'] = 'long'
                else:
                    # Không có tín chỉ và giảng viên -> ngắn hạn
                    course_type = 'short'
                    vals['th_type_course'] = 'short'

            # Định nghĩa các trường bắt buộc cho từng loại
            if course_type == 'short':
                required_fields = {
                    'th_project_template_id': _("Tên khóa học"),
                    'th_course_code': _("Mã khóa học"),
                    'th_production_standard': _("Tiêu chuẩn sản xuất"),
                }
            else:
                required_fields = {
                    'th_project_template_id': _("Tên học phần"),
                    'th_course_code': _("Mã học phần"),
                    'th_credit': _("Số tín chỉ"),
                    'th_lecturer_id': _("Giảng viên phụ trách"),
                    'th_production_standard': _("Tiêu chuẩn sản xuất"),
                }
            for field, label in required_fields.items():
                if not vals.get(field):
                    raise ValidationError(_("Thiếu trường bắt buộc: %s") % label)

        res = super().create(vals)
        
        # Tự động tạo danh sách nội dung sản xuất mặc định dành cho học phần dài hạn và ngắn hạn
        for rec in res:
            if rec._th_is_apm_course():
                rec.th_create_default_short_stage_lines()
            else: 
                rec.th_create_default_stage_lines()
        return res

    # Hàm kiểm tra khóa học hiện tại có phải khóa ngắn hạn không
    def _th_is_apm_course(self):
        self.ensure_one()
        return any(
            module.name == 'APM'
            for module in self.th_origin_id.th_module_ids
        )

    # Tự động tạo danh sách nội dung sản xuất mặc định khi tạo mới học phần thuộc học phần dài hạn
    def th_create_default_stage_lines(self):
        template_map = {
            'th_lpm2.th_content_outline_long': lambda credit: 1,
            'th_lpm2.th_content_ebook_long': lambda credit: 4 * credit,
            'th_lpm2.th_content_slide_long': lambda credit: 4 * credit,
            'th_lpm2.th_content_audio_long': lambda credit: 4 * credit,
            'th_lpm2.th_content_exercise_long': lambda credit: 4 * credit,
            'th_lpm2.th_content_test_long': lambda credit: 2,
        }

        stage_model = self.env['th.course.lpm2.stage']

        # Lấy trước toàn bộ template
        templates = []
        for xml_id, quantity_func in template_map.items():
            record = self.env.ref(xml_id, raise_if_not_found=False)
            if record:
                templates.append((record, quantity_func))

        for rec in self:
            #  Nếu tạo khóa học không phải dài hạn thì bỏ qua
            if rec._th_is_apm_course():
                continue
            # Nếu học phần đã có tab tiến độ sản xuất thì bỏ qua
            if rec.th_stage_ids:
                continue
            
            # Lấy số tín chỉ
            credit = rec.th_credit or 0
            # Danh sách giá trị cập nhật
            vals_list = []

            for template, quantity_func in templates:
                vals_list.append({
                    'th_course_id': rec.id,
                    'th_content_production': (template.th_content_production or '').strip(),
                    'th_required_quantity': quantity_func(credit),
                })

            # Tạo mới các bản ghi ở tab tiến độ sản xuất
            if vals_list:
                stage_model.create(vals_list)


    # Tự động tạo danh sách nội dung sản xuất và số lượng yêu cầu mặc định khi tạo mới học phần thuộc học phần ngắn hạn
    def th_create_default_short_stage_lines(self):
        stage_model = self.env['th.course.lpm2.stage']

        for rec in self:
            # Không phải APM thì không tạo default ngắn hạn
            if not rec._th_is_apm_course():
                continue
            # Nếu có rồi thì bỏ qua
            if rec.th_stage_ids:
                continue
            
            # Khai báo danh sách cần tạo
            vals_list = []

            # Tính danh sách giá trị cần tạo theo từng Tab "Sản xuất nội dung", "Quay khóa học" và "Biên tập khóa học"
            vals_list += rec.th_default_content_stage_vals()
            vals_list += rec.th_default_recording_stage_vals()
            vals_list += rec.th_default_editing_stage_vals()

            # Nếu có thì tiến hành tạo danh sách giá trị default
            if vals_list:
                for vals in vals_list:
                    vals['th_course_id'] = rec.id
                stage_model.create(vals_list)

    # Hàm trả lấy giá trị default cần tạo của tab "Sản xuất nội dung" thuộc ngắn hạn
    def th_default_content_stage_vals(self):
        # Trả về giá trị default gồm: Giai đoạn, Nội dung sản xuất và Số lượng yêu cầu sản xuất
        return [
            {
                'th_stage': 'content',
                'th_content_production': 'Kịch bản',
                'th_required_quantity': 1,
            },
            {
                'th_stage': 'content',
                'th_content_production': 'Slide',
                'th_required_quantity': 1,
            },
            {
                'th_stage': 'content',
                'th_content_production': 'Ngân hàng câu hỏi',
            },
            {
                'th_stage': 'content',
                'th_content_production': 'Tài liệu học tập',
            },
        ]

    # Hàm trả lấy giá trị default cần tạo của tab "Quay khóa học" thuộc ngắn hạn
    def th_default_recording_stage_vals(self):
        # Trả về giá trị default gồm: Giai đoạn, Nội dung sản xuất
        return [
            {
                'th_stage': 'recording',
                'th_content_production': f'Chương {chapter} - Bài {lesson}',
            }
            for chapter in range(1, 3)
            for lesson in range(1, 6)
        ]

    # Hàm trả lấy giá trị default cần tạo của tab "Biên tập khóa học" thuộc ngắn hạn
    def th_default_editing_stage_vals(self):
        # Trả về giá trị default gồm: Giai đoạn, Nội dung sản xuất và Số lượng yêu cầu sản xuất
        return [
            {
                'th_stage': 'editing',
                'th_content_production': 'File MP4',
            },
            {
                'th_stage': 'editing',
                'th_content_production': 'File Zip',
            },
            {
                'th_stage': 'editing',
                'th_content_production': 'Video giới thiệu',
                'th_required_quantity': 1,
            },
            {
                'th_stage': 'editing',
                'th_content_production': 'Ảnh khóa học',
                'th_required_quantity': 1,
            },
        ]

    @api.model
    def get_import_templates(self):
        return [
            {
                'label': _('Mẫu Import Khóa học'),
                'template': '/th_lpm2/static/xls/import_khoahoc.xlsx'
            },
            {
                'label': _('Mẫu Import Học phần'),
                'template': '/th_lpm2/static/xls/import_hocphan.xlsx'
            }
        ]

    # kiểm tra ngày bắt đầu và kết thúc sản xuất
    @api.constrains('th_production_start_date', 'th_production_end_date', 'th_project_id')
    def _th_check_date_constraints(self):
        for record in self:
            # Kiểm tra ngày bắt đầu và kết thúc
            if record.th_production_start_date and record.th_production_end_date:
                if record.th_production_start_date > record.th_production_end_date:
                    raise ValidationError(_('Ngày bắt đầu không được lớn hơn ngày kết thúc'))

            # Kiểm tra ngày nằm trong khoảng thời gian của dự án
            if record.th_project_id:
                project = record.th_project_id
                if project.th_start_date and project.th_end_date:
                    if record.th_production_start_date:
                        if not project.th_start_date <= record.th_production_start_date <= project.th_end_date:
                            raise ValidationError(_('Ngày bắt đầu phải nằm trong khoảng từ %s đến %s của dự án')
                                                  % (project.th_start_date.strftime('%d/%m/%Y'),
                                                     project.th_end_date.strftime('%d/%m/%Y')))

                    if record.th_production_end_date:
                        if not project.th_start_date <= record.th_production_end_date <= project.th_end_date:
                            raise ValidationError(_('Ngày kết thúc phải nằm trong khoảng từ %s đến %s của dự án')
                                                  % (project.th_start_date.strftime('%d/%m/%Y'),
                                                     project.th_end_date.strftime('%d/%m/%Y')))

    # mở wizard cập nhật học phần
    def th_action_update_course_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cập nhật học phần'),
            'res_model': 'th.update.course.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_ids': self.ids,
                'active_model': 'th.course.lpm2',
            }
        }

    # # Mở wizard import tiến độ sản xuất
    # def th_action_open_import_production_stage(self):
    #     return {
    #         'name': _('Import Tiến độ sản xuất'),
    #         'type': 'ir.actions.act_window',
    #         'res_model': 'th.production.stage.wizard',
    #         'view_mode': 'form',
    #         'target': 'new',
    #         'context': {'default_course_id': self.id}
    #     }

    # Export tiến độ sản xuất ra file Excel
    # def th_action_export_data_production_stage(self):
    #     wizard = self.env['th.production.stage.wizard'].create({
    #         'course_id': self.id
    #     })
    #     return wizard.th_export_production_stage()

    # mở wizard cập nhật khóa học (cho short course)
    def th_action_update_course_short_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cập nhật khóa học'),
            'res_model': 'th.update.course.short.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_ids': self.ids,
                'active_model': 'th.course.lpm2',
            }
        }

    # Mở wizard import tiến độ sản xuất (cho khóa học - short course)
    def th_action_open_import_production_stage_short(self):
        return {
            'name': _('Import Tiến độ sản xuất khóa học'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.production.stage.short.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_course_id': self.id}
        }

    # Export tiến độ sản xuất ra file Excel (cho khóa học - short course)
    def th_action_export_data_production_stage_short(self):
        wizard = self.env['th.production.stage.short.wizard'].create({
            'course_id': self.id
        })
        return wizard.th_export_production_stage()

