from odoo import models, fields

class ZnsButton(models.Model):
    _name = "th.zns.button"
    _description = "ZNS Button"

    name = fields.Char(string="Tên nút", store=True)
    th_action = fields.Char(string="Hành động", store=True)
    th_type = fields.Selection(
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
    th_zns_template_id = fields.Many2one(
        comodel_name="th.zns.template", string="Mẫu ZNS", store=True
    )
