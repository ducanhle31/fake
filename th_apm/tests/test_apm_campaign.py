# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
from odoo.exceptions import ValidationError


#
#   python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_campaign --stop-after-init
#

class ApmCampaignBase(TransactionCase):
    """Base class: Chuẩn bị dữ liệu chung cho các test case"""

    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
        super().setUpClass()

        # Lấy các record có sẵn hoặc tạo mới nếu chưa có
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')
        cls.origin_vmc = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_vmc:
            cls.origin_vmc = cls.env['th.origin'].create({
                'name': 'VMC',
                'th_code': 'VMC',
            })

        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test Campaign Manager',
            'login': 'test_campaign_manager@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_leader').id])]
        })
        cls.campaign_to_edit = cls.env['th.apm.campaign'].create({
            'name': 'Chiến dịch ban đầu',
            'th_origin_id': cls.origin_vmc.id,
            'th_divide': 'none',
        })
        cls.campaign_to_delete = cls.env['th.apm.campaign'].create({
            'name': 'Chiến dịch để xóa',
            'th_origin_id': cls.origin_vmc.id,
            'th_divide': 'none',
        })
        cls.campaign_for_state_change = cls.env['th.apm.campaign'].create({
            'name': 'Chiến dịch để đổi trạng thái',
            'th_origin_id': cls.origin_vmc.id,
            'th_divide': 'none',
        })


# ============================================================
#  TEST CASE: TẠO MỚI CHIẾN DỊCH
# ============================================================
@tagged('apm_campaign', 'manual_create_campaign')
class TestManualCreateApmCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng tạo mới chiến dịch trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=manual_create_campaign --stop-after-init
    """

    def test_01_manual_create_new_campaign(self):
        """
        TC01.1: Kiểm tra tạo chiến dịch mới thành công với các thông tin cơ bản.

        - Các bước thực hiện:
          1. Login vào hệ thống
          2. Chọn module APM
          3. Chọn menu Chiến dịch
          4. Nhấn Mới
          5. Điền thông tin: Tên chiến dịch, Dòng sản phẩm, Cách chia
          6. Lưu lại thông tin

        - Kết quả mong đợi:
          - Chiến dịch được tạo thành công.
          - Các thông tin đã điền được lưu chính xác.
          - Trạng thái ban đầu là 'Nháp' (draft).
        """
        # --- Dữ liệu để tạo chiến dịch mới ---
        campaign_data = {
            'name': 'Chiến dịch Test Tháng 10',
            'th_origin_id': self.origin_vmc.id,
            'th_divide': 'none',  # Cách chia: Không chia
        }

        # --- Tạo chiến dịch mới ---
        campaign = self.env['th.apm.campaign'].create(campaign_data)

        # --- Kiểm tra kết quả mong đợi ---

        # 1. Kiểm tra chiến dịch đã được tạo thành công
        self.assertTrue(campaign.exists(), "Chiến dịch mới phải được tạo thành công.")

        # 2. Kiểm tra thông tin đã điền có chính xác không
        self.assertEqual(campaign.name, 'Chiến dịch Test Tháng 10', "Tên chiến dịch không chính xác.")
        self.assertEqual(campaign.th_origin_id, self.origin_vmc, "Dòng sản phẩm không chính xác.")
        self.assertEqual(campaign.th_divide, 'none', "Cách chia không chính xác.")

        # 3. Kiểm tra trạng thái mặc định của chiến dịch
        self.assertEqual(campaign.state, 'draft', "Trạng thái mặc định của chiến dịch mới phải là 'Nháp'.")


# ============================================================
#  TEST CASE: CHỈNH SỬA CHIẾN DỊCH
# ============================================================
@tagged('apm_campaign', 'apm_campaign_edit')
class TestEditApmCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng chỉnh sửa chiến dịch trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_campaign_edit --stop-after-init
    """

    def test_01_edit_campaign_in_draft_state(self):
        """
        TC02.1: Kiểm tra chỉnh sửa thông tin chiến dịch khi ở trạng thái 'Nháp'.
        """
        new_campaign_data = {
            'name': 'Chiến dịch đã được chỉnh sửa',
            'th_divide': 'automatic',
        }
        self.campaign_to_edit.write(new_campaign_data)
        self.assertEqual(self.campaign_to_edit.name, 'Chiến dịch đã được chỉnh sửa',
                         "Tên chiến dịch phải được cập nhật.")
        self.assertEqual(self.campaign_to_edit.th_divide, 'automatic', "Cách chia phải được cập nhật.")
        self.assertEqual(self.campaign_to_edit.state, 'draft', "Trạng thái chiến dịch phải giữ nguyên là 'Nháp'.")


# ============================================================
#  TEST CASE: XÓA CHIẾN DỊCH Ở TRẠNG THÁI NHÁP
# ============================================================
@tagged('apm_campaign', 'apm_draft_state_campaign_delete')
class TestDeleteApmDraftStateCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng xóa chiến dịch ở trạng thái Nháp trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_draft_state_campaign_delete --stop-after-init
    """

    def test_01_delete_campaign_in_draft_state(self):
        """
        TC03.1: Kiểm tra xóa thành công chiến dịch khi ở trạng thái 'Nháp' (draft).

        - Các bước thực hiện:
          1. Tạo một chiến dịch mới (trạng thái 'Nháp').
          2. Thực hiện hành động xóa chiến dịch đó.

        - Kết quả mong đợi:
          - Chiến dịch được xóa khỏi cơ sở dữ liệu thành công.
          - Không có lỗi nào xảy ra.
        """
        # --- Lưu lại ID để kiểm tra sau khi xóa ---
        campaign_id = self.campaign_to_delete.id

        # --- Kiểm tra trạng thái ban đầu ---
        self.assertEqual(self.campaign_to_delete.state, 'draft',
                         "Chiến dịch phải ở trạng thái 'Nháp' trước khi xóa.")

        # --- Thực hiện hành động xóa ---
        self.campaign_to_delete.unlink()

        # --- Kiểm tra kết quả ---
        deleted_campaign = self.env['th.apm.campaign'].search([('id', '=', campaign_id)])
        self.assertFalse(deleted_campaign.exists(), "Chiến dịch ở trạng thái 'Nháp' phải được xóa thành công.")


# ============================================================
#  TEST CASE: XÓA CHIẾN DỊCH Ở TRẠNG THÁI CHỜ DUYỆT
# ============================================================
@tagged('apm_campaign', 'apm_pending_state_campaign_delete')
class TestDeleteApmPendingStateCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng xóa chiến dịch ở trạng thái Chờ duyệt trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_pending_state_campaign_delete --stop-after-init
    """

    def test_01_delete_campaign_in_pending_state(self):
        """
        TC04.1: Kiểm tra xóa thành công chiến dịch khi ở trạng thái 'Chờ duyệt' (pending).
        """
        # --- Lưu lại ID để kiểm tra sau khi xóa ---
        campaign_id = self.campaign_to_delete.id

        # --- Chuyển trạng thái chiến dịch sang 'pending' ---
        self.campaign_to_delete.write({'state': 'pending'})
        self.assertEqual(self.campaign_to_delete.state, 'pending',
                         "Chiến dịch phải ở trạng thái 'Chờ duyệt' trước khi xóa.")

        # --- Thực hiện hành động xóa ---
        self.campaign_to_delete.unlink()

        # --- Kiểm tra kết quả ---
        deleted_campaign = self.env['th.apm.campaign'].search([('id', '=', campaign_id)])
        self.assertFalse(deleted_campaign.exists(), "Chiến dịch ở trạng thái 'Chờ duyệt' phải được xóa thành công.")


# ============================================================
#  TEST CASE: XÓA CHIẾN DỊCH Ở TRẠNG THÁI ĐANG CHẠY
# ============================================================
@tagged('apm_campaign', 'apm_approve_state_campaign_delete')
class TestDeleteApmApproveStateCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng xóa chiến dịch ở trạng thái Đang chạy trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_approve_state_campaign_delete --stop-after-init
    """

    def test_01_delete_campaign_in_approve_state(self):
        """
        TC05.1: Kiểm tra không thể xóa chiến dịch khi ở trạng thái 'Đang chạy' (approve).
        """
        # --- Chuyển trạng thái chiến dịch sang 'approve' ---
        self.campaign_to_delete.write({'state': 'approve'})
        self.assertEqual(self.campaign_to_delete.state, 'approve',
                         "Chiến dịch phải ở trạng thái 'Đang chạy' trước khi xóa.")

        # --- Kiểm tra rằng việc xóa sẽ gây ra lỗi ValidationError ---
        with self.assertRaises(ValidationError, msg="Không được phép xóa chiến dịch ở trạng thái 'Đang chạy'."):
            self.campaign_to_delete.unlink()

        # --- Kiểm tra lại để chắc chắn rằng bản ghi vẫn tồn tại ---
        self.assertTrue(self.campaign_to_delete.exists(), "Chiến dịch không được xóa khi ở trạng thái 'Đang chạy'.")


# ============================================================
#  TEST CASE: XÓA CHIẾN DỊCH Ở TRẠNG THÁI HOÀN THÀNH
# ============================================================
@tagged('apm_campaign', 'apm_completed_state_campaign_delete')
class TestDeleteApmCompletedStateCampaign(ApmCampaignBase):
    """
    Kiểm tra chức năng xóa chiến dịch ở trạng thái Hoàn thành trong module APM.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_completed_state_campaign_delete --stop-after-init
    """

    def test_01_delete_campaign_in_completed_state(self):
        """
        TC06.1: Kiểm tra không thể xóa chiến dịch khi ở trạng thái 'Hoàn thành' (completed).
        """
        # --- Chuyển trạng thái chiến dịch sang 'completed' ---
        self.campaign_to_delete.write({'state': 'completed'})
        self.assertEqual(self.campaign_to_delete.state, 'completed',
                         "Chiến dịch phải ở trạng thái 'Hoàn thành' trước khi xóa.")

        # --- Kiểm tra rằng việc xóa sẽ gây ra lỗi ValidationError ---
        with self.assertRaises(ValidationError, msg="Không được phép xóa chiến dịch ở trạng thái 'Hoàn thành'."):
            self.campaign_to_delete.unlink()

        # --- Kiểm tra lại để chắc chắn rằng bản ghi vẫn tồn tại ---
        self.assertTrue(self.campaign_to_delete.exists(), "Chiến dịch không được xóa khi ở trạng thái 'Hoàn thành'.")


# ============================================================
#  TEST CASE: HOÀN THÀNH CHIẾN DỊCH
# ============================================================
@tagged('apm_campaign', 'apm_complete_campaign')
class TestCompleteApmCampaign(ApmCampaignBase):
    """
    Kiểm tra thay đổi trạng thái chiến dịch từ Đang chạy sang Hoàn thành.
    Lệnh chạy:
    python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_complete_campaign --stop-after-init
    """

    def test_01_complete_campaign_from_approve_state(self):
        """
        TC09.1: Kiểm tra chuyển trạng thái từ 'Đang chạy' (approve) sang 'Hoàn thành' (completed).
        """
        # Đưa chiến dịch về trạng thái 'Đang chạy' (Cần quyền manager để duyệt)
        campaign = self.campaign_for_state_change
        campaign.write({'state': 'pending'})
        campaign.with_user(self.user_manager).action_approved()
        self.assertEqual(campaign.state, 'approve', "Chiến dịch phải ở trạng thái 'Đang chạy' trước khi hoàn thành.")

        # --- Hoàn thành chiến dịch ---
        campaign.action_completed()

        # --- Kiểm tra trạng thái cuối cùng ---
        self.assertEqual(campaign.state, 'completed', "Trạng thái chiến dịch phải là 'Hoàn thành'.")
