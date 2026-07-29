from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import UserError, ValidationError

from odoo.exceptions import ValidationError



class ThSplitReceiptBook(models.TransientModel):
    _name = 'th.split.receipt.book'
    _description = 'Tách phiếu'

    th_amount = fields.Monetary("Số tiền trong phiếu")
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.ref('base.VND'),
        readonly=True
    )
    th_amount_split = fields.Monetary("Số tiền tách", required=True)

    th_account_move_id = fields.Many2one("account.move", string="Hóa đơn")

# Ràng buộc số tiền tách
    @api.constrains('th_amount_split', 'th_amount')
    def _check_amount_split(self):
        for record in self:
            if record.th_amount_split <= 0:
                raise ValidationError("Số tiền tách không được bằng 0 hoặc nhỏ hơn.")
            if record.th_amount_split > record.th_amount:
                raise ValidationError("Số tiền tách không thể lớn hơn số tiền trong phiếu.")

# Nút tách phiếu
    def action_split_receipt(self):
        split_id = self.env['th.receipt.expenditure.book'].browse(self._context.get('active_id'))
        # Tạo mới 1 phiếu thu
        new_book_id = split_id.copy()
        # số tiền tách
        split_amount = split_id.th_amount - self.th_amount_split

        val_old = {'th_amount': split_amount}
        val_new = {'th_amount': self.th_amount_split,'th_account_move_id': split_id.th_account_move_id.id if not self.th_account_move_id else self.th_account_move_id.id}
        # Kiểm tra nếu không đúng loại hóa đơn thì báo
        if ((split_id.sudo().th_account_move_id.move_type != self.th_account_move_id.move_type
            or split_id.sudo().th_account_move_id.th_account_move != self.th_account_move_id.th_account_move)
            and self.th_account_move_id.move_type):
            raise ValidationError("Loại hóa đơn khác nhau! Không thể tách! Kiểm tra lại hóa đơn thu, chi hoặc module")
        # Cập nhật lại tiền cho 2 phiếu sau khi tách
        new_book_id.sudo().write(val_new)
        split_id.sudo().write(val_old)

        # Xóa toàn bộ bút toán của cả 2 phiếu
        split_id.th_account_move_line_ids.sudo().unlink()
        new_book_id.th_account_move_line_ids.sudo().unlink()

        # lognote trên phiếu
        new_book_id.sudo().message_post(body=f"Phiếu thu đã tách ra: {new_book_id.name} với số tiền {self.th_amount_split}")
        split_id.sudo().message_post(body=f"Phiếu thu đã tách ra: {new_book_id.name} với số tiền {self.th_amount_split}")
        # lognote trên hóa đơn
        split_id.sudo().th_account_move_id.message_post(body=f"Phiếu thu đã tách ra: {new_book_id.name} với số tiền {self.th_amount_split}")
        self.th_account_move_id.message_post(body=f"Phiếu thu đã tách ra: {new_book_id.name} với số tiền {self.th_amount_split}")
        return True

