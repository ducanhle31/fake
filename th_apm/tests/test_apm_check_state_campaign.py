from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from unittest.mock import patch


class TestApmSetupCampaign(TransactionCase):
    def setUp(self):
        super().setUp()

        # Tạo dữ liệu
        self.th_origin_vmc = self.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not self.th_origin_vmc:
            self.th_origin_vmc = self.env['th.origin'].create({
                'name': 'VMC', 'th_code': 'VMC',
            })

        self.user_manager_test = self.env['res.users'].create({
            'name': 'User Manager',
            'login': 'manager_pending@test.com',
            'groups_id': [(6, 0, [self.env.ref('th_apm.group_apm_leader').id])],
        })

        self.campaign = self.env['th.apm.campaign'].create({
            'name': 'Test Campaign',
            'th_origin_id': self.th_origin_vmc.id,
            'th_divide': 'none',
        })


@tagged('apm_test_all_state', 'apm_campaign_pending')
class TestPendingCampaign(TestApmSetupCampaign):
    """
    TC07: Kiểm tra thay đổi trạng thái chiến dịch từ Nháp sang Chờ duyệt
    """
    def test_01_pending_campaign_from_draft_state(self):
        print("Trạng thái hiện tại:", self.campaign.state)
        # đường dẫn đầy đủ đến method get_current_record_url trong file th_apm_campaign.py
        patch_path = self.campaign.get_current_record_url.__module__ + '.' + self.campaign.get_current_record_url.__qualname__
        """
            DÙNG patch() ĐỂ THAY THẾ method get_current_record_url BẰNG MOCK
            Tránh lỗi RuntimeError: object unbound do dùng `request` trong môi trường test
        """
        with patch(patch_path) as mock_url:
            mock_url.return_value = 'http://fake.url'

            with patch('odoo.addons.mail.models.mail_template.MailTemplate.send_mail') as mock_send:
                # Gán return_value = True → giả lập gửi mail thành công
                mock_send.return_value = True

                # Gửi duyệt
                self.campaign.with_user(self.user_manager_test).action_send_for_approval()

        print("Trạng thái hiện tại sau:", self.campaign.state)
        self.assertEqual(self.campaign.state, 'pending')


@tagged('apm_test_all_state', 'apm_campaign_approve')
class TestApproveCampaign(TestApmSetupCampaign):
    """
        Kiểm tra thay đổi trạng thái chiến dịch từ Đã gửi sang Đang chạy
    """
    def test_02_approve_campaign_from_pending_state(self):
        # Chuyển trạng thái chiến dịch sang Chờ duyệt trước
        self.campaign.state = 'pending'
        print("Trạng thái hiện tại trước duyệt:", self.campaign.state)

        self.campaign.with_user(self.user_manager_test).action_approved()

        print("Trạng thái hiện tại sau duyệt:", self.campaign.state)
        self.assertEqual(self.campaign.state, 'approve')
