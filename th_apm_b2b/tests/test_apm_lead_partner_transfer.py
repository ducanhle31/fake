from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
import logging
_logger = logging.getLogger(__name__)


@tagged('apm_lead_divide', 'apm_lead_partner_transfer')
class TestApmLeadPartnerTransfer(TransactionCase):
    """Test chia cơ hội từ bàn giao đối tác"""

    def setUp(self):
        super().setUp()

        # Tạo user chăm sóc
        self.user_sales = self.env['res.users'].create({
            'name': 'Sales User',
            'login': 'sales_user',
        })

        self.apm_module = self.env.ref('th_setup_parameters.th_apm_module')
        self.origin_vmc = self.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False) or \
            self.env['th.origin'].create({'name': 'VMC', 'th_code': 'VMC'})

        # Vòng chia dành cho đối tác
        self.dividing_ring_partner = self.env['th.apm.dividing.ring'].create({
            'name': 'Split Round Partners',
            'th_user_ids': [(6, 0, [self.user_sales.id])],
            'th_origin_id': self.origin_vmc.id,
            'th_is_partner_dividing': True,
        })

        # Chiến dịch
        self.campaign = self.env['th.apm.campaign'].create({
            'name': 'Chiến dịch bàn giao đối tác',
            'state': 'approve',
            'th_origin_id': self.origin_vmc.id,
            'th_divide': 'automatic',
            'th_apm_divide_ring_ids': [(6, 0, [self.dividing_ring_partner.id])],
        })

        # Đơn vị sở hữu khác
        self.ownership_unit_orther = self.env['th.ownership.unit'].create({
            'name': 'COLIGHT.AN', 'th_code': 'COLIGHT.AN', 'th_type': 'other'
        })

        # Khách hàng
        self.partner = self.env['res.partner'].create({
            'name': 'Bùi Khánh Linh Chi',
            'phone': '0911222333',
            'email': 'test@test.com',
            'th_module_ids': [(6, 0, [self.apm_module.id])]
        })

        # Cơ hội test
        self.lead_5 = self.env['th.apm'].create({
            'name': 'Cơ hội bàn giao đối tác',
            'th_partner_id': self.partner.id,
            'th_campaign_id': self.campaign.id,
            'th_ownership_unit_id': self.ownership_unit_orther.id,
        })
        _logger.info("✅ Test data created successfully:")
        _logger.info(f"User Sales: {self.user_sales.id} - {self.user_sales.name}")
        _logger.info(f"Dividing Ring Partner: {self.dividing_ring_partner.id} - {self.dividing_ring_partner.name}")
        _logger.info(f"Campaign: {self.campaign.id} - {self.campaign.name}")
        _logger.info(f"Partner: {self.partner.id} - {self.partner.name}")
        _logger.info(f"Lead: {self.lead_5.id} - {self.lead_5.name}")

    def test_01_assign_lead_from_partner_transfer(self):
        """TC01: Kiểm tra chia cơ hội từ bàn giao đối tác"""
        self.assertFalse(self.lead_5.th_apm_dividing_ring_id)
        self.assertFalse(self.lead_5.th_user_id)

        # Gán vòng chia B2B cho cơ hội
        self.lead_5.write({'th_apm_b2b_dividing_ring_id': self.dividing_ring_partner.id})

        # Thực hiện hành động bàn giao (gọi trực tiếp hàm logic)
        self.lead_5.th_accept_team_apm()

        # Kiểm tra kết quả
        self.assertTrue(self.lead_5.is_handed_over)
        self.assertEqual(self.lead_5.th_apm_dividing_ring_id.id, self.dividing_ring_partner.id)
        self.assertEqual(self.lead_5.th_user_id.id, self.user_sales.id)

        # Log ra thông tin kết quả sau test
        _logger.info(" Bàn giao cơ hội thành công:")
        _logger.info(f"Lead: {self.lead_5.name} (ID {self.lead_5.id})")
        _logger.info(f"Vòng chia: {self.lead_5.th_apm_dividing_ring_id.name}")
        _logger.info(f"Người chăm sóc: {self.lead_5.th_user_id.name}")
        _logger.info(f"Đã bàn giao: {self.lead_5.is_handed_over}")
