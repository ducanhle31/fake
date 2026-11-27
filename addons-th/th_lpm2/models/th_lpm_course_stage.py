from odoo import fields, models, api
from odoo.exceptions import ValidationError
import json


class ThLpmCourseStage(models.Model):
    _name = 'th.course.lpm2.stage'
    _description = 'Tiến độ sản xuất'

    th_course_id = fields.Many2one('th.course.lpm2', string='Khóa học', ondelete='cascade')
    th_stage = fields.Selection([
        ('content', 'Sản xuất nội dung'),
        ('recording', 'Quay khóa học'),
        ('editing', 'Biên tập'),
        ('publishing', 'Xuất bản'),
    ], string='Giai đoạn')
    th_plan_month = fields.Char(string='Kế hoạch tháng')
    th_start_date = fields.Date(string='Thời gian bắt đầu')
    th_plan_finish_date = fields.Date(string='Kế hoạch hoàn thành')
    th_actual_finish_date = fields.Date(string='Ngày hoàn thành thực tế')
    th_responsible_ids = fields.Many2many('res.users', string='Người phụ trách')
    th_status = fields.Selection([
        ('not_started', 'Chưa bắt đầu'),
        ('in_progress', 'Đang thực hiện'),
        ('done', 'Hoàn thành'),
    ], string='Tình trạng')
    th_responsible_id_domain = fields.Char(compute='_compute_responsible_id_domain', string='Domain người phụ trách')
    th_daily_quantity = fields.Integer(string='Phát sinh hàng ngày', default=0)

    @api.depends('th_responsible_ids')
    def _compute_responsible_id_domain(self):
        for record in self:
            if record.th_course_id:
                # Lấy danh sách người phụ trách từ phòng sản xuất trong dự án
                user_ids = record.th_course_id.th_project_id.th_production_office_ids.th_user_ids.ids
                record.th_responsible_id_domain = json.dumps([('id', 'in', user_ids)])
            else:
                record.th_responsible_id_domain = json.dumps([])

    # thêm các trường thông tin liên quan đến tiến độ sản xuất của học phần
    th_content_production = fields.Char(string='Nội dung sản xuất')
    th_required_quantity = fields.Integer(string='Số lượng yêu cầu sản xuất')
    th_lecturer_submitted = fields.Integer(string='Thực đạt giảng viên gửi')
    th_editing_completed = fields.Integer(string='Thực đạt biên tập')
    th_delivery_completed = fields.Integer(string='Thực đạt bàn giao')
    th_recording_completed = fields.Integer(string='Thực đạt quay')
    th_total_video_duration = fields.Float(string='Tổng thời gian video')
    th_week_plan_qty = fields.Integer(string="Số lượng kế hoạch tuần")


    # Ràng buộc phát sinh hàng ngày
    @api.constrains("th_daily_quantity")
    def th_check_daily_quantity(self):
        for rec in self:
            if rec.th_daily_quantity < 0:
                raise ValidationError("Phát sinh hàng ngày không được phép âm (<0).")


    def th_auto_required_quantity(self):
        # Đồng bộ SL yêu cầu sản xuất của File MP4/File Zip
        # theo tổng Thực đạt bàn giao biên tập của tab Quay khóa học
        courses = self.mapped("th_course_id")

        for course in courses:
            # Tính khi khóa học là khóa ngắn hạn
            if course._th_is_apm_course():
                # Tính tổng Thực đạt bàn giao biên tập
                delivery_completed_total = sum(
                    course.th_recording_stage_ids.mapped("th_delivery_completed")
                )

                # Lọc xem có bản ghi nào có nội dung sản xuất là "file mp4" / "file zip"
                editing_stages = course.th_editing_stage_ids.filtered(
                    lambda stage: (stage.th_content_production or "").strip().lower()
                    in ("file mp4", "file zip")
                )
                # Cập nhật giá trị
                for stage in editing_stages:
                    if stage.th_required_quantity != delivery_completed_total:
                        stage.th_required_quantity = delivery_completed_total

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        # Log tạo mới
        records._th_log_create()

        # Nếu tạo mới có giá trị thực đạt bàn giao thì đồng bộ lại File MP4/File Zip
        if any("th_delivery_completed" in vals for vals in vals_list):
            records.th_auto_required_quantity()

        return records

    def write(self, vals):
        # Lấy danh sách field cần log
        fields_to_log = self._th_get_fields_to_log(vals)

        # Lưu giá trị cũ trước khi write
        old_values_map = self._th_prepare_old_values(fields_to_log)

        # Ghi dữ liệu
        res = super().write(vals)

        # Tạo log sau khi write
        self._th_log_write_changes(fields_to_log, old_values_map)

        # Khi thay đổi Thực đạt bàn giao biên tập ở tab Quay khóa học
        # thì cập nhật SL yêu cầu sản xuất của File MP4/File Zip
        if "th_delivery_completed" in vals:
            self.th_auto_required_quantity()

        return res

    def unlink(self):
        # Log xóa
        self._th_log_delete()

        return super().unlink()

    def _th_get_fields_to_log(self, vals):
        """
        Xác định các field cần log dựa trên vals truyền vào write
        - Loại bỏ field hệ thống
        - Loại bỏ field không phù hợp (one2many, many2many, computed readonly)
        """
        excluded_fields = {
            "id",
            "create_uid",
            "create_date",
            "write_uid",
            "write_date",
            "__last_update",
            "display_name",
            "th_responsible_id_domain",
        }

        fields_to_log = {}

        for field_name in vals:
            field = self._fields.get(field_name)
            if not field:
                continue

            if (
                field_name in excluded_fields
                or field.type in ("one2many", "many2many")
                or (field.compute and field.readonly)
            ):
                continue

            fields_to_log[field_name] = field.string or field_name

        return fields_to_log


    def _th_prepare_old_values(self, fields_to_log):
        """
        Lưu lại giá trị cũ trước khi write
        """
        old_values_map = {}

        for rec in self:
            # Bỏ qua record mẫu XML (không có course)
            if not rec.th_course_id:
                continue

            old_values_map[rec.id] = {}

            for field_name in fields_to_log:
                old_values_map[rec.id][field_name] = rec[field_name]

        return old_values_map


    def _th_log_write_changes(self, fields_to_log, old_values_map):
        """
        Ghi log khi update record
        """
        log_model = self.env["th.course.change.log"]

        for rec in self:
            if not rec.th_course_id:
                continue

            old_values = old_values_map.get(rec.id, {})

            for field_name, field_label in fields_to_log.items():
                old_value = old_values.get(field_name)
                new_value = rec[field_name]

                # Không thay đổi thì bỏ qua
                if old_value == new_value:
                    continue

                old_display = rec._th_format_log_value(field_name, old_value)
                new_display = rec._th_format_log_value(field_name, new_value)

                # Nội dung log
                th_content = rec._th_build_log_content(
                    field_name,
                    field_label,
                    old_display,
                    new_display
                )

                log_model.create({
                    "th_course_id": rec.th_course_id.id,
                    "th_change_type": "stage",
                    "th_content": th_content,
                    "th_old_value": old_display,
                    "th_new_value": new_display,
                    "th_changed_by": self.env.user.id,
                })


    def _th_log_create(self):
        """
        Ghi log khi tạo mới record
        """
        log_model = self.env["th.course.change.log"]

        for rec in self:
            if not rec.th_course_id:
                continue
            
            content_production = rec.th_content_production or "''"
            # Log tạo nội dung chính
            log_model.create({
                "th_course_id": rec.th_course_id.id,
                "th_change_type": "stage",
                "th_content": f"Tạo mới nội dung sản xuất: {content_production}",
                "th_old_value": "''",
                "th_new_value": rec.th_content_production or "''",
                "th_changed_by": self.env.user.id,
            })

    def _th_log_delete(self):
        """
        Ghi log khi xóa record
        """
        log_model = self.env["th.course.change.log"]

        for rec in self:
            if not rec.th_course_id:
                continue
            
            content_production = rec.th_content_production or "''"
            # Log tạo nội dung chính
            log_model.create({
                "th_course_id": rec.th_course_id.id,
                "th_change_type": "stage",
                "th_content": f"Đã xóa nội dung sản xuất: {content_production}",
                "th_old_value": rec.th_content_production or "''",
                "th_new_value": "''",
                "th_changed_by": self.env.user.id,
            })


    # ==============================
    # HELPER METHODS
    # ==============================

    def _th_build_log_content(self, field_name, field_label, old, new):
        """
        Build nội dung log hiển thị
        """
        if field_name == "th_content_production":
            label = field_label or "''"
            return f"Thay đổi {field_label}: {old} ➜ {new}"

        content = self.th_content_production or "''"
        stage_label = dict(self._fields['th_stage'].selection).get(self.th_stage, '')
        return f"Thay đổi {content} / {field_label}: {old} ➜ {new}" if not stage_label else f"[Tab {stage_label}]: Thay đổi {content} / {field_label}: {old} ➜ {new}"


    def _th_format_log_value(self, field_name, value):
        """
        Format giá trị hiển thị log theo type field
        - Char/Text rỗng -> ''
        - Integer/Float rỗng -> 0
        - Many2one -> display_name
        """

        field = self._fields.get(field_name)

        if not field:
            return ""

        # Many2one
        if field.type == "many2one":
            return value.display_name if value else ""

        # Char / Text
        if field.type in ("char", "text"):
            if not value:
                return "''"
            return str(value)

        # Integer / Float
        if field.type in ("integer", "float"):
            return str(value or 0)

        # Default
        return str(value) if value not in (None, False) else ""
