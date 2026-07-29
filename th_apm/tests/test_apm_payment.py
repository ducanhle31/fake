from datetime import date
from odoo.tests import TransactionCase, tagged
from odoo.exceptions import UserError
# ============================================================
#  Lệnh chạy tất cả các case:
#   python odoo-bin -c samdev.conf -d samdev002 --test-enable --test-tags apm_payment --stop-after-init
# ============================================================

# ============================================================
#  BASE CLASS: Dùng chung setup dữ liệu & hàm tạo đơn hàng
# ============================================================
class TestAPMPaymentBase(TransactionCase):
    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
        super().setUpClass()

        # Tạo module APM
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')

        # Tạo dòng sản phẩm
        cls.origin_vmc = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_vmc:
            cls.origin_vmc = cls.env['th.origin'].create({
                'name': cls.env.ref('th_setup_parameters.th_origin_vstep').name,
                'th_code': cls.env.ref('th_setup_parameters.th_origin_vstep').name,
                'th_use_duplicate_check': True,
            })

        cls.origin_vstep = cls.env.ref('th_setup_parameters.th_origin_vstep', raise_if_not_found=False)
        if not cls.origin_vstep:
            cls.origin_vstep = cls.env['th.origin'].create({
                'name': cls.env.ref('th_setup_parameters.th_origin_vstep').name,
                'th_code': cls.env.ref('th_setup_parameters.th_origin_vstep').name,
                'th_use_duplicate_check': True,
            })

        # Tạo kênh thông tin
        cls.channel = cls.env['th.info.channel'].create({
            'name': 'Test Channel',
        })

        # Tạo đơn vị sở hữu
        cls.ownership_unit = cls.env['th.ownership.unit'].create({
            'name': 'AUM',
            'th_code': 'AUM',
            'th_type': 'aum',
        })

        # Tạo nhóm trạng thái
        cls.status_category = cls.env.ref('th_apm.th_no_process_category', raise_if_not_found=False)
        if not cls.status_category:
            cls.status_category = cls.env['th.status.category'].create({
                'name': 'Chưa xử lý',
                'th_type': 'apm',
                'th_categ_after_sale': False,
            })

        # Tạo trạng thái chi tiết
        cls.status_detail = cls.env.ref('th_apm.th_no_process_detail', raise_if_not_found=False)
        if not cls.status_detail:
            cls.status_detail = cls.env['th.status.detail'].create({
                'name': 'Chưa xử lý',
                'th_status_category_id': cls.status_category.id,
            })

        # Tìm hoặc tạo mối quan hệ (stage)
        cls.stage = cls.env['th.apm.level'].search([('th_first_status', '=', True)], limit=1)
        if not cls.stage:
            cls.stage = cls.env['th.apm.level'].create({
                'name': 'L1 - Khách hàng tiềm năng',
                'th_first_status': True,
                'th_origin_ids': [(6, 0, [cls.origin_vmc.id, cls.origin_vstep.id])],
            })

        # Liên kết status detail với stage
        cls.status_detail.write({
            'th_apm_level_ids': [(6, 0, [cls.stage.id])]
        })

        # Tạo nhóm sản phẩm
        cls.product_category = cls.env['product.category'].create({
            'name': 'Test Product Category',
            'th_module_ids': [(6, 0, [cls.apm_module.id])],
            'th_origin_ids': [(6, 0, [cls.origin_vmc.id])],
        })

        # Tạo sản phẩm
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product',
            'categ_id': cls.product_category.id,
            'sale_ok': True,
            'list_price': 1000000,
        })

        # Tạo đội chăm sóc và user
        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test Manager',
            'login': 'test_manager@test.com',
            'email': 'test_manager@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_leader').id])],
        })

        cls.user_member = cls.env['res.users'].create({
            'name': 'Test Member',
            'login': 'test_member@test.com',
            'email': 'test_member@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_user').id])],
        })

        cls.apm_dividing_ring = cls.env['th.apm.dividing.ring'].create({
            'name': 'Vòng chia APM',
            'th_origin_id': cls.origin_vmc.id,
            'th_is_opportunity_dividing': True,
            'th_user_ids': [(6, 0, [cls.user_member.id])],
        })

        # Tạo chiến dịch
        cls.campaign = cls.env['th.apm.campaign'].create({
            'name': 'Test Campaign',
            'state': 'approve',
            'th_origin_id': cls.origin_vmc.id,
            'th_product_category_id': cls.product_category.id,
            'th_product_ids': [(6, 0, [cls.product.id])],
            'th_apm_divide_ring_ids': [(6, 0, [cls.apm_dividing_ring.id])],
            'th_divide': 'automatic',
        })

        # Tạo khách hàng test
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Customer',
            'phone': '0236102361',
            'email': 'test@test.com',
            'th_module_ids': [(6, 0, [cls.apm_module.id])],
        })

    def test_01_create_apm_lead_success(self):
        # Chuẩn bị dữ liệu
        partner_data = {
            'name': 'Test 23/6-1',
            'phone': '0987123456',
            'email': 'test23@example.com',
            'th_module_ids': [(6, 0, [self.apm_module.id])],
        }
        partner = self.env['res.partner'].create(partner_data)

        # Tạo cơ hội APM với đầy đủ thông tin bắt buộc
        apm_data = {
            'th_partner_id': partner.id,
            'th_campaign_id': self.campaign.id,
            'th_origin_id': self.origin_vmc.id,
            'th_channel_id': self.channel.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_status_category_id': self.status_category.id,
            'th_status_detail_id': self.status_detail.id,
            'th_stage_id': self.stage.id,
            'th_apm_dividing_ring_id': self.apm_dividing_ring.id,
            'th_description': 'Test mô tả cơ hội',
        }

        # Thực hiện tạo cơ hội
        apm_lead = self.env['th.apm'].create(apm_data)

    def _create_l8_stage_for_sale_order(self):

        l8_stage = self.env['th.apm.level'].search([('name', '=', 'L8'),
                                                    ('th_can_create_order', '=', True)], limit=1)
        if not l8_stage:
            l8_stage = self.env['th.apm.level'].create({
                'name': 'L8',
                'th_can_create_order': True,
                'th_origin_ids': [(6, 0, [self.origin_vmc.id])],
            })
        return l8_stage

    def create_sale_order(self):
        """Tạo đơn hàng từ cơ hội APM và xác nhận."""
        self.test_01_create_apm_lead_success()

        apm_lead = self.env['th.apm'].search([], order='id desc', limit=1)
        self.assertTrue(apm_lead.exists(), "Cơ hội APM phải tồn tại để tạo đơn hàng")

        apm_lead.write({
            'th_product_ids': [(6, 0, [self.product.id])]
        })

        l8_stage = self._create_l8_stage_for_sale_order()
        apm_lead.write({'th_stage_id': l8_stage.id})
        self.assertEqual(apm_lead.th_stage_id.name, 'L8', "Cơ hội phải ở trạng thái L8 để tạo đơn hàng")

        action_result = apm_lead.action_create_order()
        context = action_result.get('context', {})

        sale_order_data = {
            'partner_id': context.get('default_partner_id'),
            'th_apm_id': context.get('default_th_apm_id'),
            'th_origin_id': context.get('default_th_origin_id'),
            'th_ownership_unit_id': context.get('default_th_ownership_unit_id'),
            'order_line': context.get('default_order_line', []),
        }

        # 🔹 Gán vào self để có thể dùng ở hàm khác
        self.sale_order = self.env['sale.order'].create(sale_order_data)

        print("==========================================")
        print(f"Đơn hàng được tạo: {self.sale_order.name}")
        print("==========================================")

        original_setattr = type(self.sale_order).__setattr__

        def patched_setattr(self, name, value):
            if name == 'th_invoice_code':
                return
            return original_setattr(self, name, value)

        type(self.sale_order).__setattr__ = patched_setattr
        try:
            self.sale_order.action_confirm()
        finally:
            type(self.sale_order).__setattr__ = original_setattr

        print("Số tiền hóa đơn phải trả:", self.sale_order.order_line.price_unit)


# ============================================================
#  TEST CASE 2: THANH TOÁN DƯ
# ============================================================
    """Test thay đổi trạng thái đơn hàng từ chưa thanh toán sang thanh toán dư.
    python odoo-bin -c samdev.conf -d samdev002 --test-enable --test-tags apm_payment_overpaid_status --stop-after-init
    """
@tagged('apm_payment', 'apm_payment_overpaid_status')
class TestAPMPaymentOverpaidStatus(TestAPMPaymentBase):
    def test_01_payment_overpaid_should_update_status(self):
        self.create_sale_order()
        # Tạo phiếu thu chi vượt số tiền hóa đơn
        self.receipt = self.env['th.receipt.expenditure.book'].create({
            'name': 'PTC005',
            'th_amount': 1200000,  # Thanh toán dư
            'th_account_move_id': self.sale_order.invoice_ids.id,
            'th_payment_type': 'inbound',
            'th_link_state': True,
            'th_accounting_date': date.today(),
        })

        print("Trạng thái thanh toán", self.sale_order.invoice_ids.th_payment_status)
        # Kiểm tra trạng thái cuối cùng
        self.assertEqual(self.sale_order.invoice_ids.th_payment_status, 'over_payment',
                         f"th_payment_status phải là 'over_payment'. Hiện tại: {self.sale_order.invoice_ids.th_payment_status}")

        self.assertEqual(self.sale_order.th_payment_invoice_status, 'over_payment',
                         f"Đơn hàng phải ở trạng thái 'over_payment'. Hiện tại: {self.sale_order.th_payment_invoice_status}")

#  TEST CASE 1: THANH TOÁN ĐỦ
# ============================================================
@tagged('apm_payment', 'apm_payment_fully_paid_status')
class TestAPMPaymentFullyPaidStatus(TestAPMPaymentBase):
    """Test thay đổi trạng thái đơn hàng từ chưa thanh toán sang thanh toán đủ."""

    def test_01_payment_fully_paid_should_update_status(self):
        """Kiểm tra trạng thái hóa đơn & đơn hàng chuyển sang paid."""
        # Tái sử dụng logic tạo đơn hàng từ test trước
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
        print("Trạng thái thanh toán", self.sale_order.invoice_ids.th_payment_status)
        # Kiểm tra trạng thái cuối cùng
        self.assertEqual(self.sale_order.invoice_ids.th_payment_status, 'paid',
                         f"th_payment_status phải là 'paid'. Hiện tại: {self.sale_order.invoice_ids.th_payment_status}")

        self.assertEqual(self.sale_order.th_payment_invoice_status, 'paid',
                         f"Đơn hàng phải ở trạng thái 'paid'. Hiện tại: {self.sale_order.th_payment_invoice_status}")




# ============================================================
#  TEST CASE 3: THANH TOÁN MỘT PHẦN
# ============================================================
@tagged('apm_payment', 'apm_payment_partial_status')
class TestAPMPaymentPartialStatus(TestAPMPaymentBase):
    """Test thay đổi trạng thái đơn hàng từ chưa thanh toán sang thanh toán một phần.
    python odoo-bin -c samdev.conf -d samdev002 --test-enable --test-tags apm_payment_partial_status --stop-after-init
    """

    def test_01_payment_partial_should_update_status(self):
        """Kiểm tra trạng thái đơn hàng và hóa đơn thay đổi thành thanh toán một phần khi thanh toán ít hơn số tiền hóa đơn"""
        # Tái sử dụng logic tạo đơn hàng từ test trước
        self.create_sale_order()

        # Tạo phiếu thu chi với số tiền ít hơn hóa đơn (thanh một phần)
        self.receipt = self.env['th.receipt.expenditure.book'].create({
            'name': 'PTC0055',
            'th_amount': 900000,  # Thanh toán thiếu 100,000
            'th_account_move_id': self.sale_order.invoice_ids.id,
            'th_payment_type': 'inbound',
            'th_link_state': True,
            'th_accounting_date': date.today(),
        })
        print("Trạng thái thanh toán", self.sale_order.invoice_ids.th_payment_status)
        # Kiểm tra trạng thái cuối cùng
        self.assertEqual(self.sale_order.invoice_ids.th_payment_status, 'partial',
                         f"th_payment_status phải là 'partial'. Hiện tại: {self.sale_order.invoice_ids.th_payment_status}")

        self.assertEqual(self.sale_order.th_payment_invoice_status, 'partial',
                         f"Đơn hàng phải ở trạng thái 'partial'. Hiện tại: {self.sale_order.th_payment_invoice_status}")
