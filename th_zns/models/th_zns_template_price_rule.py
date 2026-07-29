from odoo import fields, models, api
from odoo.exceptions import ValidationError


class ModelName(models.Model):
    _name = 'th.zns.template.price.rule'
    _description = 'ZNS Template Pricing Configuration'

    th_category = fields.Selection([('template', 'Mẫu'), ('button', 'Nút thao tác')],
                                     string='Loại chi phí', store=True)
    th_template_type = fields.Selection(
        selection=[("1", "ZNS tùy chỉnh"), ("2", "ZNS xác thực"), ("3", "ZNS yêu cầu thanh toán"),
                   ("4", "ZNS voucher"), ("5", "ZNS Đánh giá dịch vụ")],
        string="Loại mẫu", store=True
    )
    th_button_type = fields.Selection(
        [
            ("1", "Đến trang của doanh nghiệp"),
            ("2", "Gọi điện"),
            ("3", "Đến trang thông tin OA"),
            ("4", "Đến ứng dụng Zalo Mini App của doanh nghiệp"),
            ("5", "Đến trang tải ứng dụng"),
            ("6", "Đến trang phân phối sản phẩm"),
            ("7", "Đến trang web/Zalo Mini App khác"),
            ("8", "Đến ứng dụng khác"),
            ("9", "Đến bài viết của doanh nghiệp")
        ],
        string="Loại nút",
        store=True,
    )
    th_price = fields.Float(string="Giá (VNĐ)", required=True)
    _sql_constraints = [
        # Không cho trùng loại template
        ('unique_template', 'unique(th_template_type)',
         'Đã tồn tại bản ghi cho loại mẫu này.'),
        # Không cho trùng loại button
        ('unique_button', 'unique(th_button_type)',
         'Đã tồn tại bản ghi cho loại nút này.')
    ]

    @api.constrains('th_category', 'th_template_type', 'th_button_type')
    def _check_required_fields(self):
        for rec in self:
            if rec.th_category == 'template' and not rec.th_template_type:
                raise ValidationError("Bạn phải chọn Loại mẫu khi Loại chi phí là 'Mẫu'.")
            if rec.th_category == 'button' and not rec.th_button_type:
                raise ValidationError("Bạn phải chọn Loại nút khi Loại chi phí là 'Nút thao tác'.")
