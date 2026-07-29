from odoo.tests.common import TransactionCase
from odoo.tests import tagged
import logging
_logger = logging.getLogger(__name__)
#
# python odoo-bin -c samdev.conf -d <database> --test-enable --test-tags apm_platform_create --stop-after-init
#

@tagged('apm_platform_create')
class TestApmLeadCreateFromPlatform(TransactionCase):
    """
    Test cases cho chức năng tạo mới cơ hội APM từ sàn
    Kiểm thử theo testcase TC02: Kiểm tra tạo cơ hội từ sàn

    Testcase mô tả:
    - Chức năng: Tạo cơ hội APM từ sàn
    - Kết quả mong đợi: Tích hợp đơn hàng từ sàn, hệ thống tự động tạo cơ hội
    - Dữ liệu kiểm tra: Cơ hội được tạo thành công và lưu lại các thông tin đã điền gồm
      Tên khách hàng, Số điện thoại, Chiến dịch, Đơn vị sở hữu, Nhóm nguồn
    """

    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu cho cơ hội từ sàn"""
        super().setUpClass()

        # Tạo module APM
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')

        # Tạo dòng sản phẩm OME
        cls.origin_ome = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_ome:
            cls.origin_ome = cls.env['th.origin'].create({
                'name': 'OME',
                'th_code': 'AUM.OME',
                'th_use_duplicate_check': True,
            })
        # Tạo dòng sản phẩm VSTEP
        cls.origin_vstep = cls.env.ref('th_setup_parameters.th_origin_vstep', raise_if_not_found=False)
        if not cls.origin_vstep:
            cls.origin_vstep = cls.env['th.origin'].create({
                'name': 'VSTEP',
                'th_code': 'AUM.VSTEP',
                'th_use_duplicate_check': True,
            })

        # Tạo đơn vị sở hữu AUM
        cls.ownership_unit = cls.env['th.ownership.unit'].create({
            'name': 'AUM',
            'th_code': 'AUM',
            'th_type': 'aum',
        })

        # Tạo nguồn E-Commerce cho sàn
        cls.source_ecommerce = cls.env.ref('th_apm.e-commerce', raise_if_not_found=False)
        if not cls.source_ecommerce:
            cls.source_ecommerce = cls.env['th.source.group'].create({
                'name': 'E-Commerce',
            })

        # Tạo campaign tự động cho sàn
        cls.campaign_auto = cls.env.ref('th_apm.campaign_lead_auto', raise_if_not_found=False)
        if not cls.campaign_auto:
            cls.campaign_auto = cls.env['th.apm.campaign'].create({
                'name': 'Chiến dịch tự chốt',
                'th_system_campaign': True,
                'state': 'approve',
                'th_divide': 'automatic',
            })

        # Tạo đội chăm sóc và user
        cls.user_admin = cls.env['res.users'].create({
            'name': 'Test APM Admin',
            'login': 'test_apm_admin@test.com',
            'email': 'test_apm_admin@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_administrator').id])],
        })

        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test APM Manager',
            'login': 'test_apm_manager@test.com',
            'email': 'test_apm_manager@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_leader').id])],
        })

        cls.user_member = cls.env['res.users'].create({
            'name': 'Test APM Member',
            'login': 'test_apm_member@test.com',
            'email': 'test_apm_member@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_user').id])],
        })

        cls.test_users = [
            ('Nhân viên APM', cls.user_member),
            ('Quản lý APM', cls.user_manager),
            ('Quản trị viên APM', cls.user_admin)
        ]
        cls.origin_cases = [
            ('OME', cls.origin_ome),
            ('VSTEP', cls.origin_vstep),
        ]

    def _prepare_platform_lead_form(self, user, origin):
        """
        Mô phỏng form tạo cơ hội từ sàn bằng .new() và onchange.
        """
        apm_model = self.env['th.apm'].with_user(user)

        apm_lead = apm_model.new({
            'th_ecommerce_platform': True,
            'th_campaign_id': self.campaign_auto.id,
            'th_origin_id': origin.id,
            'th_source_group_id': self.source_ecommerce.id,
            'th_ownership_unit_id': self.ownership_unit.id,
        })

        apm_lead.onchange_th_ecommerce_platform()

        if apm_lead.th_check_phone:
            apm_lead.onchange_th_check_phone()

        if apm_lead.th_check_phone and not apm_lead.th_partner_id:
            partner = self.env['res.partner'].with_user(user).with_context(
                apm_contact=True
            ).create({
                'name': f'Customer Platform {apm_lead.th_check_phone}',
                'phone': apm_lead.th_check_phone,
                'th_module_ids': [(6, 0, [self.apm_module.id])],
            })
            apm_lead.th_partner_id = partner

        return apm_lead

    def _create_platform_lead_by_user(self, user, origin):
        """
        Lưu cơ hội APM từ form vào database bằng đúng user đang test.
        """
        apm_form = self._prepare_platform_lead_form(user, origin)

        apm_data = apm_form._convert_to_write(apm_form._cache)

        apm_lead = self.env['th.apm'].with_user(user).create(apm_data)

        return apm_lead

    def _assert_platform_lead_created_correctly(self, apm_lead, user, origin):
        """
        Kiểm tra cơ hội APM từ sàn được tạo đúng dữ liệu.
        """
        # Kiểm tra kết quả - Cơ hội được tạo thành công
        self.assertTrue(apm_lead.exists(), "Cơ hội APM từ sàn phải được tạo thành công")

        # Kiểm tra người tạo cơ hội
        self.assertEqual(apm_lead.create_uid.id, user.id, "Người tạo cơ hội phải đúng user đang test quyền")

        # Kiểm tra trường th_ecommerce_platform được tích
        self.assertTrue(apm_lead.th_ecommerce_platform, "Trường 'Đơn hàng chưa có SĐT' phải được tích")

        # Kiểm tra các thông tin được lưu lại đúng theo yêu cầu:

        # 1. Tên khách hàng
        self.assertTrue(apm_lead.th_partner_id, "Khách hàng phải được tạo/gán")
        self.assertTrue(apm_lead.th_partner_id.exists(), "Khách hàng phải tồn tại")

        # 2. Số điện thoại - tự động sinh khi tích th_ecommerce_platform
        self.assertTrue(apm_lead.th_check_phone, "Số điện thoại phải được tự động sinh")
        self.assertEqual(len(apm_lead.th_check_phone), 10, "Số điện thoại phải có đúng 10 số")
        self.assertTrue(apm_lead.th_check_phone.startswith('0'), "Số điện thoại phải bắt đầu bằng '0'")
        self.assertTrue(apm_lead.th_check_phone.isdigit(), "Số điện thoại chỉ được chứa các chữ số")
        self.assertEqual(apm_lead.th_partner_id.phone, apm_lead.th_check_phone,
                         "Số điện thoại partner phải khớp với th_check_phone")

        # 3. Chiến dịch
        self.assertEqual(apm_lead.th_campaign_id.id, self.campaign_auto.id, "Chiến dịch phải được gán đúng")
        self.assertEqual(apm_lead.th_campaign_id.name, 'Chiến dịch tự chốt', "Tên chiến dịch phải đúng")

        # 4. Đơn vị sở hữu
        self.assertEqual(apm_lead.th_ownership_unit_id.id, self.ownership_unit.id,
                         "Đơn vị sở hữu AUM phải được gán đúng")
        self.assertEqual(apm_lead.th_ownership_unit_id.name, 'AUM', "Tên đơn vị sở hữu phải là AUM")

        # 5. Nhóm nguồn
        self.assertEqual(apm_lead.th_source_group_id.id, self.source_ecommerce.id,"Nhóm nguồn E-Commerce phải được gán đúng")

    def test_01_create_apm_lead_from_platform_success(self):
        """
        TC02.1: Kiểm tra tạo cơ hội APM từ sàn thành công

        Kết quả mong đợi:
        - Tích trường th_ecommerce_platform = True (Đơn hàng từ sàn)
        - Hệ thống tự động sinh số điện thoại ngẫu nhiên
        - Cơ hội được tạo thành công và lưu lại các thông tin:
          + Tên khách hàng
          + Số điện thoại (tự động sinh)
          + Chiến dịch
          + Đơn vị sở hữu
          + Nhóm nguồn
        """
        total_cases = len(self.origin_cases) * len(self.test_users)
        passed_cases = []
        failed_cases = []

        print("\n" + "=" * 85, flush=True)
        print("  [START TEST] TC03: KIỂM TRA TẠO CƠ HỘI APM KHÔNG SĐT TỪ SÀN", flush=True)
        print(f"  Tổng số subcase cần chạy: {total_cases}", flush=True)
        print("=" * 85, flush=True)

        for origin_name, origin in self.origin_cases:
            for role_name, user in self.test_users:
                case_label = f"Dòng SP: {origin_name} | Vai trò: {role_name} | User: {user.login}"

                with self.subTest(origin=origin_name, role=role_name):
                    try:
                        _logger.info(
                            "[APM PLATFORM TEST] START | origin=%s | role=%s | user=%s",
                            origin_name,
                            role_name,
                            user.login,
                        )

                        print(f"  ➜ [RUNNING] {case_label}", flush=True)

                        apm_lead = self._create_platform_lead_by_user(user=user, origin=origin)

                        self._assert_platform_lead_created_correctly(apm_lead=apm_lead, user=user, origin=origin)

                        passed_cases.append(case_label)

                        _logger.info(
                            "[APM PLATFORM TEST] PASS | origin=%s | role=%s | user=%s | lead_id=%s | phone=%s",
                            origin_name,
                            role_name,
                            user.login,
                            apm_lead.id,
                            apm_lead.th_check_phone,
                        )
                        print(
                            f"  ✅ [PASSED] Lead ID: {apm_lead.id} | "
                            f"SĐT sinh tự động: {apm_lead.th_check_phone} | "
                            f"Khách hàng: {apm_lead.th_partner_id.name}",
                            flush=True,
                        )

                    except Exception as e:
                        failed_cases.append((case_label, str(e)))

                        _logger.exception(
                            "[APM PLATFORM TEST] FAILED | origin=%s | role=%s | user=%s",
                            origin_name,
                            role_name,
                            user.login,
                        )
                        print(
                            f"  ❌ [FAILED] {case_label}\n"
                            f"     Lỗi: {str(e)}",
                            flush=True,
                        )

                        raise

        print("=" * 85, flush=True)
        print("  [SUMMARY] KẾT QUẢ TEST TẠO CƠ HỘI TỪ SÀN", flush=True)
        print(f"  Tổng số subcase : {total_cases}", flush=True)
        print(f"  Passed          : {len(passed_cases)}", flush=True)
        print(f"  Failed          : {len(failed_cases)}", flush=True)

        if failed_cases:
            print("  [RESULT] CÓ TESTCASE BỊ FAIL", flush=True)
            for case_label, error_message in failed_cases:
                print(f"  - {case_label}: {error_message}", flush=True)
        else:
            print("  [RESULT] TẤT CẢ TESTCASE ĐÃ CHẠY THÀNH CÔNG", flush=True)

        print("=" * 85 + "\n", flush=True)
