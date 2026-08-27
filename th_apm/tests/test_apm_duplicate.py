from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from odoo import fields
from datetime import timedelta
import logging
_logger = logging.getLogger(__name__)

#
#   python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_duplicate_vstep --stop-after-init
#

@tagged('apm_test_all', 'apm_duplicate', 'apm_duplicate_vstep')
class TestApmDuplicateVSTEP(TransactionCase):
    """
    Test cases cho chức năng check trùng cơ hội APM.

    Phạm vi:
    - Chỉ áp dụng dòng sản phẩm VSTEP.
    - Thực hiện với 3 quyền:
      + Nhân viên
      + Quản lý
      + Quản trị viên
    - Kiểm tra hệ thống phát hiện cơ hội trùng.
    - Kiểm tra phát sinh lịch sử kiểm tra trùng.
    - Kiểm tra có cơ hội thắng và cơ hội thua.

    Kịch bản:
    1. Ma trận trả kết quả keep:
       - Cơ hội cũ thắng.
       - Cơ hội mới thua.

    2. Ma trận trả kết quả transfer:
       - Cơ hội cũ thua.
       - Cơ hội mới thắng.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Thiết lập dữ liệu chung (Master Data)
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')

        # Dòng sản phẩm
        cls.origin_vstep = cls.env.ref('th_setup_parameters.th_origin_vstep', raise_if_not_found=False)
        if not cls.origin_vstep:
            cls.origin_vstep = cls.env['th.origin'].create({
                'name': 'VSTEP',
                'th_code': 'AUM.VSTEP',
                'th_use_duplicate_check': True
            })

        # Đơn vị sở hữu
        cls.ownership_unit = cls.env['th.ownership.unit'].create({
            'name': 'AUM Test',
            'th_code': 'AUM_TEST',
            'th_type': 'aum'
        })

        # Tạo nhóm nguồn
        cls.source_group = cls.env['th.source.group'].search([('name', '=', 'Zalo')], limit=1)
        if not cls.source_group:
            cls.source_group = cls.env['th.source.group'].create({
                'name': 'Zalo'
            })

        # Kênh
        cls.channel = cls.env['th.info.channel'].create({
            'name': 'Test Channel'
        })

        # Chiến dịch
        cls.campaign_vstep = cls.env['th.apm.campaign'].create({
            'name': 'Test duplicate VSTEP',
            'th_origin_id': cls.origin_vstep.id,
            'state': 'approve',
            'th_divide': 'none'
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
            ('Nhân viên', cls.user_member),
            ('Quản lý', cls.user_manager),
            ('Quản trị viên', cls.user_admin)
        ]

        # Tạo 2 cặp level/status riêng để tránh trùng điều kiện ma trận.
        cls.stage_keep = cls._create_level('L1 Duplicate VSTEP Keep Test')
        cls.status_category_keep, cls.status_detail_keep = cls._create_status_pair(
            name='Chưa xử lý Duplicate VSTEP Keep Test',
            stage=cls.stage_keep,
        )

        cls.stage_transfer = cls._create_level('L1 Duplicate VSTEP Transfer Test')
        cls.status_category_transfer, cls.status_detail_transfer = cls._create_status_pair(
            name='Không có nhu cầu Duplicate VSTEP Transfer Test',
            stage=cls.stage_transfer,
        )

        # Điều kiện check trùng 0-3 ngày.
        # old_lead.th_last_check được set = now - 1 ngày nên khớp điều kiện này.
        cls.condition_keep = cls.env['th.apm.check.condition'].create({
            'th_date_from': 0,
            'th_date_to': 4,
            'th_result': 'keep',
            'th_status_detail_id': cls.status_detail_keep.id,
            'th_apm_level_id': cls.stage_keep.id,
            'th_origin_ids': [(6, 0, [cls.origin_vstep.id])],
        })
        cls.condition_transfer = cls.env['th.apm.check.condition'].create({
            'th_date_from': 0,
            'th_date_to': 4,
            'th_result': 'transfer',
            'th_status_detail_id': cls.status_detail_transfer.id,
            'th_apm_level_id': cls.stage_transfer.id,
            'th_origin_ids': [(6, 0, [cls.origin_vstep.id])],
        })

    @classmethod
    def _create_level(cls, name):
        return cls.env['th.apm.level'].create({
            'name': name,
            'th_origin_ids': [(6, 0, [cls.origin_vstep.id])],
        })

    @classmethod
    def _create_status_pair(cls, name, stage):
        category_vals = {
            'name': name,
        }
        category_model = cls.env['th.status.category']
        if 'th_type' in category_model._fields:
            category_vals['th_type'] = 'apm'
        if 'th_categ_after_sale' in category_model._fields:
            category_vals['th_categ_after_sale'] = False
        if 'th_apm_level_category' in category_model._fields:
            category_vals['th_apm_level_category'] = [(6, 0, [stage.id])]

        category = category_model.create(category_vals)

        detail_vals = {
            'name': name,
            'th_status_category_id': category.id,
        }
        detail_model = cls.env['th.status.detail']
        if 'th_type' in detail_model._fields:
            detail_vals['th_type'] = 'apm'
        if 'th_apm_level_ids' in detail_model._fields:
            detail_vals['th_apm_level_ids'] = [(6, 0, [stage.id])]

        detail = detail_model.create(detail_vals)
        return category, detail

    def _create_partner(self, scenario_key, role_name, suffix):
        return self.env['res.partner'].sudo().create({
            'name': f'[TEST DUPLICATE APM] VSTEP {scenario_key} {role_name} Customer {suffix}',
            'phone': f'0988{suffix}',
            'email': f'apm_duplicate_vstep_{scenario_key}_{suffix}@test.com',
            'th_module_ids': [(4, self.apm_module.id)],
        })

    def _prepare_lead_vals(self, partner, stage, status_category, status_detail, scenario_key, suffix, lead_type):
        return {
            'name': f'[TEST DUPLICATE APM] {scenario_key.upper()} {lead_type.upper()} {suffix}',
            'th_partner_id': partner.id,
            'th_origin_id': self.origin_vstep.id,
            'th_campaign_id': self.campaign_vstep.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_channel_id': self.channel.id,
            'th_source_group_id': self.source_group.id,
            'th_stage_id': stage.id,
            'th_status_category_id': status_category.id,
            'th_status_detail_id': status_detail.id,
            'th_last_check': fields.Datetime.now() - timedelta(days=1),
            'th_description': f'Test duplicate VSTEP | scenario={scenario_key} | suffix={suffix} | type={lead_type}',
        }

    def _create_old_lead(self, user, partner, stage, status_category, status_detail, scenario_key, suffix):
        old_lead = self.env['th.apm'].with_user(user).with_context(
            tracking_disable=True,
            mail_create_nolog=True
        ).create(self._prepare_lead_vals(
            partner=partner,
            stage=stage,
            status_category=status_category,
            status_detail=status_detail,
            scenario_key=scenario_key,
            suffix=suffix,
            lead_type='old'
        ))
        self.assertTrue(old_lead.exists(), 'Cơ hội cũ phải được tạo thành công')
        self.assertEqual(old_lead.create_uid.id, user.id, 'Người tạo cơ hội cũ phải đúng user test')
        self.assertEqual(old_lead.th_origin_id.id, self.origin_vstep.id, 'Cơ hội cũ phải thuộc dòng VSTEP')
        self.assertFalse(old_lead.th_is_a_duplicate_opportunity, 'Cơ hội cũ ban đầu không được là cơ hội trùng')
        return old_lead

    def _create_new_lead_and_trigger_duplicate(self, user, partner, stage, status_category, status_detail, scenario_key, suffix):
        new_lead = self.env['th.apm'].with_user(user).with_context(
            tracking_disable=True,
            mail_create_nolog=True
        ).create(self._prepare_lead_vals(
            partner=partner,
            stage=stage,
            status_category=status_category,
            status_detail=status_detail,
            scenario_key=scenario_key,
            suffix=suffix,
            lead_type='new'
        ))
        self.assertTrue(new_lead.exists(), 'Cơ hội mới phải được tạo thành công')
        self.assertEqual(new_lead.create_uid.id, user.id, 'Người tạo cơ hội mới phải đúng user test')
        self.assertEqual(new_lead.th_origin_id.id, self.origin_vstep.id, 'Cơ hội mới phải thuộc dòng VSTEP')
        # Làm mới cache vì logic duplicate cập nhật cả old/new bằng sudo().write().
        self.env.invalidate_all()
        return new_lead.sudo()

    def _find_duplicate_history(self, old_lead, new_lead):
        history = self.env['th.apm.duplicate.check.history'].sudo().search([
            ('th_duplicate_type', '=', 'auto'),
            ('th_origin_id', '=', self.origin_vstep.id),
            ('th_lead_apm_id_old', 'in', [old_lead.id, new_lead.id]),
            ('th_lead_apm_id_new', 'in', [old_lead.id, new_lead.id])
        ], limit=1, order='id desc')
        self.assertTrue(history,'Phải phát sinh lịch sử kiểm tra trùng giữa cơ hội cũ và cơ hội mới')
        return history

    def _assert_keep_result(self, old_lead, new_lead):
        old_lead = old_lead.sudo()
        new_lead = new_lead.sudo()

        self.assertTrue(old_lead.th_duplicate_processed_lead, 'Cơ hội cũ phải được đánh dấu đã xử lý trùng')
        self.assertFalse(old_lead.th_is_a_duplicate_opportunity, 'Cơ hội cũ là cơ hội thắng nên không bị đánh dấu là trùng')
        self.assertEqual(old_lead.th_selection_dup_result, 'keep', 'Cơ hội cũ phải có kết quả Trùng-Giữ')
        self.assertEqual(old_lead.th_duplicate_type, 'auto', 'Cơ hội cũ phải được xử lý trùng tự động')

        self.assertTrue(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới phải bị đánh dấu là cơ hội trùng')
        self.assertTrue(new_lead.th_duplicate_processed_lead, 'Cơ hội mới phải được đánh dấu đã xử lý trùng')
        self.assertEqual(new_lead.th_selection_dup_result, 'change', 'Cơ hội mới phải có kết quả Trùng-Chuyển')
        self.assertEqual(new_lead.th_lead_apm_source_id.id, old_lead.id, 'Cơ hội mới phải trỏ về cơ hội thắng')
        self.assertEqual(new_lead.th_duplicate_type, 'auto', 'Cơ hội mới phải được xử lý trùng tự động')

    def _assert_transfer_result(self, old_lead, new_lead):
        old_lead = old_lead.sudo()
        new_lead = new_lead.sudo()

        self.assertTrue(old_lead.th_is_a_duplicate_opportunity, 'Cơ hội cũ phải bị đánh dấu là cơ hội trùng')
        self.assertTrue(old_lead.th_duplicate_processed_lead, 'Cơ hội cũ phải được đánh dấu đã xử lý trùng')
        self.assertEqual(old_lead.th_selection_dup_result, 'change', 'Cơ hội cũ phải có kết quả Trùng-Chuyển')
        self.assertEqual(old_lead.th_lead_apm_source_id.id, new_lead.id, 'Cơ hội cũ phải trỏ về cơ hội thắng')
        self.assertEqual(old_lead.th_duplicate_type, 'auto', 'Cơ hội cũ phải được xử lý trùng tự động')

        self.assertTrue(new_lead.th_duplicate_processed_lead, 'Cơ hội mới phải được đánh dấu đã xử lý trùng')
        self.assertFalse(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới là cơ hội thắng nên không bị đánh dấu là trùng')
        self.assertEqual(new_lead.th_selection_dup_result, 'keep', 'Cơ hội mới phải có kết quả Trùng-Giữ')
        self.assertEqual(new_lead.th_duplicate_type, 'auto', 'Cơ hội mới phải được xử lý trùng tự động')

    def _assert_duplicate_history(self, history, winner, loser):
        self.assertEqual(history.th_lead_apm_id_old.id, loser.id, 'Lịch sử kiểm tra trùng phải lưu đúng cơ hội thua')
        self.assertEqual(history.th_lead_apm_id_new.id, winner.id,'Lịch sử kiểm tra trùng phải lưu đúng cơ hội thắng')
        self.assertEqual(history.th_name_lead_lose, loser.name, 'Lịch sử kiểm tra trùng phải lưu đúng tên cơ hội thua')
        self.assertEqual(history.th_duplicate_type, 'auto', 'Lịch sử kiểm tra trùng phải có loại xử lý tự động')
        self.assertEqual(history.th_origin_id.id, self.origin_vstep.id, 'Lịch sử kiểm tra trùng phải thuộc dòng sản phẩm VSTEP')

    def _assert_duplicate_scenario_by_user(self, user, role_name, scenario_key, suffix):
        if scenario_key == 'keep':
            stage = self.stage_keep
            status_category = self.status_category_keep
            status_detail = self.status_detail_keep
            expected_result = 'keep'
        elif scenario_key == 'transfer':
            stage = self.stage_transfer
            status_category = self.status_category_transfer
            status_detail = self.status_detail_transfer
            expected_result = 'transfer'
        else:
            raise AssertionError(f'Scenario không hợp lệ: {scenario_key}')

        partner = self._create_partner(scenario_key=scenario_key, role_name=role_name, suffix=suffix)

        old_lead = self._create_old_lead(
            user=user,
            partner=partner,
            stage=stage,
            status_category=status_category,
            status_detail=status_detail,
            scenario_key=scenario_key,
            suffix=suffix
        )
        new_lead = self._create_new_lead_and_trigger_duplicate(
            user=user,
            partner=partner,
            stage=stage,
            status_category=status_category,
            status_detail=status_detail,
            scenario_key=scenario_key,
            suffix=suffix
        )

        if expected_result == 'keep':
            winner = old_lead
            loser = new_lead
            self._assert_keep_result(old_lead, new_lead)
        else:
            winner = new_lead
            loser = old_lead
            self._assert_transfer_result(old_lead, new_lead)

        history = self._find_duplicate_history(old_lead, new_lead)
        self._assert_duplicate_history(history=history, winner=winner, loser=loser)

        return old_lead, new_lead, history, winner, loser

    def _run_duplicate_scenario_for_all_roles(self, scenario_key, title):
        total_cases = len(self.test_users)
        passed_cases = []
        failed_cases = []

        print('\n' + '=' * 95, flush=True)
        print(f'  [START TEST] {title}', flush=True)
        print('  Dòng sản phẩm áp dụng: VSTEP', flush=True)
        print(f'  Tổng số subcase cần chạy: {total_cases}', flush=True)
        print('=' * 95, flush=True)

        for index, (role_name, user) in enumerate(self.test_users, start=1):
            suffix = f'{index:06d}' if scenario_key == 'keep' else f'{index + 100:06d}'
            case_label = (
                f'Dòng SP: VSTEP | '
                f'Vai trò: {role_name:<15} | '
                f'User: {user.login:<25} | '
                f'Scenario: {scenario_key:<8} | '
                f'Suffix: {suffix}'
            )

            with self.subTest(origin='VSTEP', role=role_name, scenario=scenario_key):
                try:
                    _logger.info(
                        '[APM DUPLICATE TEST] START | origin=VSTEP | role=%s | user=%s | scenario=%s | suffix=%s',
                        role_name,
                        user.login,
                        scenario_key,
                        suffix
                    )
                    print(f'  -> [RUNNING] {case_label}', flush=True)

                    old_lead, new_lead, history, winner, loser = self._assert_duplicate_scenario_by_user(
                        user=user,
                        role_name=role_name,
                        scenario_key=scenario_key,
                        suffix=suffix
                    )

                    passed_cases.append(case_label)

                    _logger.info(
                        '[APM DUPLICATE TEST] PASS | role=%s | user=%s | scenario=%s | old_lead=%s | new_lead=%s | winner=%s | loser=%s | history=%s',
                        role_name,
                        user.login,
                        scenario_key,
                        old_lead.id,
                        new_lead.id,
                        winner.id,
                        loser.id,
                        history.id
                    )
                    print(
                        f'  [PASSED] Old Lead: {old_lead.id:<6} | '
                        f'New Lead: {new_lead.id:<6} | '
                        f'Thắng: {winner.id:<6} | '
                        f'Thua: {loser.id:<6} | '
                        f'History: {history.id}',
                        flush=True,
                    )

                except Exception as e:
                    failed_cases.append((case_label, str(e)))
                    _logger.exception(
                        '[APM DUPLICATE TEST] FAILED | origin=VSTEP | role=%s | user=%s | scenario=%s | suffix=%s',
                        role_name,
                        user.login,
                        scenario_key,
                        suffix,
                    )
                    print(
                        f'  [FAILED] {case_label}\n'
                        f'           Lỗi: {str(e)}',
                        flush=True,
                    )
                    raise

        print('=' * 95, flush=True)
        print(f'  [SUMMARY] {title}', flush=True)
        print(f'  Tổng số subcase : {total_cases}', flush=True)
        print(f'  Passed          : {len(passed_cases)}', flush=True)
        print(f'  Failed          : {len(failed_cases)}', flush=True)

        if failed_cases:
            print('  [RESULT] CÓ SUBCASE BỊ FAIL', flush=True)
            for case_label, error_message in failed_cases:
                print(f'  - {case_label}: {error_message}', flush=True)
        else:
            print('  [RESULT] TẤT CẢ SUBCASE CHECK TRÙNG VSTEP VÀ LỊCH SỬ CHECK TRÙNG ĐÃ THÀNH CÔNG', flush=True)

        print('=' * 95 + '\n', flush=True)

    @tagged('apm_duplicate_vstep_keep')
    def test_01_duplicate_vstep_keep_old_wins(self):
        """
        TC10: Kiểm tra check trùng VSTEP với ma trận kết quả Giữ.

        Kết quả mong đợi:
        - Hệ thống phát hiện cơ hội mới trùng với cơ hội cũ.
        - Cơ hội cũ thắng.
        - Cơ hội mới thua.
        - Phát sinh lịch sử kiểm tra trùng.
        - Thực hiện được với 3 quyền cơ bản.
        """
        self._run_duplicate_scenario_for_all_roles(
            scenario_key='keep',
            title='TC10: KIỂM TRA CHECK TRÙNG VSTEP VÀ LỊCH SỬ CHECK TRÙNG - CƠ HỘI CŨ THẮNG',
        )

    @tagged('apm_duplicate_vstep_transfer')
    def test_02_duplicate_vstep_transfer_new_wins(self):
        """
        TC11: Kiểm tra check trùng VSTEP với ma trận kết quả Chuyển.

        Kết quả mong đợi:
        - Hệ thống phát hiện cơ hội mới trùng với cơ hội cũ.
        - Cơ hội cũ thua.
        - Cơ hội mới thắng.
        - Phát sinh lịch sử kiểm tra trùng.
        - Thực hiện được với 3 quyền cơ bản.
        """
        self._run_duplicate_scenario_for_all_roles(
            scenario_key='transfer',
            title='TC11: KIỂM TRA CHECK TRÙNG VSTEP VÀ LỊCH SỬ CHECK TRÙNG - CƠ HỘI MỚI THẮNG',
        )
