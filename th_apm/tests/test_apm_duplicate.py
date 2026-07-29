from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from odoo import fields
from datetime import datetime, timedelta


#
#   python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_duplicate --stop-after-init
#

class ApmDuplicateBase(TransactionCase):
    """Base class: Chuẩn bị dữ liệu chung cho các test case"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        # Thiết lập dữ liệu chung (Master Data)
        cls.origin = cls.env['th.origin'].create({
            'name': 'Origin Test 0-3 Days Full',
            'th_code': 'TEST03FULL',
            'th_use_duplicate_check': True,
        })

        cls.ownership_unit = cls.env['th.ownership.unit'].create({
            'name': 'AUM Test',
            'th_code': 'AUM_TEST',
            'th_type': 'aum',
        })

        cls.partner = cls.env['res.partner'].create({
            'name': 'Tumtum Test',
            'phone': '0994544444',
            'email': 'tumtum@test.com',
        })

        cls.campaign = cls.env['th.apm.campaign'].create({
            'name': 'Chiến dịch vstep tháng 6',
            'th_origin_id': cls.origin.id,
            'state': 'approve'
        })

        # Tạo danh sách các Level cần thiết (L0 -> L7)
        level_names = [
            'L0', 'L1', 'L2', 'L3', 'L4', 'L5',
            'L5A', 'L5B', 'L6', 'L6A', 'L6B', 'L7'
        ]
        cls.levels = {}
        for name in level_names:
            cls.levels[name] = cls.env['th.apm.level'].create({
                'name': name,
                'th_origin_ids': [(6, 0, [cls.origin.id])]
            })

        # Tạo các Trạng thái chi tiết cần thiết cho 90 Test Case
        cls.status_details = {}

        status_list = [
            'Chưa xử lý.APM',  # TC01-12
            'Không có NC.APM',  # TC13
            'Ngừng gọi.APM',  # TC14-23
            'Đăng ký học khác.APM',  # TC24-34
            'Sai đối tượng.APM',  # TC35
            'Sai số.APM',  # TC36
            'Tiếp Tục Gọi.APM',  # TC37-41
            'Chăm sóc sau.APM',  # TC42-46
            'Chăm sóc sau 14 ngày.APM',  # TC47-51
            'Chăm sóc sau 30 ngày.APM',  # TC52-56
            'Không nghe máy lần 1.APM',  # TC57
            'Không NM.APM',  # TC58-63
            'KLL được.APM',  # TC64-69
            'Lịch T1+3, Lịch T1+10.APM',  # TC70-72
            'Chuyển khoản nhầm.APM',  # TC73-75
            'Bảo Lưu.APM',  # TC76-78
            'Bỏ không test.APM',  # TC79-81
            'Bỏ đã kích hoạt tài khoản.APM',  # TC82-84
            'Bỏ chưa kích hoạt tài khoản.APM',  # TC85-87
            'Chờ xếp lớp.APM'  # TC88-90
        ]

        for st_name in status_list:
            # Tạo Nhóm trạng thái tương ứng
            category = cls.env['th.status.category'].create({
                'name': st_name,
                'th_type': 'apm'
            })
            # Tạo Trạng thái chi tiết tương ứng
            detail = cls.env['th.status.detail'].create({
                'name': st_name,
                'th_status_category_id': category.id,
                'th_apm_level_ids': [(6, 0, [l.id for l in cls.levels.values()])]
            })
            cls.status_details[st_name] = detail


# ============================================================
#  TEST CASE: KIỂM TRA CHECK TRÙNG 0-3 NGÀY
# ============================================================
@tagged('apm_duplicate', 'apm_duplicate_0_3days')
class TestApmDuplicateCheck0To3Days(ApmDuplicateBase):
    """
    Kiểm tra tính năng Check trùng trong khoảng thời gian 0-3 ngày.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_duplicate_0_3days --stop-after-init
    """

    def _create_old_lead(self, level_key, status_detail_obj):
        """Tạo cơ hội cũ với LHC 1 ngày trước (Thỏa mãn 0-3 ngày)"""
        last_check_date = fields.Datetime.now() - timedelta(days=1)
        lead = self.env['th.apm'].create({
            'name': f'Old Lead 0-3days {level_key} - {status_detail_obj.name}',
            'th_partner_id': self.partner.id,
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_stage_id': self.levels[level_key].id,
            'th_status_detail_id': status_detail_obj.id,
            'th_status_category_id': status_detail_obj.th_status_category_id.id,
            'th_last_check': last_check_date
        })
        return lead

    def _create_new_lead_and_check(self):
        """Tạo cơ hội mới để trigger check trùng"""
        return self.env['th.apm'].create({
            'name': 'New Lead Input 0-3days',
            'th_partner_id': self.partner.id,
            'th_apm_phone': '0994544444',
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_source_name': 'GIỚI THIỆU'
        })

    def _run_scenario_list(self, levels, status_name, result_type):
        """
        Hàm chạy kịch bản kiểm thử cho một danh sách các level với khoảng thời gian 0-3 ngày.
        :param levels: List các key level (VD: 'L1', 'L2')
        :param status_name: Tên trạng thái (VD: 'Chưa xử lý.APM')
        :param result_type: 'keep' (Giữ) hoặc 'transfer' (Chuyển)
        """
        status_obj = self.status_details[status_name]

        for level in levels:
            with self.subTest(level=level, status=status_name, type=result_type):
                # Tạo cơ hội cũ
                old_lead = self._create_old_lead(level, status_obj)

                # Tạo điều kiện trong Ma trận check trùng 0-3 ngày
                # Đảm bảo điều kiện khớp chính xác Level + Trạng thái chi tiết
                self.env['th.apm.check.condition'].create({
                    'th_date_from': 0,
                    'th_date_to': 3,
                    'th_result': result_type,
                    'th_status_detail_id': status_obj.id,
                    'th_apm_level_id': self.levels[level].id,
                    'th_origin_ids': [(6, 0, [self.origin.id])]
                })

                # Tạo cơ hội mới -> Trigger check trùng
                new_lead = self._create_new_lead_and_check()

                # Kiểm tra kết quả
                if result_type == 'keep':
                    # Case: GIỮ (Cũ thắng, Mới thua)
                    self.assertTrue(old_lead.th_duplicate_processed_lead,
                                    f"[{status_name}][{level}] Cơ hội cũ phải được đánh dấu đã xử lý trùng")
                    self.assertEqual(old_lead.th_selection_dup_result, 'keep',
                                     f"[{status_name}][{level}] Cơ hội cũ phải có kết quả 'Trùng-Giữ' (keep)")
                    self.assertTrue(new_lead.th_is_a_duplicate_opportunity,
                                    f"[{status_name}][{level}] Cơ hội mới phải bị đánh dấu là trùng")
                    self.assertEqual(new_lead.th_selection_dup_result, 'change',
                                     f"[{status_name}][{level}] Cơ hội mới phải có kết quả 'Trùng-Chuyển' (change)")
                    self.assertEqual(new_lead.th_lead_apm_source_id, old_lead,
                                     f"[{status_name}][{level}] Cơ hội mới phải trỏ về Cơ hội cũ")

                elif result_type == 'transfer':
                    # Case: CHUYỂN (Cũ thua, Mới thắng)
                    self.assertTrue(old_lead.th_is_a_duplicate_opportunity,
                                    f"[{status_name}][{level}] Cơ hội cũ phải bị đánh dấu là trùng")
                    self.assertEqual(old_lead.th_selection_dup_result, 'change',
                                     f"[{status_name}][{level}] Cơ hội cũ phải bị Chuyển đổi")
                    self.assertEqual(old_lead.th_lead_apm_source_id, new_lead,
                                     f"[{status_name}][{level}] Cơ hội cũ phải trỏ về Cơ hội mới")
                    self.assertTrue(new_lead.th_duplicate_processed_lead,
                                    f"[{status_name}][{level}] Cơ hội mới phải được xử lý trùng")
                    self.assertEqual(new_lead.th_selection_dup_result, 'keep',
                                     f"[{status_name}][{level}] Cơ hội mới phải được Giữ lại")

    # =========================================================================
    # TEST CASES: 0-3 NGÀY - NHÓM "GIỮ" (KEEP)
    # =========================================================================

    def test_tc01_to_tc12_not_processed(self):
        """TC01 -> TC12: Chưa xử lý.APM -> GIỮ"""
        levels = ['L0', 'L1', 'L2', 'L3', 'L4', 'L5', 'L5A', 'L5B', 'L6', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Chưa xử lý.APM', 'keep')

    def test_tc37_to_tc41_continue_call(self):
        """TC37 -> TC41: Tiếp Tục Gọi.APM -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Tiếp Tục Gọi.APM', 'keep')

    def test_tc42_to_tc46_after_care(self):
        """TC42 -> TC46: Chăm sóc sau.APM -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau.APM', 'keep')

    def test_tc47_to_tc51_after_care_14(self):
        """TC47 -> TC51: Chăm sóc sau 14 ngày.APM -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau 14 ngày.APM', 'keep')

    def test_tc52_to_tc56_after_care_30(self):
        """TC52 -> TC56: Chăm sóc sau 30 ngày.APM -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau 30 ngày.APM', 'keep')

    def test_tc57_no_answer_1(self):
        """TC57: Không nghe máy lần 1.APM -> GIỮ"""
        levels = ['L1']
        self._run_scenario_list(levels, 'Không nghe máy lần 1.APM', 'keep')

    def test_tc58_to_tc63_no_answer(self):
        """TC58 -> TC63: Không NM.APM -> GIỮ"""
        levels = ['L1', 'L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Không NM.APM', 'keep')

    def test_tc64_to_tc69_unable_contact(self):
        """TC64 -> TC69: KLL được.APM -> GIỮ"""
        levels = ['L1', 'L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'KLL được.APM', 'keep')

    def test_tc70_to_tc72_calendar(self):
        """TC70 -> TC72: Lịch T1+3, Lịch T1+10.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Lịch T1+3, Lịch T1+10.APM', 'keep')

    def test_tc73_to_tc75_wrong_transfer(self):
        """TC73 -> TC75: Chuyển khoản nhầm.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Chuyển khoản nhầm.APM', 'keep')

    def test_tc76_to_tc78_reserved(self):
        """TC76 -> TC78: Bảo Lưu.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bảo Lưu.APM', 'keep')

    def test_tc79_to_tc81_give_up_test(self):
        """TC79 -> TC81: Bỏ không test.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ không test.APM', 'keep')

    def test_tc82_to_tc84_deactivated_account(self):
        """TC82 -> TC84: Bỏ đã kích hoạt tài khoản.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ đã kích hoạt tài khoản.APM', 'keep')

    def test_tc85_to_tc87_not_been_activated_account(self):
        """TC85 -> TC87: Bỏ chưa kích hoạt tài khoản.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ chưa kích hoạt tài khoản.APM', 'keep')

    def test_tc88_to_tc90_waiting_for_class_placement(self):
        """TC88 -> TC90: Chờ xếp lớp.APM -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Chờ xếp lớp.APM', 'keep')

    # =========================================================================
    # TEST CASES: 0-3 NGÀY - NHÓM "CHUYỂN" (TRANSFER)
    # =========================================================================

    def test_tc13_no_need(self):
        """TC13: Không có NC.APM -> CHUYỂN"""
        levels = ['L1']
        self._run_scenario_list(levels, 'Không có NC.APM', 'transfer')

    def test_tc14_to_tc23_stop_call(self):
        """TC14 -> TC23: Ngừng gọi.APM -> CHUYỂN"""
        levels = ['L2', 'L3', 'L4', 'L5', 'L5A', 'L5B', 'L6', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Ngừng gọi.APM', 'transfer')

    def test_tc24_to_tc34_reg_other(self):
        """TC24 -> TC34: Đăng ký học khác.APM -> CHUYỂN"""
        levels = ['L1', 'L2', 'L3', 'L4', 'L5', 'L5A', 'L5B', 'L6', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Đăng ký học khác.APM', 'transfer')

    def test_tc35_wrong_subject(self):
        """TC35: Sai đối tượng.APM -> CHUYỂN"""
        levels = ['L1']
        self._run_scenario_list(levels, 'Sai đối tượng.APM', 'transfer')

    def test_tc36_error_number(self):
        """TC36: Sai số.APM -> CHUYỂN"""
        levels = ['L1']
        self._run_scenario_list(levels, 'Sai số.APM', 'transfer')


# ============================================================
#  TEST CASE: KIỂM TRA CHECK TRÙNG 4-15 NGÀY
# ============================================================
@tagged('apm_duplicate', 'apm_duplicate_4_15days')
class TestApmDuplicateCheck4To15Days(ApmDuplicateBase):
    """
    Kiểm tra tính năng Check trùng trong khoảng thời gian 4-15 ngày.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_duplicate_4_15days --stop-after-init
    """

    def _create_old_lead(self, level_key, status_detail_obj):
        """Tạo cơ hội cũ với LHC 5 ngày trước (Thỏa mãn 4-15 ngày)"""
        last_check_date = fields.Datetime.now() - timedelta(days=5)
        lead = self.env['th.apm'].create({
            'name': f'Old Lead 4-15days {level_key} - {status_detail_obj.name}',
            'th_partner_id': self.partner.id,
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_stage_id': self.levels[level_key].id,
            'th_status_detail_id': status_detail_obj.id,
            'th_status_category_id': status_detail_obj.th_status_category_id.id,
            'th_last_check': last_check_date
        })
        return lead

    def _create_new_lead_and_check(self):
        """Tạo cơ hội mới để trigger check trùng"""
        return self.env['th.apm'].create({
            'name': 'New Lead Input 4-15days',
            'th_partner_id': self.partner.id,
            'th_apm_phone': '0994544444',
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_source_name': 'GIỚI THIỆU'
        })

    def _run_scenario_list(self, levels, status_name, result_type):
        """
        Hàm chạy kịch bản kiểm thử cho danh sách level với khoảng thời gian 4-15 ngày.
        """
        status_obj = self.status_details[status_name]

        for level in levels:
            with self.subTest(level=level, status=status_name, type=result_type):
                # Tạo cơ hội cũ
                old_lead = self._create_old_lead(level, status_obj)

                # Tạo điều kiện trong Ma trận check trùng 4-15 ngày
                self.env['th.apm.check.condition'].create({
                    'th_date_from': 4,
                    'th_date_to': 15,
                    'th_result': result_type,
                    'th_status_detail_id': status_obj.id,
                    'th_apm_level_id': self.levels[level].id,
                    'th_origin_ids': [(6, 0, [self.origin.id])]
                })

                # Tạo cơ hội mới -> Trigger check trùng
                new_lead = self._create_new_lead_and_check()

                # Kiểm tra kết quả
                if result_type == 'keep':
                    # Case: GIỮ (Cũ thắng, Mới thua)
                    self.assertTrue(old_lead.th_duplicate_processed_lead,
                                    f"[{status_name}][{level}] Cơ hội cũ phải được đánh dấu đã xử lý")
                    self.assertEqual(old_lead.th_selection_dup_result, 'keep')
                    self.assertTrue(new_lead.th_is_a_duplicate_opportunity,
                                    f"[{status_name}][{level}] Cơ hội mới phải bị đánh trùng")
                    self.assertEqual(new_lead.th_selection_dup_result, 'change')
                    self.assertEqual(new_lead.th_lead_apm_source_id, old_lead)

                elif result_type == 'transfer':
                    # Case: CHUYỂN (Cũ thua, Mới thắng)
                    self.assertTrue(old_lead.th_is_a_duplicate_opportunity,
                                    f"[{status_name}][{level}] Cơ hội cũ phải bị đánh trùng")
                    self.assertEqual(old_lead.th_selection_dup_result, 'change')
                    self.assertEqual(old_lead.th_lead_apm_source_id, new_lead)
                    self.assertTrue(new_lead.th_duplicate_processed_lead,
                                    f"[{status_name}][{level}] Cơ hội mới phải được giữ lại")
                    self.assertEqual(new_lead.th_selection_dup_result, 'keep')

    # -------------------------------------------------------------------------
    # TEST CASES: 4-15 NGÀY
    # -------------------------------------------------------------------------

    def test_tc91_to_tc100_not_processed(self):
        """
        TC91 -> TC100: Chưa xử lý.APM
        - L0, L1: Chuyển (transfer)
        - L2 -> L7: Giữ (keep)
        """
        # Nhóm Chuyển
        self._run_scenario_list(['L0', 'L1'], 'Chưa xử lý.APM', 'transfer')
        # Nhóm Giữ
        self._run_scenario_list(['L2', 'L3', 'L4', 'L5A', 'L5B', 'L6A', 'L6B', 'L7'], 'Chưa xử lý.APM', 'keep')

    def test_tc101_no_need(self):
        """TC101: Không có NC.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Không có NC.APM', 'transfer')

    def test_tc102_to_tc109_stop_call(self):
        """TC102 -> TC109: Ngừng gọi.APM (L2 -> L7) -> CHUYỂN"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Ngừng gọi.APM', 'transfer')

    def test_tc110_wrong_subject(self):
        """TC110: Sai đối tượng.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Sai đối tượng.APM', 'transfer')

    def test_tc111_error_number(self):
        """TC111: Sai số.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Sai số.APM', 'transfer')

    def test_tc112_to_tc116_continue_call(self):
        """TC112 -> TC116: Tiếp Tục Gọi.APM (L2 -> L5B) -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Tiếp Tục Gọi.APM', 'keep')

    def test_tc117_to_tc121_after_care(self):
        """TC117 -> TC121: Chăm sóc sau.APM (L2 -> L5B) -> GIỮ"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau.APM', 'keep')

    def test_tc122_to_tc127_no_answer(self):
        """
        TC122 -> TC127: Không NM.APM
        - L1: Chuyển
        - L2 -> L5B: Giữ
        """
        self._run_scenario_list(['L1'], 'Không NM.APM', 'transfer')
        self._run_scenario_list(['L2', 'L3', 'L4', 'L5A', 'L5B'], 'Không NM.APM', 'keep')

    def test_tc128_to_tc133_unable_contact(self):
        """
        TC128 -> TC133: KLL được.APM
        - L1: Chuyển
        - L2 -> L5B: Giữ
        """
        self._run_scenario_list(['L1'], 'KLL được.APM', 'transfer')
        self._run_scenario_list(['L2', 'L3', 'L4', 'L5A', 'L5B'], 'KLL được.APM', 'keep')

    def test_tc134_to_tc136_calendar(self):
        """TC134 -> TC136: Lịch T1+3... (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Lịch T1+3, Lịch T1+10.APM', 'keep')

    def test_tc137_to_tc139_wrong_transfer(self):
        """TC137 -> TC139: Chuyển khoản nhầm.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Chuyển khoản nhầm.APM', 'keep')

    def test_tc140_to_tc142_reserved(self):
        """TC140 -> TC142: Bảo Lưu.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bảo Lưu.APM', 'keep')

    def test_tc143_to_tc145_give_up_test(self):
        """TC143 -> TC145: Bỏ không test.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ không test.APM', 'keep')

    def test_tc146_to_tc148_deactivated_account(self):
        """TC146 -> TC148: Bỏ đã kích hoạt tài khoản.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ đã kích hoạt tài khoản.APM', 'keep')

    def test_tc149_to_tc151_not_been_activated_account(self):
        """TC149 -> TC151: Bỏ chưa kích hoạt tài khoản.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Bỏ chưa kích hoạt tài khoản.APM', 'keep')

    def test_tc152_to_tc154_waiting_for_class_placement(self):
        """TC152 -> TC154: Chờ xếp lớp.APM (L6A, L6B, L7) -> GIỮ"""
        levels = ['L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Chờ xếp lớp.APM', 'keep')

    def test_tc155_no_answer_1(self):
        """TC155: Không nghe máy lần 1.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Không nghe máy lần 1.APM', 'transfer')


# ============================================================
#  TEST CASE: KIỂM TRA CHECK TRÙNG 16 NGÀY TRỞ LÊN
# ============================================================
@tagged('apm_duplicate', 'apm_duplicate_16_plus')
class TestApmDuplicateCheck16To1M_Days(ApmDuplicateBase):
    """
    Kiểm tra tính năng Check trùng trong khoảng thời gian > 16 ngày.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_duplicate_16_plus --stop-after-init
    """

    def _create_old_lead(self, level_key, status_detail_obj):
        """Tạo cơ hội cũ với LHC 20 ngày trước (Thỏa mãn > 16 ngày)"""
        last_check_date = fields.Datetime.now() - timedelta(days=20)
        lead = self.env['th.apm'].create({
            'name': f'Old Lead 16+ {level_key} - {status_detail_obj.name}',
            'th_partner_id': self.partner.id,
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_stage_id': self.levels[level_key].id,
            'th_status_detail_id': status_detail_obj.id,
            'th_status_category_id': status_detail_obj.th_status_category_id.id,
            'th_last_check': last_check_date
        })
        return lead

    def _create_new_lead_and_check(self):
        """Tạo cơ hội mới để trigger check trùng"""
        return self.env['th.apm'].create({
            'name': 'New Lead Input 16+',
            'th_partner_id': self.partner.id,
            'th_apm_phone': '0994544444',
            'th_origin_id': self.origin.id,
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_campaign_id': self.campaign.id,
            'th_source_name': 'GIỚI THIỆU'
        })

    def _run_scenario_list(self, levels, status_name, result_type):
        """
        Hàm chạy kịch bản kiểm thử cho danh sách level với khoảng thời gian 16-1.000.000 ngày.
        """
        status_obj = self.status_details[status_name]

        for level in levels:
            with self.subTest(level=level, status=status_name, type=result_type):
                # Tạo cơ hội cũ
                old_lead = self._create_old_lead(level, status_obj)

                # Tạo điều kiện trong Ma trận check trùng 16 - 1.000.000 ngày
                self.env['th.apm.check.condition'].create({
                    'th_date_from': 16,
                    'th_date_to': 1000000,
                    'th_result': result_type,
                    'th_status_detail_id': status_obj.id,
                    'th_apm_level_id': self.levels[level].id,
                    'th_origin_ids': [(6, 0, [self.origin.id])]
                })

                # Tạo cơ hội mới -> Trigger check trùng
                new_lead = self._create_new_lead_and_check()

                # Kiểm tra kết quả
                if result_type == 'keep':
                    # Case: GIỮ (Cũ thắng, Mới thua)
                    self.assertTrue(old_lead.th_duplicate_processed_lead,
                                    f"[{status_name}][{level}] Old Lead phải được giữ")
                    self.assertEqual(old_lead.th_selection_dup_result, 'keep')
                    self.assertTrue(new_lead.th_is_a_duplicate_opportunity)
                    self.assertEqual(new_lead.th_selection_dup_result, 'change')
                    self.assertEqual(new_lead.th_lead_apm_source_id, old_lead)

                elif result_type == 'transfer':
                    # Case: CHUYỂN (Cũ thua, Mới thắng)
                    self.assertTrue(old_lead.th_is_a_duplicate_opportunity,
                                    f"[{status_name}][{level}] Old Lead phải bị chuyển")
                    self.assertEqual(old_lead.th_selection_dup_result, 'change')
                    self.assertEqual(old_lead.th_lead_apm_source_id, new_lead)
                    self.assertTrue(new_lead.th_duplicate_processed_lead)
                    self.assertEqual(new_lead.th_selection_dup_result, 'keep')

    # -------------------------------------------------------------------------
    # TEST CASES: 16 NGÀY TRỞ LÊN
    # -------------------------------------------------------------------------

    def test_tc156_to_tc165_not_processed(self):
        """
        TC156 -> TC165: Chưa xử lý.APM
        - L0, L1: Chuyển (transfer)
        - L2 -> L7: Giữ (keep)
        """
        self._run_scenario_list(['L0', 'L1'], 'Chưa xử lý.APM', 'transfer')
        self._run_scenario_list(['L2', 'L3', 'L4', 'L5A', 'L5B', 'L6A', 'L6B', 'L7'], 'Chưa xử lý.APM', 'keep')

    def test_tc166_no_need(self):
        """TC166: Không có NC.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Không có NC.APM', 'transfer')

    def test_tc167_to_tc174_stop_call(self):
        """TC167 -> TC174: Ngừng gọi.APM (L2->L7) -> CHUYỂN"""
        # Lưu ý: Ở đây khác với nhóm 4-15 ngày (vẫn Chuyển hết)
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Ngừng gọi.APM', 'transfer')

    def test_tc175_to_tc183_reg_other(self):
        """TC175 -> TC183: Đăng ký học khác.APM (L1->L7) -> CHUYỂN"""
        levels = ['L1', 'L2', 'L3', 'L4', 'L5A', 'L5B', 'L6A', 'L6B', 'L7']
        self._run_scenario_list(levels, 'Đăng ký học khác.APM', 'transfer')

    def test_tc184_wrong_subject(self):
        """TC184: Sai đối tượng.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Sai đối tượng.APM', 'transfer')

    def test_tc185_error_number(self):
        """TC185: Sai số.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Sai số.APM', 'transfer')

    def test_tc186_to_tc190_continue_call(self):
        """
        TC186 -> TC190: Tiếp Tục Gọi.APM (L2->L5B) -> CHUYỂN
        (Khác với nhóm 4-15 ngày là Giữ)
        """
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Tiếp Tục Gọi.APM', 'transfer')

    def test_tc191_to_tc195_after_care(self):
        """
        TC191 -> TC195: Chăm sóc sau.APM (L2->L5B) -> CHUYỂN
        (Khác với nhóm 4-15 ngày là Giữ)
        """
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau.APM', 'transfer')

    def test_tc196_to_tc200_after_care_14(self):
        """TC196 -> TC200: Chăm sóc sau 14 ngày.APM (L2->L5B) -> CHUYỂN"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau 14 ngày.APM', 'transfer')

    def test_tc201_to_tc205_after_care_30(self):
        """TC201 -> TC205: Chăm sóc sau 30 ngày.APM (L2->L5B) -> CHUYỂN"""
        levels = ['L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Chăm sóc sau 30 ngày.APM', 'transfer')

    def test_tc206_no_answer_1(self):
        """TC206: Không nghe máy lần 1.APM (L1) -> CHUYỂN"""
        self._run_scenario_list(['L1'], 'Không nghe máy lần 1.APM', 'transfer')

    def test_tc207_to_tc212_no_answer(self):
        """
        TC207 -> TC212: Không NM.APM (L1->L5B) -> CHUYỂN
        (Tất cả đều chuyển, khác với nhóm trước)
        """
        levels = ['L1', 'L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'Không NM.APM', 'transfer')

    def test_tc213_to_tc218_unable_contact(self):
        """
        TC213 -> TC218: KLL được.APM (L1->L5B) -> CHUYỂN
        (Tất cả đều chuyển)
        """
        levels = ['L1', 'L2', 'L3', 'L4', 'L5A', 'L5B']
        self._run_scenario_list(levels, 'KLL được.APM', 'transfer')
