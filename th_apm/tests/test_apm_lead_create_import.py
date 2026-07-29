from odoo.tests.common import TransactionCase
from odoo.tests import tagged
import logging, json
_logger = logging.getLogger(__name__)

#
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_import_create --stop-after-init
#


@tagged('apm_test_all','apm_import_create')
class TestApmLeadImportCreate(TransactionCase):
    """
    Test cases cho chức năng tạo mới cơ hội APM từ import file
    Phạm vi:
    - Tạo cơ hội APM từ import.
    - Kiểm tra theo 3 nhóm quyền người tạo:
      + Nhân viên
      + Quản lý
      + Quản trị viên
    - Kiểm tra theo 2 dòng sản phẩm:
      + OME
      + VSTEP
    - Chiến dịch chia cơ hội theo vòng chia.
    - Mỗi vòng chia có 3 thành viên và cơ hội được chia lần lượt cho 3 thành viên.
    """

    @classmethod
    def setUpClass(self):
        super().setUpClass()

        # Tạo dữ liệu test ban đầu
        self.apm_module = self.env.ref('th_setup_parameters.th_apm_module')

        # Tạo dòng sản phẩm OME & VSTEP
        self.origin_ome = self.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not self.origin_ome:
            self.origin_ome = self.env['th.origin'].create({
                'name': 'OME',
                'th_code': 'AUM.OME',
            })
        self.origin_vstep = self.env.ref('th_setup_parameters.th_origin_vstep', raise_if_not_found=False)
        if not self.origin_vstep:
            self.origin_vstep = self.env['th.origin'].create({
                'name': 'VSTEP',
                'th_code': 'AUM.VSTEP',
                'th_use_duplicate_check': True,
            })

        # Tạo đơn vị sở hữu
        self.ownership_unit = self.env.ref('th_setup_parameters.th_aum_ownership_unit', raise_if_not_found=False)
        if not self.ownership_unit:
            self.ownership_unit = self.env['th.ownership.unit'].create({
                'name': 'AUM',
                'th_code': 'AUM',
                'th_type': 'aum',
                'th_is_sync': True
            })

        # Tạo kênh thông tin
        self.channel = self.env['th.info.channel'].create({
            'name': 'Import Test Channel'
        })

        # Tạo nhóm nguồn
        self.source_group = self.env['th.source.group'].search([('name', '=', 'zaloo')], limit=1)
        if not self.source_group:
            self.source_group = self.env['th.source.group'].create({
                'name': 'zaloo'
            })

        # Tạo level
        self.stage = self.env['th.apm.level'].search([('th_first_status', '=', True)], limit=1)
        if not self.stage:
            self.stage = self.env['th.apm.level'].create({
                'name': 'L1',
                'th_first_status': True,
                'th_origin_ids': [(6, 0, [self.origin_ome.id, self.origin_vstep.id])],
            })
        else:
            self.stage.write({
                'th_origin_ids': [(4, self.origin_ome.id), (4, self.origin_vstep.id)],
            })

        # Tạo nhóm trạng thái
        self.status_category = self.env.ref('th_apm.th_no_process_category', raise_if_not_found=False)
        if not self.status_category:
            self.status_category = self.env['th.status.category'].create({
                'name': 'Chưa xử lý',
                'th_type': 'apm',
                'th_categ_after_sale': False,
                'th_apm_level_category': [(6, 0, [self.stage.id])],
            })
        else:
            self.status_category.write({
                'th_apm_level_category': [(4, self.stage.id)],
            })

        # Tạo trạng thái chi tiết
        self.status_detail = self.env.ref('th_apm.th_no_process_detail', raise_if_not_found=False)
        if not self.status_detail:
            self.status_detail = self.env['th.status.detail'].create({
                'name': 'Chưa xử lý',
                'th_status_category_id': self.status_category.id,
            })
        else:
            self.status_detail.write({
                'th_status_category_id': self.status_category.id,
            })

        # Tạo đội chăm sóc và user
        self.user_admin = self.env['res.users'].create({
            'name': 'Test APM Admin',
            'login': 'test_apm_admin@test.com',
            'email': 'test_apm_admin@test.com',
            'groups_id': [(6, 0, [self.env.ref('th_apm.group_apm_administrator').id])],
        })
        self.user_manager = self.env['res.users'].create({
            'name': 'Test APM Manager',
            'login': 'test_apm_manager@test.com',
            'email': 'test_apm_manager@test.com',
            'groups_id': [(6, 0, [self.env.ref('th_apm.group_apm_leader').id])],
        })
        self.user_member = self.env['res.users'].create({
            'name': 'Test APM Member',
            'login': 'test_apm_member@test.com',
            'email': 'test_apm_member@test.com',
            'groups_id': [(6, 0, [self.env.ref('th_apm.group_apm_user').id])],
        })
        self.test_users = [
            ('Nhân viên', self.user_member),
            ('Quản lý', self.user_manager),
            ('Quản trị viên', self.user_admin),
        ]

        self.dividing_users = self.user_member | self.user_manager | self.user_admin

        # Vòng chia cho từng dòng sản phẩm
        self.ome_dividing_ring = self._create_dividing_ring(
            name='Test Import Dividing Ring OME',
            origin=self.origin_ome,
            users=self.dividing_users
        )
        self.vstep_dividing_ring = self._create_dividing_ring(
            name='Test Import Dividing Ring VSTEP',
            origin=self.origin_vstep,
            users=self.dividing_users
        )

        # Tạo chiến dịch OME & VSTEP
        self.ome_campaign = self.env['th.apm.campaign'].create({
            'name': 'Test OME campaign',
            'state': 'approve',
            'th_origin_id': self.origin_ome.id,
            'th_divide': 'automatic',
            'th_apm_divide_ring_ids': [(6, 0, [self.ome_dividing_ring.id])]
        })
        self.vstep_campaign = self.env['th.apm.campaign'].create({
            'name': 'Test VSTEP campaign',
            'state': 'approve',
            'th_origin_id': self.origin_vstep.id,
            'th_divide': 'automatic',
            'th_apm_divide_ring_ids': [(6, 0, [self.vstep_dividing_ring.id])]
        })

        self.origin_cases = [
            ('OME', self.origin_ome, self.ome_campaign, self.ome_dividing_ring),
            ('VSTEP', self.origin_vstep, self.vstep_campaign, self.vstep_dividing_ring),
        ]

    @classmethod
    def _create_dividing_ring(cls, name, origin, users):
        ring = cls.env['th.apm.dividing.ring'].create({
            'name': name,
            'th_origin_id': origin.id,
            'th_user_ids': [(6, 0, users.ids)],
            'th_is_opportunity_dividing': True,
            'th_is_partner_dividing': False,
        })

        # Reset cờ để testcase luôn bắt đầu chia từ thành viên đầu tiên.
        ring.th_flag = json.dumps([0, False])
        return ring

    # Hàm chuẩn bị khách hàng
    def _create_import_partner(self, origin_name, role_name, suffix):
        partner = self.env['res.partner'].sudo().create({
            'name': f'[TEST IMPORT APM] {origin_name} {role_name} Customer {suffix}',
            'phone': f'0971{suffix}',
            'email': f'apm_import_{origin_name.lower()}_{suffix}@test.com',
            'th_module_ids': [(4, self.apm_module.id)],
        })
        return partner

    def _get_import_fields(self):
        """
        Danh sách field import.

        Lưu ý:
        - th_partner_id là trường bắt buộc khi tạo cơ hội.
        - Dùng th_partner_id/.id để import chính xác partner theo database ID.
        """
        return [
            'th_partner_id/.id',
            'th_campaign_id',
            'th_ownership_unit_id',
            'th_origin_id',
            'th_channel_id',
            'th_source_group_id',
            'th_status_category_id/.id',
            'th_status_detail_id/.id',
            'th_stage_id',
            'th_apm_dividing_ring_id/.id',
            'th_description',
        ]

    def _build_import_data(self, origin_name, origin, campaign, dividing_ring, role_name, suffix):
        partner = self._create_import_partner(origin_name=origin_name, role_name=role_name, suffix=suffix)

        description = (
            f'Test import APM lead | '
            f'origin={origin_name} | '
            f'role={role_name} | '
            f'suffix={suffix}'
        )

        data = [[
            str(partner.id),
            campaign.name,
            self.ownership_unit.name,
            origin.name,
            self.channel.name,
            self.source_group.name,
            self.status_category.id,
            self.status_detail.id,
            self.stage.name,
            str(dividing_ring.id),
            description,
        ]]

        return data, partner

    def _load_import_data(self, user, import_fields, data):
        return self.env['th.apm'].with_user(user).with_context(
            import_file=True,
            tracking_disable=True,
            mail_create_nolog=True,
            name_create_enabled_fields={},
        ).load(import_fields, data)

    def _assert_import_result_success(self, result):
        messages = result.get('messages') or []
        ids = result.get('ids') or []

        self.assertFalse(messages,f'Import không được có lỗi. Messages: {messages}')
        self.assertTrue(ids,f'Import phải tạo được bản ghi mới. Result: {result}')

        lead = self.env['th.apm'].sudo().browse(ids[0]).exists()
        self.assertTrue(lead,f'Không tìm thấy cơ hội APM vừa import. ids={ids}')
        return lead

    def _get_expected_dividing_user(self, dividing_ring, assignment_index):
        """
        Vòng chia trong model th.apm.dividing.ring sort user ids tăng dần trước khi chia.
        assignment_index = 0 -> thành viên thứ nhất
        assignment_index = 1 -> thành viên thứ hai
        assignment_index = 2 -> thành viên thứ ba
        """
        members = dividing_ring.th_user_ids.sorted('id')
        self.assertEqual(len(members),3,'Vòng chia test phải có đúng 3 thành viên')
        return members[assignment_index % len(members)]

    def _assert_import_lead_created_correctly(self, lead, user, expected_assignee, origin, campaign, dividing_ring, import_data, partner):
        row = import_data[0]
        description = row[10]

        self.assertTrue(lead.exists(), 'Cơ hội APM phải tồn tại sau import')

        self.assertEqual(lead.create_uid.id, user.id,'Người tạo cơ hội phải đúng user thực hiện import')
        self.assertEqual(lead.th_user_id.id, expected_assignee.id,'Người chăm sóc phải được chia theo vòng chia')
        self.assertEqual(lead.th_apm_dividing_ring_id.id, dividing_ring.id,'Cơ hội phải lưu đúng vòng chia được import')
        self.assertEqual(lead.th_partner_id.name, partner.name,'Tên khách hàng phải đúng dữ liệu import')
        self.assertEqual(lead.th_partner_id.phone, partner.phone,'SĐT khách hàng phải đúng dữ liệu import')
        self.assertEqual(lead.th_partner_id.email, partner.email,'Email khách hàng phải đúng dữ liệu import')

        self.assertEqual(lead.th_campaign_id.id, campaign.id,'Chiến dịch phải đúng dữ liệu import')
        self.assertIn(dividing_ring.id, lead.th_campaign_id.th_apm_divide_ring_ids.ids,'Vòng chia phải thuộc chiến dịch')
        self.assertEqual(lead.th_origin_id.id, origin.id,'Dòng sản phẩm phải đúng dữ liệu import')
        self.assertEqual(lead.th_ownership_unit_id.id, self.ownership_unit.id,'Đơn vị sở hữu phải đúng dữ liệu import')
        self.assertEqual(lead.th_channel_id.id, self.channel.id,'Kênh thông tin phải đúng dữ liệu import')
        self.assertEqual(lead.th_source_group_id.id, self.source_group.id,'Nhóm nguồn phải đúng dữ liệu import')
        self.assertEqual(lead.th_status_category_id.id, self.status_category.id,'Nhóm trạng thái phải đúng dữ liệu import')
        self.assertEqual(lead.th_status_detail_id.id, self.status_detail.id,'Trạng thái chi tiết phải đúng dữ liệu import')
        self.assertEqual(lead.th_stage_id.id, self.stage.id, 'Mối quan hệ phải đúng dữ liệu import')
        self.assertEqual(lead.th_description, description,'Mô tả phải đúng dữ liệu import')
        self.assertIn(self.apm_module.id, lead.th_partner_id.th_module_ids.ids,'Partner phải được gán module APM sau khi import')
        self.assertTrue(lead.name != 'MỚI','Tên cơ hội phải được tự động sinh nếu không import trực tiếp trường name')
        self.assertTrue(lead.name_id_sequence,'Cơ hội phải có mã sequence')

    def _assert_create_apm_lead_from_import_by_user(self, user, role_name, origin_name, origin, campaign, dividing_ring, assignment_index, suffix):
        import_fields = self._get_import_fields()
        import_data, partner = self._build_import_data(
            origin_name=origin_name,
            origin=origin,
            campaign=campaign,
            dividing_ring=dividing_ring,
            role_name=role_name,
            suffix=suffix,
        )

        expected_assignee = self._get_expected_dividing_user(dividing_ring=dividing_ring, assignment_index=assignment_index)
        result = self._load_import_data(
            user=user,
            import_fields=import_fields,
            data=import_data,
        )
        lead = self._assert_import_result_success(result)
        self._assert_import_lead_created_correctly(
            lead=lead,
            user=user,
            expected_assignee=expected_assignee,
            origin=origin,
            campaign=campaign,
            dividing_ring=dividing_ring,
            import_data=import_data,
            partner=partner
        )
        return lead

    def test_create_apm_lead_from_import_success(self):
        """
        TC04.1: Kiểm tra tạo cơ hội APM từ import file thành công theo 2 dòng sản phẩm OME/VSTEP,
                3 quyền cơ bản -> tổng cộng 6 subcase.

        Kết quả mong đợi:
        - Import tạo được cơ hội APM.
        - Người tạo là user thực hiện import.
        - Chiến dịch được cấu hình cách chia = Vòng chia ới vòng chia có 3 thành viên.
        - Người chăm sóc được chia lần lượt cho 3 thành viên trong vòng chia.
        - Hệ thống tự tạo partner từ hàm _create_import_partner.
        - Cơ hội lưu đúng chiến dịch, dòng sản phẩm, đơn vị sở hữu, kênh, nhóm nguồn, trạng thái.
        """
        total_cases = len(self.origin_cases) * len(self.test_users)
        passed_cases = []
        failed_cases = []

        print("\n" + "=" * 100, flush=True)
        print("  [START TEST] TC05,10: KIỂM TRA TẠO VÀ CHIA CƠ HỘI APM THEO VÒNG CHIA TỪ IMPORT FILE", flush=True)
        print(f"  Tổng số subcase cần chạy: {total_cases}", flush=True)
        print("=" * 100, flush=True)

        counter = 1

        for origin_name, origin, campaign, dividing_ring in self.origin_cases:
            assignment_index = 0

            for role_name, user in self.test_users:
                suffix = f'{counter:06d}'
                expected_assignee = self._get_expected_dividing_user(dividing_ring, assignment_index)
                case_label = (
                    f"Dòng SP: {origin_name:<6} | "
                    f"Vai trò: {role_name:<18} | "
                    f"User import: {user.login:<35} | "
                    f"Người chăm sóc dự kiên: {expected_assignee.login:<35} | "
                    f"Suffix: {suffix}"
                )

                with self.subTest(origin=origin_name, role=role_name, assignment_index=assignment_index):
                    try:
                        _logger.info(
                            "[APM IMPORT TEST] START | origin=%s | role=%s | user=%s | suffix=%s",
                            origin_name,
                            role_name,
                            user.login,
                            expected_assignee.login,
                            suffix,
                        )

                        print(f"  -> [RUNNING] {case_label}", flush=True)

                        lead = self._assert_create_apm_lead_from_import_by_user(
                            user=user,
                            role_name=role_name,
                            origin_name=origin_name,
                            origin=origin,
                            campaign=campaign,
                            dividing_ring=dividing_ring,
                            assignment_index=assignment_index,
                            suffix=suffix,
                        )

                        passed_cases.append(case_label)

                        _logger.info(
                            "[APM IMPORT TEST] PASS | origin=%s | role=%s | import_user=%s | "
                            "assigned_user=%s | suffix=%s | lead_id=%s | partner_id=%s",
                            origin_name,
                            role_name,
                            user.login,
                            lead.th_user_id.login,
                            suffix,
                            lead.id,
                            lead.th_partner_id.id,
                        )
                        print(
                            f"  [PASSED] Lead ID: {lead.id:<6} | "
                            f"Partner: {lead.th_partner_id.name} | "
                            f"SĐT: {lead.th_partner_id.phone}",
                            f'Người chăm sóc: {lead.th_user_id.login}',
                            flush=True,
                        )

                    except Exception as e:
                        failed_cases.append((case_label, str(e)))
                        _logger.exception(
                            "[APM IMPORT TEST] FAILED | origin=%s | role=%s | user=%s | suffix=%s",
                            origin_name,
                            role_name,
                            user.login,
                            expected_assignee.login,
                            suffix,
                        )
                        print(
                            f"  [FAILED] {case_label}\n"
                            f"           Lỗi: {str(e)}",
                            flush=True,
                        )
                        raise

                counter += 1
                assignment_index += 1

        print("=" * 100, flush=True)
        print("  [SUMMARY] KẾT QUẢ TEST TẠO CƠ HỘI APM TỪ IMPORT FILE THEO VÒNG CHIA", flush=True)
        print(f"  Tổng số subcase : {total_cases}", flush=True)
        print(f"  Passed          : {len(passed_cases)}", flush=True)
        print(f"  Failed          : {len(failed_cases)}", flush=True)

        if failed_cases:
            print("  [RESULT] CÓ SUBCASE BỊ FAIL", flush=True)
            for case_label, error_message in failed_cases:
                print(f"  - {case_label}: {error_message}", flush=True)
        else:
            print("  [RESULT] TẤT CẢ SUBCASE IMPORT CƠ HỘI APM THEO VÒNG CHIA ĐÃ THÀNH CÔNG", flush=True)

        print("=" * 100 + "\n", flush=True)
