# -*- coding: utf-8 -*-
import logging

from odoo.tests.common import TransactionCase
from odoo.tests import tagged

_logger = logging.getLogger(__name__)

#
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_update_lead --stop-after-init
#


@tagged('apm_test_all','apm_update_lead')
class TestApmLeadUpdate(TransactionCase):
    """
    Test cases cho chức năng cập nhật cơ hội APM.

    Phạm vi:
    - Tạo cơ hội APM ban đầu bằng ORM.
    - Cập nhật:
      + Khách hàng mới có SĐT và Email mới
      + Chiến dịch mới
      + Nhóm nguồn mới
    - Kiểm tra theo 2 dòng sản phẩm OME/VSTEP và 3 nhóm quyền cơ bản.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Module APM
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')
        # Tạo dòng sản phẩm OME & VSTEP
        cls.origin_ome = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_ome:
            cls.origin_ome = cls.env['th.origin'].create({
                'name': 'OME',
                'th_code': 'AUM.OME'
            })
        cls.origin_vstep = cls.env.ref('th_setup_parameters.th_origin_vstep', raise_if_not_found=False)
        if not cls.origin_vstep:
            cls.origin_vstep = cls.env['th.origin'].create({
                'name': 'VSTEP',
                'th_code': 'AUM.VSTEP',
                'th_use_duplicate_check': True
            })

        # Tạo kênh thông tin
        cls.channel = cls.env['th.info.channel'].create({
            'name': 'Update Test Channel',
        })

        # Tạo đơn vị sở hữu
        cls.ownership_unit = cls.env.ref('th_setup_parameters.th_aum_ownership_unit', raise_if_not_found=False)
        if not cls.ownership_unit:
            cls.ownership_unit = cls.env['th.ownership.unit'].create({
                'name': 'AUM',
                'th_code': 'AUM',
                'th_type': 'aum',
                'th_is_sync': True
            })

        # Tạo nhóm nguồn cũ
        cls.source_group_old = cls.env['th.source.group'].create({
            'name': 'Update Test Source Old',
        })
        # Tạo nhóm nguồn mới
        cls.source_group_new = cls.env['th.source.group'].create({
            'name': 'Update Test Source New',
        })

        # Tạo level
        cls.stage = cls.env['th.apm.level'].search([('th_first_status', '=', True)], limit=1)

        # Tạo nhóm trạng thái
        cls.status_category = cls.env.ref('th_apm.th_no_process_category', raise_if_not_found=False)
        if not cls.status_category:
            cls.status_category = cls.env['th.status.category'].create({
                'name': 'Chưa xử lý',
                'th_type': 'apm',
                'th_categ_after_sale': False,
                'th_apm_level_category': [(6, 0, [cls.stage.id])],
            })
        else:
            cls.status_category.write({
                'th_apm_level_category': [(4, cls.stage.id)],
            })

        # Tạo trạng thái chi tiết
        cls.status_detail = cls.env.ref('th_apm.th_no_process_detail', raise_if_not_found=False)
        if not cls.status_detail:
            cls.status_detail = cls.env['th.status.detail'].create({
                'name': 'Chưa xử lý Update Test',
                'th_status_category_id': cls.status_category.id,
            })
        else:
            cls.status_detail.write({
                'th_status_category_id': cls.status_category.id,
            })

        # Tạo người dùng
        cls.user_member = cls._create_test_user(
            name='Test Update Member',
            login='test_update_member@test.com',
            group_xmlid='th_apm.group_apm_user',
        )
        cls.user_manager = cls._create_test_user(
            name='Test Update Manager',
            login='test_update_manager@test.com',
            group_xmlid='th_apm.group_apm_leader',
        )
        cls.user_admin = cls._create_test_user(
            name='Test Update Admin',
            login='test_update_admin@test.com',
            group_xmlid='th_apm.group_apm_administrator',
        )
        cls.test_users = [
            ('Nhân viên', cls.user_member),
            ('Quản lý', cls.user_manager),
            ('Quản trị viên', cls.user_admin),
        ]

        # Tạo chiến dịch OME & VSTEP cũ & mới
        cls.campaign_ome_old = cls._create_campaign(name='Update Test Campaign OME Old', origin_id=cls.origin_ome.id)
        cls.campaign_ome_new = cls._create_campaign(name='Update Test Campaign OME New', origin_id=cls.origin_ome.id)
        cls.campaign_vstep_old = cls._create_campaign(name='Update Test Campaign VSTEP Old', origin_id=cls.origin_vstep.id)
        cls.campaign_vstep_new = cls._create_campaign(name='Update Test Campaign VSTEP New', origin_id=cls.origin_vstep.id)
        cls.origin_cases = [
            ('OME', cls.origin_ome, cls.campaign_ome_old, cls.campaign_ome_new),
            ('VSTEP', cls.origin_vstep, cls.campaign_vstep_old, cls.campaign_vstep_new),
        ]

    @classmethod
    def _create_test_user(cls, name, login, group_xmlid):
        base_group = cls.env.ref('base.group_user')
        apm_group = cls.env.ref(group_xmlid)
        return cls.env['res.users'].with_context(no_reset_password=True).create({
            'name': name,
            'login': login,
            'email': login,
            'groups_id': [(6, 0, [base_group.id, apm_group.id])],
        })

    @classmethod
    def _create_campaign(cls, name, origin_id):
        return cls.env['th.apm.campaign'].create({
            'name': name,
            'state': 'approve',
            'th_origin_id': origin_id,
            'th_divide': 'none'
        })

    def _create_partner(self, origin_name, role_name, suffix, partner_type='old'):
        return self.env['res.partner'].sudo().create({
            'name': f'[TEST UPDATE APM] {origin_name} {role_name} {partner_type} Customer {suffix}',
            'phone': f'0987{suffix}' if partner_type == 'old' else f'0921{suffix}',
            'email': f'apm_update_{partner_type}_{origin_name.lower()}_{suffix}@test.com',
            'th_module_ids': [(4, self.apm_module.id)],
        })

    def _create_apm_lead_for_update(self, user, origin_name, origin, campaign_old, role_name, suffix):
        partner_old = self._create_partner(
            origin_name=origin_name,
            role_name=role_name,
            suffix=suffix,
            partner_type='old',
        )

        vals = {
            'th_partner_id': partner_old.id,
            'th_campaign_id': campaign_old.id,
            'th_origin_id': origin.id,
            'th_channel_id': self.channel.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_source_group_id': self.source_group_old.id,
            'th_status_category_id': self.status_category.id,
            'th_status_detail_id': self.status_detail.id,
            'th_stage_id': self.stage.id,
            'th_description': f'Test tạo cơ hội trước khi cập nhật | origin={origin_name} | role={role_name}',
        }
        lead = self.env['th.apm'].with_user(user).create(vals)

        self.assertTrue(lead.exists(), 'Cơ hội APM ban đầu phải được tạo thành công')
        self.assertEqual(lead.create_uid.id, user.id, 'Người tạo cơ hội ban đầu phải đúng user test')
        self.assertEqual(lead.th_partner_id.id, partner_old.id, 'Khách hàng ban đầu phải đúng')
        self.assertEqual(lead.th_campaign_id.id, campaign_old.id, 'Chiến dịch ban đầu phải đúng')
        self.assertEqual(lead.th_source_group_id.id, self.source_group_old.id, 'Nhóm nguồn ban đầu phải đúng')

        return lead, partner_old

    def _update_apm_lead_by_user(self, lead, user, origin_name, campaign_new, role_name, suffix):
        partner_new = self._create_partner(
            origin_name=origin_name,
            role_name=role_name,
            suffix=suffix,
            partner_type='new',
        )

        vals = {
            'th_partner_id': partner_new.id,
            'th_campaign_id': campaign_new.id,
            'th_source_group_id': self.source_group_new.id,
            'th_description': f'Test cập nhật cơ hội | origin={origin_name} | role={role_name} | suffix={suffix}',
        }

        result = lead.with_user(user).write(vals)
        self.assertTrue(result, 'write() phải trả về True khi cập nhật thành công')
        lead.invalidate_recordset()
        return lead, partner_new

    def _assert_apm_lead_updated_correctly(self, lead, user, partner_old, partner_new, origin, campaign_old, campaign_new):
        self.assertTrue(lead.exists(), 'Cơ hội APM phải còn tồn tại sau cập nhật')
        self.assertEqual(lead.create_uid.id, user.id,'Người tạo ban đầu của cơ hội không được thay đổi sau cập nhật')
        self.assertEqual(lead.write_uid.id, user.id,'Người cập nhật cuối cùng phải là user thực hiện cập nhật')
        self.assertNotEqual(lead.th_partner_id.id, partner_old.id,'Khách hàng sau cập nhật phải khác khách hàng ban đầu')
        self.assertEqual(lead.th_partner_id.id, partner_new.id,'Khách hàng sau cập nhật phải đúng partner mới')
        self.assertEqual(lead.th_partner_id.phone, partner_new.phone,'SĐT khách hàng sau cập nhật phải đúng SĐT mới')
        self.assertEqual(lead.th_partner_phone, partner_new.phone,'Trường related th_partner_phone phải phản ánh SĐT mới')
        self.assertEqual(lead.th_partner_id.email, partner_new.email,'Email khách hàng sau cập nhật phải đúng email mới')
        self.assertEqual(lead.th_partner_email, partner_new.email,'Trường related th_partner_email phải phản ánh email mới')
        self.assertNotEqual(lead.th_campaign_id.id, campaign_old.id,'Chiến dịch sau cập nhật phải khác chiến dịch ban đầu')
        self.assertEqual(lead.th_campaign_id.id, campaign_new.id,'Chiến dịch sau cập nhật phải đúng chiến dịch mới')
        self.assertEqual(lead.th_origin_id.id, origin.id,'Dòng sản phẩm không được thay đổi khi chỉ cập nhật chiến dịch cùng dòng sản phẩm')
        self.assertEqual(lead.th_source_group_id.id, self.source_group_new.id,'Nhóm nguồn sau cập nhật phải đúng nhóm nguồn mới')
        self.assertIn(self.apm_module.id, partner_new.th_module_ids.ids,'Partner mới phải được gán module APM sau khi cập nhật vào cơ hội')

    def _assert_update_apm_lead_success_by_user(self, user, role_name, origin_name, origin, campaign_old, campaign_new, suffix):
        lead, partner_old = self._create_apm_lead_for_update(
            user=user,
            origin_name=origin_name,
            origin=origin,
            campaign_old=campaign_old,
            role_name=role_name,
            suffix=suffix,
        )

        lead, partner_new = self._update_apm_lead_by_user(
            lead=lead,
            user=user,
            origin_name=origin_name,
            campaign_new=campaign_new,
            role_name=role_name,
            suffix=suffix,
        )

        self._assert_apm_lead_updated_correctly(
            lead=lead,
            user=user,
            partner_old=partner_old,
            partner_new=partner_new,
            origin=origin,
            campaign_old=campaign_old,
            campaign_new=campaign_new,
        )

        return lead

    def test_01_update_apm_lead_success(self):
        """
        TC05.1: Kiểm tra cập nhật cơ hội APM thành công theo 2 dòng sản phẩm OME/VSTEP
                và 3 quyền cơ bản -> tổng cộng 6 subcase.

        Kết quả mong đợi:
        - Cập nhật khách hàng mới thành công.
        - SĐT và Email khách hàng trên cơ hội phản ánh theo khách hàng mới.
        - Cập nhật chiến dịch mới thành công.
        - Cập nhật nhóm nguồn mới thành công.
        - Người cập nhật cuối cùng là user thực hiện thao tác.
        """

        total_cases = len(self.origin_cases) * len(self.test_users)
        passed_cases = []
        failed_cases = []

        print('\n' + '=' * 95, flush=True)
        print('  [START TEST] TC06: KIỂM TRA CẬP NHẬT CƠ HỘI APM', flush=True)
        print(f'  Tổng số subcase cần chạy: {total_cases}', flush=True)
        print('=' * 95, flush=True)

        counter = 1

        for origin_name, origin, campaign_old, campaign_new in self.origin_cases:
            for role_name, user in self.test_users:
                suffix = f'{counter:06d}'

                case_label = (
                    f'Dòng SP: {origin_name:<6} | '
                    f'Vai trò: {role_name:<18} | '
                    f'User: {user.login:<35} | '
                    f'Suffix: {suffix}'
                )

                with self.subTest(origin=origin_name, role=role_name):
                    try:
                        _logger.info(
                            '[APM UPDATE TEST] START | origin=%s | role=%s | user=%s | suffix=%s',
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                        )

                        print(f'  -> [RUNNING] {case_label}', flush=True)

                        lead = self._assert_update_apm_lead_success_by_user(
                            user=user,
                            role_name=role_name,
                            origin_name=origin_name,
                            origin=origin,
                            campaign_old=campaign_old,
                            campaign_new=campaign_new,
                            suffix=suffix,
                        )

                        passed_cases.append(case_label)

                        _logger.info(
                            '[APM UPDATE TEST] PASS | origin=%s | role=%s | user=%s | suffix=%s | lead_id=%s | partner=%s',
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                            lead.id,
                            lead.th_partner_id.name,
                        )

                        print(
                            f'  [PASSED] Lead ID: {lead.id:<6} | '
                            f'Partner mới: {lead.th_partner_id.name} | '
                            f'SĐT mới: {lead.th_partner_id.phone} | '
                            f'Email mới: {lead.th_partner_id.email}',
                            flush=True,
                        )

                    except Exception as e:
                        failed_cases.append((case_label, str(e)))

                        _logger.exception(
                            '[APM UPDATE TEST] FAILED | origin=%s | role=%s | user=%s | suffix=%s',
                            origin_name,
                            role_name,
                            user.login,
                            suffix,
                        )
                        print(
                            f'  [FAILED] {case_label}\n'
                            f'           Lỗi: {str(e)}',
                            flush=True,
                        )

                        raise

                counter += 1

        print('=' * 95, flush=True)
        print('  [SUMMARY] KẾT QUẢ TEST CẬP NHẬT CƠ HỘI APM', flush=True)
        print(f'  Tổng số subcase : {total_cases}', flush=True)
        print(f'  Passed          : {len(passed_cases)}', flush=True)
        print(f'  Failed          : {len(failed_cases)}', flush=True)

        if failed_cases:
            print('  [RESULT] CÓ SUBCASE BỊ FAIL', flush=True)
            for case_label, error_message in failed_cases:
                print(f'  - {case_label}: {error_message}', flush=True)
        else:
            print('  [RESULT] TẤT CẢ SUBCASE CẬP NHẬT CƠ HỘI APM ĐÃ THÀNH CÔNG', flush=True)

        print('=' * 95 + '\n', flush=True)