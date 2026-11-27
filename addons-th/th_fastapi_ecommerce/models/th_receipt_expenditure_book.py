from odoo import models, api, fields


class ThReceiptExpenditureBook(models.Model):
    _name = "th.receipt.expenditure.book"
    _inherit = ["th.receipt.expenditure.book"]

    def create_vnpay_receipt(self, order, data, account_journal):
        """Tạo phiếu thu cho giao dịch VNPay"""
        order = self.env['sale.order'].browse(order)
        if not order:
            raise ValueError("Không tìm thấy đơn hàng với ID {}".format(order))

        if not order.invoice_ids:
            raise ValueError("Đơn hàng không có hóa đơn.")

        amount = data.get('amount')
        log = data.get('log')
        payment_method = data.get('payment_method')

        if amount is None:
            raise ValueError("Không có giá trị amount trong data.")
        if log is None:
            raise ValueError("Không có giá trị log trong data.")
        if payment_method is None:
            raise ValueError("Không có giá trị payment_method trong data.")
        # Tạo phiếu thu
        receipt = self.sudo().create({
            'th_payment_type': 'inbound',
            'th_account_move_id': order.invoice_ids.id,
            'th_accounting_date': fields.Date.today(),
            'th_account_journal_id': account_journal,
            'th_amount': amount,
            'th_description': log,
            'th_payment_method': payment_method
        })
        return receipt