from odoo import fields, models

class ZnsParam(models.Model):
    _name = 'th.zns.param'
    _description = 'ZNS Param'

    # Nhãn tham số
    # name = fields.Char('Nhãn tham số', store=True, required=True)
    name = fields.Selection(
        selection=[
            ("1","Tên khách hàng"),
            ("2","Số điện thoại"),
            ("3","Địa chỉ"),
            ("4","Mã số"),
            ("5","Nhãn tùy chỉnh"),
            ("6","Trạng thái giao dịch"),
            ("7","Thông tin liên hệ"),
            ("8","Giới tính / Danh xưng"),
            ("9","Tên sản phẩm / Thương hiệu"),
            ("10","Số lượng / Số tiền"),
            ("11","Thời gian"),
            ("12","OTP"),
            ("13","URL"),
            ("14","Tiền tệ"),
            ("15","Bank transfer note"),
        ],
        string="Nhãn tham số",
        store=True,
        required=True
    )
    # Tham số
    th_key = fields.Char('Tham số', store=True, required=True)
    # Giới hạn
    th_limit = fields.Integer('Giới hạn', store=True, required=True)

    # Ràng buộc "Tham số" chỉ tồn tại duy nhất một lần
    _sql_constraints = [
        ('unique_th_key', 'UNIQUE(th_key)', 'Tham số chỉ tồn tại duy nhất một lần!')
    ]

    def name_get(self):
        result = []
        for rec in self:
            label = dict(self._fields["name"].selection).get(rec.name)
            result.append((rec.id, label))
        return result

