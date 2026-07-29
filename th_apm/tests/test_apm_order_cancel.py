from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
from odoo.exceptions import ValidationError


#
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_order_cancel --stop-after-init
#


@tagged('apm_order_cancel')
class TestApmOrderCancel(TransactionCase):
    """Test cases cho chức năng hủy đơn hàng APM"""

    def setUp(self):
        super(TestApmOrderCancel, self).setUp()
        # Tạo dữ liệu test
        self.partner = self.env['res.partner'].create({
            'name': 'Khách hàng test',
            'phone': '0987654321',
            'email': 'test@example.com'
        })

        self.product = self.env['product.product'].create({
            'name': 'Sản phẩm test',
            'type': 'service',
            'list_price': 1000000
        })

        # Tạo đơn hàng test
        self.order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 1,
                'price_unit': 1000000
            })]
        })

    def test_cancel_sale_order(self):
        """
        TC: Kiểm tra thay đổi trạng thái đơn hàng từ "Đơn bán hàng" sang "Hủy"
        Steps:
        1. Đưa đơn hàng về trạng thái "Đơn bán hàng"
        2. Thực hiện hành động hủy đơn
        3. Kiểm tra trạng thái sau khi hủy
        """
        # Confirm đơn hàng để chuyển sang trạng thái "Đơn bán hàng"
        self.order.action_confirm()
        self.assertEqual(self.order.state, 'sale',
                         'Đơn hàng phải ở trạng thái "Đơn bán hàng" trước khi hủy')

        # Thực hiện hủy đơn hàng
        self.order._action_cancel()

        # Kiểm tra trạng thái sau khi hủy
        self.assertEqual(self.order.state, 'cancel',
                         'Đơn hàng phải chuyển sang trạng thái "Hủy" sau khi thực hiện hủy')
