from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import datetime

@tagged("th_crm_b2b_assign")
class TestCrmB2BAssign(TransactionCase):

    # Setup data
    def setUp(self):
        self.CrmLead = self.env["crm.lead"]
        self.School = self.env["th.origin"].search(
            [("name", "=", "Học viện tài chính")], limit=1
        )
        self.StatusGroup = self.env["th.status.detail"].search(
            [("name", "=", "Chưa xử lý")], limit=1
        )
        self.StatusDetail = self.env["th.status.detail"].search(
            [
                ("th_status_category_id", "=", self.StatusGroup.id),
                ("name", "=", "Chưa xử lý"),
            ],
            limit=1,
        )
        self.OwnerShipUnit = self.env["th.ownership.unit"].search([("name", "=", "AUM")], limit=1)
        self.Channel = self.env["th.info.channel"].search([("name", "=", "Lọc")], limit=1)
        self.SourceGroup = self.env["th.source.group"].search([("name", "=", "GIỚI THIỆU")], limit=1)
        self.Partner = self.env["res.partner"].create(
            {
                "name": "test",
                "phone": "01678443543",
            }
        )
        self.DividingRing = self.env["th.dividing.ring"].search([("name", "=", "CSKH")], limit=1)

    # Kiểm tra chia cơ hội bàn giao từ đối tác
    def test_crm_b2b_assign(self):
        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, "Không tìm thấy trường \"Học viện tài chính\"")
        self.assertTrue(self.StatusGroup, "Không tìm thấy nhóm tình trạng cơ hội \"Chưa xử lý\"")
        self.assertTrue(self.StatusDetail, "Không tìm thấy trạng thái chi tiết \"Chưa xử lý\"")
        self.assertTrue(self.OwnerShipUnit, "Không tìm thấy đơn vị sở hữu \"AUM\"")
        self.assertTrue(self.SourceGroup, "Không tìm thấy nhóm nguồn \"GIỚI THIỆU\"")
        self.assertTrue(self.Channel, "Không tìm thấy kênh \"Lọc\"")
        self.assertTrue(self.DividingRing, "Không tìm thấy vòng chia \"CSKH\"")
        self.assertTrue(self.DividingRing.th_user_ids, "Không tìm thấy nhân viên trong vòng chia \"CSKH\"")

        # Tạo lead bên b2b
        lead = self.CrmLead.create(
            {
                "phone": self.Partner.phone,
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail.id,
                "th_ownership_id": self.OwnerShipUnit.id,
                "th_source_group_id": self.SourceGroup.id,
                "th_channel_id": self.Channel.id,
                "th_profile_status": "missing",
            }
        )

        # Gọi logic chia cơ hội bàn giao từ đối tác
        lead.th_dividing_ring_id = self.DividingRing.id
        lead.user_id = lead.th_dividing_ring_id.action_assign_leads_dividing_ring()
        lead.state = 'transfer'
        lead.th_delivery_date = datetime.now()

        self.assertEqual(lead.user_id.name, "Bùi Khánh Linh Chi", "Người chăm sóc được gán không đúng theo logic vòng chia. Mong đợi: \"Bùi Khánh Linh Chi\"")

