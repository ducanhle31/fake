from odoo import models, fields, api
from odoo.exceptions import ValidationError
import json
from datetime import datetime
import pytz


class ZnsTemplate(models.Model):
    _name = "th.zns.template"
    _description = "Zns template"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên mẫu", required=True, store=True)
    th_zalo_template_id = fields.Integer(string="ID mẫu ZNS Zalo", store=True)
    th_template_type = fields.Selection(
        selection=[
            ("1", "ZNS tùy chỉnh"),
            ("2", "ZNS xác thực"),
            ("3", "ZNS yêu cầu thanh toán"),
            ("4", "ZNS voucher"),
            ("5", "ZNS Đánh giá dịch vụ"),
        ],
        string="Loại mẫu",
        required=True,
        store=True,
    )
    th_tag = fields.Selection(
        selection=[("1", "Giao dịch"), ("2", "Chăm sóc khách hàng"), ("3", "Hậu mãi")],
        string="Thẻ mẫu tin",
        # required=True,
        store=True,
        # compute="compute_th_tag",
    )
    state = fields.Selection(
        selection=[
            ("draft", "Nháp"),
            ("waiting", "Chờ duyệt nội bộ"),
            ("refused", "Từ chối nội bộ"),
            ("oa_waiting", "Chờ duyệt OA"),
            ("oa_refused", "OA từ chối"),
            ("approved", "Đã phê duyệt"),
            ("deactivate", "Hủy kích hoạt"),
        ],
        string="Trạng thái",
        default="draft",
        store=True, tracking=True
    )
    reason_refuse = fields.Char(string="Lý do từ chối", store=True)
    th_usage_type = fields.Selection(
        selection=[("public", "Dùng chung"), ("private", "Dùng riêng")],
        string="Loại sử dụng",
        store=True,
    )
    active = fields.Boolean(string="Đang hoạt động", default=True, store=True)
    th_preview_url = fields.Char(string="Preview URL", store=True, readonly=True)
    th_team_id = fields.Many2one(
        comodel_name="th.zns.team", string="Đội nhóm", store=True
    )
    th_oa_id = fields.Many2one(
        comodel_name="th.zalo.account", string="Gửi qua OA", store=True
    )
    th_template_param_ids = fields.One2many(
        comodel_name="th.zns.template.param",
        inverse_name="th_template_id",
        string="Tham số",
    )
    th_header_image = fields.Binary(string="Hình ảnh tiêu đề", store=True)
    th_header_logo = fields.Binary(string="Logo Light", store=True)
    th_header_logo_dark = fields.Binary(string="Logo Dark", store=True)
    th_body_title = fields.Char(string="Tiêu đề nội dung", store=True)
    th_body_paragraph_1 = fields.Text(string="Đoạn văn bản 1", store=True)
    th_body_paragraph_2 = fields.Text(string="Đoạn văn bản 2", store=True)
    th_body_paragraph_3 = fields.Text(string="Đoạn văn bản 3", store=True)
    th_body_paragraph_4 = fields.Text(string="Đoạn văn bản 4", store=True)
    th_body_table_line_ids = fields.One2many(
        comodel_name="th.zns.template.table.line",
        inverse_name="th_zns_template_id",
        string="Bảng",
    )
    th_body_otp = fields.Char(string="Mã OTP", store=True)
    th_body_voucher_name = fields.Char(string="Chương trình khuyến mại", store=True)
    th_body_voucher_condition = fields.Char(string="Điều kiện áp dụng", store=True)
    th_voucher_code = fields.Char(string="Mã khuyến mại", store=True)
    th_body_voucher_start_date = fields.Date(string="Ngày bắt đầu", store=True)
    th_body_voucher_end_date = fields.Date(string="Ngày kết thúc", store=True)
    th_body_voucher_display_type = fields.Selection(
        selection=[
            ("1", "Barcode"),
            ("2", "QR Code"),
            ("3", "Text code"),
        ],
        string="Loại hiển thị mã khuyến mại",
        store=True,
    )
    # Đánh giá dịch vụ ( widget: priority )
    th_body_rating = fields.Selection(
        selection=[
            ("1", "1"),
            ("2", "2"),
            ("3", "3"),
            ("4", "4"),
            ("5", "5"),
        ],
        string="Đánh giá dịch vụ",
        store=True,
    )
    th_footer_button = fields.One2many(
        comodel_name="th.zns.button",
        inverse_name="th_zns_template_id",
        string="Hành động",
    )
    th_zns_template_approval_ids = fields.One2many(
        comodel_name="th.zns.template.approval",
        inverse_name="th_zns_template_id",
        string="Danh sách người phê duyệt",
    )
    th_cost_template = fields.Float(string="Chi phí mẫu", default=0.0)
    th_bank_id = fields.Many2one('res.bank', 'Ngân hàng')
    th_bank_account_holder = fields.Char('Tên tài khoản', store=True)
    th_bank_account_number = fields.Char('Số tài khoản', store=True)
    th_bank_amount = fields.Float('Số tiền', store=True)
    th_bank_transfer_note = fields.Text(string="Nội dung chuyển khoản", store=True)
    th_status_from_zalo = fields.Selection(
        selection=[
            ("oa_disabled","OA Zalo đã ngừng kích hoạt mẫu"),
            ("oa_deleted","OA Zalo đã xóa mẫu"),
        ],
        string="Trạng thái từ OA",
        help="Trường thể hiện trạng thái mẫu đã bị xóa hoặc đã bị ngừng kích hoạt bởi OA Zalo",
        store=True
    )
    is_outside_working_hours = fields.Boolean(
        compute="_compute_is_outside_working_hours", store=False
    )
    th_button_visible = fields.Boolean(
        string="Hiển thị nút Live Preview",
        compute='_compute_th_button_visible'
    )

    @api.depends_context('uid')
    def _compute_th_button_visible(self):
        user = self.env.user
        for rec in self:
            # Creator hoặc leader/admin → True
            rec.th_button_visible = (
                    rec.create_uid.id == user.id
                    or user.has_group('th_zns.group_zns_leader')
                    or user.has_group('th_zns.group_zns_manager')
            )

    @api.onchange('th_team_id')
    def onchange_th_team_id(self):
        user = self.env.user
        teams = self.env['th.zns.team'].search([
            '|',
            ('th_member_ids', 'in', [user.id]),
            ('th_leader_id', '=', user.id)
        ])

        # domain cho field đội
        domain_team = []
        if len(teams) == 1:
            self.th_team_id = teams.id
            domain_team = [('id', '=', teams.id)]
        elif len(teams) > 1:
            domain_team = [('id', 'in', teams.ids)]
        else:
            domain_team = [('id', '=', False)]

        # reset OA nếu đổi team
        if self.th_oa_id:
            self.th_oa_id = False

        # domain cho OA
        domain_oa = []
        if self.th_team_id:
            domain_oa = [('id', 'in', self.th_team_id.th_oa_ids.ids)]

        return {
            'domain': {
                'th_team_id': domain_team,
                'th_oa_id': domain_oa,
            }
        }

    # Hàm tính giá mẫu dựa trên cấu hình
    def _compute_template_price(self, vals):
        total_price = 0.0

        # Lấy giá của loại mẫu từ bảng cấu hình
        template_type = vals.get('th_template_type', self.th_template_type)
        price_config = self.env["th.zns.template.price.rule"].search(
            [("th_template_type", "=", template_type), ("th_category", "=", 'template')], limit=1)
        if price_config:
            total_price += price_config.th_price

        # Thêm giá của các CTA nếu có
        if vals.get('th_footer_button'):
            footer_buttons = vals.get('th_footer_button')
            special_types = {"3", "4", "9"}
            special_free_used = False  # Cờ đánh dấu đã xài ưu đãi

            for cta in footer_buttons:
                command = cta[0]
                if command == 2:  # Xóa -> bỏ qua
                    continue

                button_data = cta[2]
                th_button_type = button_data.get('th_type')

                # Nếu thuộc loại ưu đãi
                if th_button_type in special_types and not special_free_used:
                        special_free_used = True  # Miễn phí nút đầu tiên
                        continue  # không tính tiền nút này

                # Tìm cấu hình giá
                cta_config = self.env["th.zns.template.price.rule"].search(
                    [("th_button_type", "=", th_button_type)], limit=1)
                if cta_config:
                    total_price += cta_config.th_price


        return total_price

    def write(self, vals):
        # for record in self:
            # Tính toán giá tiền cho template
            # new_price = record._compute_template_price(vals)
            # vals.update({'th_cost_template': new_price})
        res = super(ZnsTemplate, self).write(vals)
        return res

    @api.model
    def create(self, vals):
        # Tính toán giá tiền cho template
        # new_price = self._compute_template_price(vals)
        # vals.update({'th_cost_template': new_price})
        record = super(ZnsTemplate, self).create(vals)
        return record

    # Hàm ẩn nút "Gửi duyệt" ngoài giờ hành chính
    def _compute_is_outside_working_hours(self):
        vn_tz = pytz.timezone("Asia/Ho_Chi_Minh")
        for record in self:
            current_hour = datetime.now(pytz.utc).astimezone(vn_tz).hour
            # ngoài giờ làm việc: từ 21h -> 6h hôm sau
            record.is_outside_working_hours = (current_hour >= 21 or current_hour < 6)

    @api.onchange("th_team_id")
    def _onchange_th_team_id(self):
        if self.th_team_id:
            return {
                "domain": {
                    "th_oa_id": [("id", "in", self.th_team_id.th_oa_ids.ids)]
                }
            }
        else:
            return {"domain": {"th_oa_id": []}}

    # Hiển thị nút Duyệt và Từ chối cho những người có trong ds duyệt và chưa duyệt
    @api.depends_context("uid")
    def _compute_button_is_show(self):
        self.ensure_one()
        # Check user có trong ds duyệt và chưa duyệt
        self.th_button_is_show = any(
            t.user_id.id == self._uid and not t.th_is_approved
            for t in self.th_zns_template_approval_ids
        )
    th_button_is_show = fields.Boolean(compute=_compute_button_is_show)

    # Chỉ đọc các trường khi trạng thái khác bản nháp và không phải người tạo
    def _compute_readonly_domain(self):
        for rec in self:
            user = self.env.user

            # Nếu trạng thái khác draft, tất cả đều readonly
            if rec.state != "draft":
                rec.readonly_domain = json.dumps([])
                continue

            # Nếu là người tạo → có thể sửa
            if rec.create_uid.id == user.id:
                rec.readonly_domain = False
                continue

            # Nếu là manager hoặc admin → có thể sửa
            if user.has_group('th_zns.group_zns_manager') or user.has_group('th_zns.group_zns_admin'):
                rec.readonly_domain = False
                continue

            # Còn lại (không phải người tạo, cũng không phải manager/admin) → readonly
            rec.readonly_domain = json.dumps([])

    readonly_domain = fields.Char(compute=_compute_readonly_domain)

    # Hàm chuyển trạng thái từ draft --> waiting
    def action_internal_waiting(self):
        self.ensure_one()
        if not self.th_body_title:
            raise ValidationError("Vui lòng tạo mẫu tin trước khi gửi duyệt")
        missing_default_param = self.th_template_param_ids.filtered(lambda p: not p.th_default_value)
        if missing_default_param:
            raise ValidationError("Vui lòng nhập đầy đủ dữ liệu mẫu cho tất cả tham số.")
        # Tìm đến trưởng nhóm của đội
        leader = self.th_team_id.th_leader_id
        # # Tìm những người dùng có quyền admin trong module
        # th_zns_admins = self.env.ref("th_zns.group_zns_admin").users
        # Kiểm tra xem có cần admin phê duyệt không
        approver_ids = self.env['ir.config_parameter'].sudo().get_param('th_required_approver_ids')
        approver_ids = eval(approver_ids or '[]')
        th_zns_admins = self.env['res.users'].browse(approver_ids)
        # Lấy ra danh sách người duyệt mẫu
        approver_users = set()
        if leader:
            approver_users.add(leader)
        if th_zns_admins:
            approver_users.update(th_zns_admins)
        if not approver_users:
            raise ValidationError("Không tìm thấy trưởng nhóm/ admin để phê duyệt mẫu")
        # Tạo bản ghi phê duyệt và activity gửi thông báo
        approver_values = []
        for approver in approver_users:
            # Gửi thông báo cho người duyệt
            self.activity_schedule(
                activity_type_id=self.env.ref("mail.mail_activity_data_todo").id,
                summary="Yêu cầu phê duyệt mẫu ZNS",
                note=f'Mẫu ZNS "{self.name}" cần được phê duyệt.',
                user_id=approver.id,
            )
            # Thêm người duyệt
            approver_values.append({"th_zns_template_id": self.id, "user_id": approver.id})
        # Xóa ds cũ và tạo danh sách phê duyệt mới
        self.th_zns_template_approval_ids.unlink()
        self.env["th.zns.template.approval"].create(
            approver_values
        )
        # Chuyển trạng thái
        if self.state == "draft":
            self.state = "waiting"

    # Hàm chuyển trạng thái từ waiting --> oa_waiting
    def action_oa_waiting(self):
        self.ensure_one()
        # Kiểm tra và cập nhật phê duyệt
        template_approval = self.th_zns_template_approval_ids.search(
            [("user_id", "=", self._uid)]
        )
        if template_approval:
            template_approval.write({"th_is_approved": True})
        else:
            raise ValidationError("Chỉ những người có trong danh sách duyệt mới được duyệt!")
        # Kiểm tra tất cả người trong danh sách duyệt
        if all(t.th_is_approved for t in self.th_zns_template_approval_ids):
            # Chuyển đổi trạng thái
            if self.state == "waiting":
                self.state = "oa_waiting"

    def action_open_reason_refuse_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Lý do từ chối",
            "res_model": "th.reason.refuse.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"template_id": self.id},
        }

    # @api.depends("th_oa_id")
    # def compute_th_tag(self):
    #     for rec in self:
    #         if rec.th_oa_id:
    #             rec.th_tag = rec.th_oa_id.th_tag
    #         else:
    #             rec.th_tag = False

    # Hàm đưa trạng thái về nháp
    def action_draft(self):
        self.ensure_one()
        # kiểm tra mẫu có đang được sử dụng ở chiến dịch gửi tin nào không
        template_campaign = self.env["th.zns.campaign"].search(
            domain=[("th_zns_template_id", "=", self.id)]
        )
        if template_campaign:
            raise ValidationError(
                f"Mẫu đang được sử dụng ở các chiến dịch: {[t.name for t in template_campaign]}"
            )
        else:
            self.state = "draft"
            self.th_zns_template_approval_ids.unlink()

    def action_deactivate(self):
        self.ensure_one()
        # kiểm tra mẫu có đang được sử dụng ở chiến dịch gửi tin nào không
        template_campaign = self.env["th.zns.campaign"].search(
            domain=[("th_zns_template_id", "=", self.id)]
        )
        if template_campaign:
            raise ValidationError(
                f"Mẫu đang được sử dụng ở các chiến dịch: {[t.name for t in template_campaign]}"
            )
        else:
            self.state = "deactivate"

    def action_reactivate(self):
        self.ensure_one()
        if self.state != "deactivate":
            raise ValidationError("Chỉ có thể tái kích hoạt mẫu đang ở trạng thái Huỷ kích hoạt!")
        self.state = "approved"

    # Mở rộng Bỏ lưu trữ
    def action_unarchive(self):
        for rec in self:
            if rec.th_status_from_zalo in (("oa_disabled","oa_deleted")):
                rec.th_status_from_zalo = False
                rec.active = "True"
                rec.th_cost_template = False
                rec.reason_refuse = False
                rec.th_preview_url = False
                rec.th_zns_template_approval_ids.unlink()
            elif not rec.th_status_from_zalo:
                rec.active = "True"
        return super().action_unarchive()
