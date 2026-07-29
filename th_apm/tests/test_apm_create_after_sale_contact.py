from datetime import date

from odoo.tests import TransactionCase, tagged
from .test_apm_payment import TestAPMPaymentBase

@tagged('after_sale_contact')
class TestAfterSaleContact(TestAPMPaymentBase):
    """
    TC01: Kiểm tra chức năng tạo liên hệ sau bán.
    TC02: Kiểm tra chức năng tạo liên hệ sau bán với đơn hàng chưa thanh toán.
     python odoo-bin -c samdev.conf -d samdev002 --test-enable --test-tags after_sale_contact --stop-after-init
    """

    def test_01_create_sales_contact(self):
        """Kiểm tra xem liên hệ sau bán được tạo thành công và hiển thị đúng."""
        self.create_sale_order()

        # Tạo phiếu thu chi với số tiền ít hơn hóa đơn (thanh một phần)
        self.receipt = self.env['th.receipt.expenditure.book'].create({
            'name': 'PTC0055',
            'th_amount': 1000000,  # Thanh toán đủ
            'th_account_move_id': self.sale_order.invoice_ids.id,
            'th_payment_type': 'inbound',
            'th_link_state': True,
            'th_accounting_date': date.today(),
        })
        # Kiểm tra khách hàng có trong danh sách liên hệ sau bán
        print("Trạng thái thanh toán ", self.sale_order.invoice_ids.th_payment_status)

        after_sale_contacts = self.env['res.partner'].search([
            ('id', '=', self.sale_order.partner_id.id),
        ])
        self.assertTrue(after_sale_contacts.th_is_order_apm, 'Khách hàng không có trong danh sách liên hệ sau bán')

    def test_02_create_sales_contact(self):
        """Kiểm tra xem liên hệ sau bán được tạo với đơn hàng chưa thanh toán."""
        self.create_sale_order()

        # Tạo phiếu thu chi với số tiền 0 (chưa thanh toán)
        self.receipt = self.env['th.receipt.expenditure.book'].create({
            'name': 'PTC0055',
            'th_amount': 0,  # Chưa thanh toán
            'th_account_move_id': self.sale_order.invoice_ids.id,
            'th_payment_type': 'inbound',
            'th_link_state': True,
            'th_accounting_date': date.today(),
        })
        # Kiểm tra khách hàng có trong danh sách liên hệ sau bán
        print("Trạng thái thanh toán ", self.sale_order.invoice_ids.th_payment_status)

        after_sale_contacts = self.env['res.partner'].search([
            ('id', '=', self.sale_order.partner_id.id),
        ])
        self.assertTrue(not after_sale_contacts.th_is_order_apm, 'Khách hàng có trong danh sách liên hệ sau bán')

