from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
from odoo.exceptions import ValidationError
import logging
_logger = logging.getLogger(__name__)
#
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_manual_create --stop-after-init
#

@tagged('apm_test_all','apm_manual_create')
class TestApmLeadCreate(TransactionCase):
    """
    Test cases cho chức năng tạo mới cơ hội APM thủ công
    Kiểm thử theo testcase TC01: Kiểm tra tạo cơ hội thủ công
    
    Testcase mô tả:
    - Chức năng: Tạo cơ hội APM
    - Các bước thực hiện:
      1. Login vào hệ thống Sambala
      2. Chọn module APM
      3. Chọn menu Cơ hội
      4. Nhấn nút Mới
      5. Điền đầy đủ thông tin bắt buộc
      ...
    - Kết quả mong đợi: Cơ hội được tạo thành công và lưu lại
    - Dữ liệu kiểm tra: Có quyền truy cập module APM và dữ liệu tài liệu chính điểm
    """
    
    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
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
                'th_origin_ids': [(6, 0, [cls.origin_ome.id, cls.origin_vstep.id])],
            })
        
        # Liên kết status detail với stage
        cls.status_detail.write({
            'th_apm_level_ids': [(6, 0, [cls.stage.id])]
        })
        
        # Tạo nhóm sản phẩm OME
        cls.ome_product_category = cls.env['product.category'].create({
            'name': 'Test OME Product Category',
            'th_module_ids': [(6, 0, [cls.apm_module.id])],
            'th_origin_ids': [(6, 0, [cls.origin_ome.id])],
        })
        # Tạo nhóm sản phẩm VSTEP
        cls.vstep_product_category = cls.env['product.category'].create({
            'name': 'Test VSTEP Product Category',
            'th_module_ids': [(6, 0, [cls.apm_module.id])],
            'th_origin_ids': [(6, 0, [cls.origin_vstep.id])],
        })
        
        # Tạo sản phẩm OME
        cls.ome_product = cls.env['product.product'].create({
            'name': 'Test OME Product',
            'categ_id': cls.ome_product_category.id,
            'sale_ok': True,
            'list_price': 1000000,
        })
        # Tạo sản phẩm VSTEP
        cls.vstep_product = cls.env['product.product'].create({
            'name': 'Test VSTEP Product',
            'categ_id': cls.vstep_product_category.id,
            'sale_ok': True,
            'list_price': 1000000,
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

        # Tạo vòng chia OME và VSTEP
        # cls.apm_ome_dividing_ring = cls.env['th.apm.dividing.ring'].create({
        #     'name': 'Vòng chia OME',
        #     'th_origin_id': cls.origin_ome.id,
        #     'th_is_opportunity_dividing': True,
        #     'th_user_ids': [(6, 0, [cls.user_member.id])],
        # })
        # cls.apm_vstep_dividing_ring = cls.env['th.apm.dividing.ring'].create({
        #     'name': 'Vòng chia OME',
        #     'th_origin_id': cls.origin_vstep.id,
        #     'th_is_opportunity_dividing': True,
        #     'th_user_ids': [(6, 0, [cls.user_member.id])],
        # })

        # Tạo nhóm nguồn
        cls.source_group = cls.env['th.source.group'].search([('name', '=', 'zaloo')], limit=1)
        if not cls.source_group:
            cls.source_group = cls.env['th.source.group'].create({
                'name': 'zaloo',
            })
        
        # Tạo chiến dịch OME & VSTEP
        cls.ome_campaign = cls.env['th.apm.campaign'].create({
            'name': 'Test OME campaign',
            'state': 'approve',
            'th_origin_id': cls.origin_ome.id,
            'th_product_category_id': cls.ome_product_category.id,
            'th_product_ids': [(6, 0, [cls.ome_product.id])],
            'th_divide': 'none',
        })
        cls.vstep_campaign = cls.env['th.apm.campaign'].create({
            'name': 'Test VSTEP campaign',
            'state': 'approve',
            'th_origin_id': cls.origin_vstep.id,
            'th_product_category_id': cls.vstep_product_category.id,
            'th_product_ids': [(6, 0, [cls.vstep_product.id])],
            'th_divide': 'none',
        })

    # Hàm chuẩn bị khách hàng
    def _prepare_partner(self, origin_name, suffix):
        return self.env['res.partner'].create({
            'name': f'Test {origin_name} thủ công {suffix}',
            'phone': f'0977{suffix}',
            'email': f'test_{origin_name.lower()}_{suffix}@example.com',
            'th_module_ids': [(6, 0, [self.apm_module.id])],
        })

    # Hàm chuẩn bị dữ liệu cơ hội OME & VSTEP
    def _prepare_apm_data(self, partner, origin, campaign, description):
        return {
            'th_partner_id': partner.id,
            'th_campaign_id': campaign.id,
            'th_origin_id': origin.id,
            'th_channel_id': self.channel.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_status_category_id': self.status_category.id,
            'th_status_detail_id': self.status_detail.id,
            'th_stage_id': self.stage.id,
            'th_source_group_id': self.source_group.id,
            'th_description': description,
        }

    def _assert_create_apm_lead_success_by_user(self, user, origin_name, origin, campaign, suffix):
        partner = self._prepare_partner(origin_name, suffix)
        apm_data = self._prepare_apm_data(
            partner=partner,
            origin=origin,
            campaign=campaign,
            description=f"Test mô tả cơ hội {origin.name}"
        )

        apm_lead = self.env['th.apm'].with_user(user).create(apm_data)
        _logger.info(
            "[APM TEST] Lead created | id=%s | name=%s | create_uid=%s | th_user_id=%s | origin=%s | campaign=%s",
            apm_lead.id,
            apm_lead.name,
            apm_lead.create_uid.login,
            apm_lead.th_user_id.login if apm_lead.th_user_id else False,
            origin.name,
            campaign.name,
        )

        self.assertTrue(apm_lead.exists(), "Cơ hội APM phải được tạo thành công")
        self.assertEqual(apm_lead.create_uid.id, user.id, "Người tạo cơ hội phải đúng theo user test")
        self.assertEqual(apm_lead.th_partner_id.id, partner.id, "Khách hàng phải được gán đúng")
        self.assertEqual(apm_lead.th_campaign_id.id, campaign.id, "Chiến dịch phải được gán đúng")
        self.assertEqual(apm_lead.th_origin_id.id, origin.id, "Dòng sản phẩm phải được gán đúng")
        self.assertEqual(apm_lead.th_ownership_unit_id.id, self.ownership_unit.id, "Đơn vị sở hữu phải được gán đúng")

        self.assertTrue(apm_lead.name != 'MỚI', "Tên cơ hội phải được tự động sinh")
        self.assertTrue(apm_lead.name_id_sequence, "Mã sequence phải được tạo")
        self.assertTrue(apm_lead.th_user_id, "Người chăm sóc cơ hội phải được gán")
        self.assertIn(partner.name, apm_lead.name, "Tên cơ hội phải chứa tên khách hàng")
        self.assertIn(origin.name, apm_lead.name, "Tên cơ hội phải chứa dòng sản phẩm")
        
    
    def test_01_create_apm_lead_success(self):
        """
        TC01.1: Kiểm tra tạo cơ hội APM thành công với đầy đủ thông tin bắt buộc theo 2 dòng sp OME & VSTEP,
                3 quyền cơ bản -> tổng cộng 6 case
        
        Kết quả mong đợi:
        - Cơ hội được tạo thành công với 3 quyền, 2 dòng sp
        - Có tài khoản có quyền truy cập module APM
        - Dữ liệu tạo đầy đủ thông tin chiến dịch, đơn vị sở hữu và nhóm nguồn
        """
        # Các người tạo với quyền khác nhau
        users = [
            ('Nhân viên', self.user_member),
            ('Quản lý', self.user_manager),
            ('Quản trị viên', self.user_admin),
        ]
        origins = [
            ('OME', self.origin_ome, self.ome_campaign),
            ('VSTEP', self.origin_vstep, self.vstep_campaign)
        ]
        total_cases = len(users) * len(origins)
        passed_cases = []
        failed_cases = []

        print("\n" + "=" * 90, flush=True)
        print("  [START TEST] TC01.1: KIỂM TRA TẠO CƠ HỘI APM THỦ CÔNG", flush=True)
        print(f"  Tổng số subcase cần chạy: {total_cases}", flush=True)
        print("=" * 90, flush=True)

        counter = 1
        for origin_name, origin, campaign in origins:
            for role_name, user in users:
                suffix = f'{counter:06d}'
                case_label = (
                    f"Dòng SP: {origin_name:<6} | "
                    f"Vai trò: {role_name:<18} | "
                    f"User: {user.login:<30} | "
                    f"Suffix: {suffix}"
                )

                with self.subTest(origin=origin_name, role=role_name):
                    try:
                        _logger.info(
                            "[APM TEST] START create lead | origin=%s | role=%s | user=%s | suffix=%s",
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                        )

                        print(f"  -> [RUNNING] {case_label}", flush=True)

                        apm_lead = self._assert_create_apm_lead_success_by_user(
                            user=user,
                            origin_name=origin_name,
                            origin=origin,
                            campaign=campaign,
                            suffix=suffix,
                        )

                        passed_cases.append(case_label)

                        _logger.info(
                            "[APM TEST] PASS create lead | origin=%s | role=%s | user=%s | suffix=%s | lead_id=%s",
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                            apm_lead.id if apm_lead else False,
                        )

                        if apm_lead:
                            print(
                                f"  [PASSED] Lead ID: {apm_lead.id:<6} | "
                                f"Dòng SP: {origin_name:<6} | "
                                f"Vai trò: {role_name:<18} | "
                                f"User: {user.login}",
                                flush=True,
                            )
                        else:
                            print(
                                f"  [PASSED] {case_label}",
                                flush=True,
                            )

                    except Exception as e:
                        failed_cases.append((case_label, str(e)))
                        _logger.exception(
                            "[APM TEST] FAILED create lead | origin=%s | role=%s | user=%s | suffix=%s",
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                        )
                        print(
                            f"  [FAILED] {case_label}\n"
                            f"           Lỗi: {str(e)}",
                            flush=True,
                        )
                        raise

                counter += 1

        print("=" * 85, flush=True)
        print("  [SUMMARY] KẾT QUẢ TEST TẠO CƠ HỘI APM THỦ CÔNG", flush=True)
        print(f"  Tổng số subcase : {total_cases}", flush=True)
        print(f"  Passed          : {len(passed_cases)}", flush=True)
        print(f"  Failed          : {len(failed_cases)}", flush=True)

        if failed_cases:
            print("  [RESULT] CÓ SUBCASE BỊ FAIL", flush=True)
            for case_label, error_message in failed_cases:
                print(f"  - {case_label}: {error_message}", flush=True)
        else:
            print("  [RESULT] TẤT CẢ SUBCASE TẠO CƠ HỘI THỦ CÔNG ĐÃ THÀNH CÔNG", flush=True)

        print("=" * 85 + "\n", flush=True)
