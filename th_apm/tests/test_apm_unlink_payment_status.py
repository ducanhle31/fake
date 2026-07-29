from odoo.tests import TransactionCase, tagged


@tagged('apm_unlink_payment_status')
class TestAPMUnlinkPaymentStatus(TransactionCase):
    """
    TC04:Kiểm tra thay đổi trạng thái thanh toán từ 'đã thanh toán'
    sang 'hủy thanh toán' khi hủy liên kết Sổ thu chi.
    """

    def setUp(self):
        super().setUp()
        # Tạo khách hàng test
        self.partner = self.env['res.partner'].create({
            'name': 'Khách hàng test',
        })

        # Tạo sản phẩm test
        self.product = self.env['product.product'].create({
            'name': 'Sản phẩm Test',
            'list_price': 1000000,
            'invoice_policy': 'order'
        })

        # Tạo đơn hàng thủ công
        self.sale_order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 1,
                'price_unit': 1000000,
            })]
        })
        # Xác nhận đơn hàng với context để bỏ qua tự động lập hóa đơn
        self.sale_order.action_confirm()
        print(f"Trạng thái đơn hàng: {self.sale_order.state}")
        print(f"Trạng thái lập hóa đơn: {self.sale_order.invoice_status}")
        print(f"Số lượng dòng đơn hàng: {len(self.sale_order.order_line)}")
        print(f"Hóa đơn hiện có: {self.sale_order.invoice_ids}")

        # Xóa các hóa đơn hiện có (nếu có)
        # if self.sale_order.invoice_ids:
        #     self.sale_order.invoice_ids.unlink()

        # Kiểm tra trạng thái lập hóa đơn
        # self.assertEqual(self.sale_order.invoice_status, 'to invoice',
        #                  f"Đơn hàng phải ở trạng thái 'to invoice'. Trạng thái hiện tại: {self.sale_order.invoice_status}")
        #
        # # Tạo hóa đơn
        # try:
        #     self.invoice = self.sale_order._create_invoices()
        #     self.invoice.action_post()  # Đưa hóa đơn về trạng thái 'posted'
        # except Exception as e:
        #     self.fail(f"Lỗi khi tạo hóa đơn: {str(e)}")

        #  Đưa hóa đơn về trạng thái 'posted' (sử dụng logic tạo đơn hàng sẽ tự tạo hóa đơn và xác nhận)
        self.sale_order.invoice_ids[0].action_post()
        # Tạo phiếu thu chi
        self.receipt = self.env['th.receipt.expenditure.book'].create({
            'name': 'PTC001',
            'th_account_move_id': self.sale_order.invoice_ids[0].id,  # Sử dụng ID của hóa đơn
            'th_amount': 1000000,
            'th_link_state': True,
        })

    def test_01_unlink_payment_should_unpaid_order(self):
        """Khi hủy liên kết, đơn hàng phải về trạng thái not_paid"""
        self.receipt.action_change_link_state()

        self.assertEqual(self.sale_order.th_status_payment_invoiced, 'not_paid', "Đơn hàng phải về trạng thái not_paid")
