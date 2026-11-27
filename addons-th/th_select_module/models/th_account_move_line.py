from odoo import models, fields, api


class ThAccountMoveLine(models.Model):
    _name = 'th.account.move.line'
    _description = 'Bút toán kế toán'

    th_move_id = fields.Many2one('account.move', string='Hóa đơn', index=True, related='th_receipt_expenditure_book_id.th_account_move_id', store=True)

    # Liên kết với bảng `account.account` (tài khoản kế toán)
    th_account_id = fields.Many2one('account.account', string='Tài khoản kế toán',index=True)

    # Liên kết với bảng `res.partner` (đối tác)
    th_partner_id = fields.Many2one('res.partner', string='Khách hàng', related='th_move_id.partner_id',store=True,index=True)

    # Thêm trường sản phẩm (liên kết với bảng product.product)
    th_product_id = fields.Many2one('product.product', string='Sản phẩm', index=True)

    # Trường nợ (debit)
    th_debit = fields.Monetary(string='Nợ (Debit)', default=0.0)
    th_account_debit_id = fields.Many2one('account.account', string="TK nợ", index=True, help="Tài khoản nợ liên quan")

    # Trường có (credit)
    th_credit = fields.Monetary(string='Có (Credit)', default=0.0)
    th_account_credit_id = fields.Many2one('account.account', string="TK có", index=True, help="Tài khoản có liên quan")

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.ref('base.VND'),
        readonly=True
    )

    # Mô tả dòng bút toán
    th_name = fields.Char(string='Mô tả')

    th_amount_total = fields.Monetary(string="Số tiền", default=0.0)

    th_receipt_expenditure_book_id = fields.Many2one('th.receipt.expenditure.book', string='Phiếu thu')

    # Ngày của dòng bút toán
    th_accounting_date = fields.Date(string='Ngày nhận tiền',related='th_receipt_expenditure_book_id.th_accounting_date',store=True,index=True)

    # Liên kết với bảng `account.tax` (nếu có thuế)
    th_tax_line_id = fields.Many2one('account.tax', string='Thuế (nếu có)')

    # Liên kết với bảng `account.analytic.account` (tài khoản phân tích nếu có)
    th_analytic_account_id = fields.Many2one('account.analytic.account', string='Tài khoản phân tích')
    
    # Doanh thu của Trường và doanh thu AUM trong bảng bút toán
    th_revenue_school = fields.Monetary(string='Doanh thu Trường', default=0.0)
    th_revenue_aum = fields.Monetary(string='Doanh thu AUM', default=0.0)

    # Đánh dấu bút toán dư
    is_outstanding = fields.Boolean(
        string="Bút toán dư",
        default=False,
        index=True
    )

    # Thêm các trường thông tin
    th_account_journal_id = fields.Many2one(
        "account.journal",
        string="Sổ nhật ký",
        related="th_receipt_expenditure_book_id.th_account_journal_id",
        store=True,
        index=True,
    )

    th_receipt_location = fields.Selection(string="Thu tại", related="th_account_journal_id.th_receipt_location")

    th_module = fields.Selection(string="Module", related="th_move_id.th_account_move")

    th_invoice_birthday = fields.Date(string="Ngày sinh", related='th_move_id.th_invoice_birthday')
