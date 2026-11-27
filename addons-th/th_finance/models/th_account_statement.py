import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError

INVOICE_REGEX = re.compile(
    r'INV\d{4}\d+',
    re.IGNORECASE
)

class ThAccountStatement(models.Model):
    _name = "th.account.statement"
    _description = "Sao kê"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = "th_reference_invoice"
    _order = "create_date desc"

    th_payment_date = fields.Date(string="Ngày thanh toán", tracking=True)
    th_account_journal_id = fields.Many2one(comodel_name="account.journal", string="Sổ nhật ký", required=True, tracking=True)
    th_description = fields.Char(string="Nội dung sao kê", required=True, tracking=True)
    th_amount = fields.Float(string="Số tiền", default=0.0, required=True, tracking=True)
    th_reference_invoice = fields.Char(string="Mã tham chiếu hóa đơn", compute="_compute_th_reference_invoice", store=True, index=1, tracking=True)
    th_account_invoice_ids = fields.Many2many(comodel_name="account.move", string="Hóa đơn", tracking=True)
    th_note = fields.Text(string="Ghi chú", tracking=True)
    th_receipt_number = fields.Integer(string="Số phiếu thu", default=0, tracking=True)
    # Đơn vị sử dụng - lấy theo sổ nhật ký để phân tách sao kê theo đơn vị trưởng
    th_origin_id = fields.Many2one(
        comodel_name='th.origin',
        string='Đơn vị',
        related='th_account_journal_id.th_origin_id',
        store=True,
        index=True,
    )
    state = fields.Selection(
        selection=[
            ("draft","Nháp"),
            ("confirmed","Đã xác nhận"),
            ("receipt_created","Đã tạo phiếu thu"),
        ],
        string="Trạng thái",
        default="draft",
        store=True, 
        tracking=True
    )
    th_state_link_invoice = fields.Selection(
        selection=[
            ("success","Thành công"),
            ("failed","Không thành công"),
            ("undefined","Chưa xác định"),
        ],
        string="Trạng thái liên kết hóa đơn",
        store=True,
        tracking=True)
    th_link_status = fields.Selection(
        selection=[
            ("paid_invoice_before", "Hóa đơn đã thanh toán trước đó"),
            ("paid_multiple_invoices", "Thanh toán nhiều hóa đơn"),
            ("missing_reference", "Không tìm được mã"),
        ],
        string="Tình trạng liên kết",
        tracking=True
    )

    # Hàm tính mã tham chiếu hóa đơn theo nội dung sao kê
    @api.depends('th_description')
    def _compute_th_reference_invoice(self):
        for rec in self:
            rec.th_reference_invoice = False
            desc = rec.th_description or ''
            match = INVOICE_REGEX.search(desc)
            if match:
                rec.th_reference_invoice = match.group(0)

    # Hàm đánh dấu hàng loạt trạng thái liên kết hóa đơn là chưa xác định
    def action_undefined_state_link_invoice(self):
        self.filtered(
            lambda rec: rec.th_state_link_invoice == "failed"
            and rec.th_link_status == "missing_reference"
        ).write({"th_state_link_invoice": "undefined", "th_link_status": False})


    # Hàm kiểm tra số phiếu thu không được phép nhập < 0
    @api.constrains("th_receipt_number")
    def _constrains_th_receipt_number(self):
        for rec in self:
            if rec.th_receipt_number < 0:
                raise ValidationError("Số phiếu thu không được < 0")

    # Sửa logic hàm create
    @api.model
    def create(self, vals):
        if not vals.get("th_payment_date"):
            vals["th_payment_date"] = fields.Date.today()
        return super().create(vals)
