from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import datetime, timedelta

@tagged("crm_duplicate")
class TestCrmLeadDuplicate(TransactionCase):

    def setUp(self):
        # Setup data
        self.CrmLead = self.env["crm.lead"]
        self.School = self.env["th.origin"].search(
            [("name", "=", "Học viện Tài Chính")], limit=1
        )
        self.StatusGroup = self.env["th.status.category"].search(
            [("name", "=", "Chưa xử lý"), ("th_type", "=", "crm")], limit=1
        )

        # Các trạng thái chi tiết của Nhóm trạng thái "Chưa xử lý":
        self.StatusDetail = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Chưa xử lý"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_Lop12 = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Lớp 12"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_luukho = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "lưu kho"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_SaiDoiTuong = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Sai đối tượng"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_SaiSo = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Sai số"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_SaiVungTS = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Sai vùng TS"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_CDNghe = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "CĐ Nghề/Kỹ sư thực hành"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_KhongCoCT = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Không có CT"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_KhongCoNC = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Không có NC"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_MayBan = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Máy bận"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_TrungContact = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Trùng Contact"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_KhongNMLan1 = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Không nghe máy lần 1"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_KhongNM = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Không NM"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_KllDuoc = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "KLL được"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_TiepTucGoi = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Tiếp tục gọi"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )

        self.Stage = self.env["crm.stage"].with_context(lang="en_US").search([("name", "=", "L1")], limit=1)
        self.OwnerShipUnit = self.env["th.ownership.unit"].search([("name", "=", "AUM")], limit=1)
        self.Channel = self.env["th.info.channel"].search([("name", "=", "Lọc")], limit=1)
        self.SourceGroup = self.env["th.source.group"].search([("name", "=", "GIỚI THIỆU")], limit=1)
        
        # Tạo khách hàng
        self.Partner = self.env["res.partner"].create(
            {
                "name": "test",
                "phone": "016786576",
            }
        )


    def _create_lead(self, stage_id = None, days_ago=None, context=None, create_vals=None):
        """
        Hàm tạo cơ hội dùng chung cho các test case.
        - stage: crm.stage record
        - days_ago: số ngày trước để set th_last_check
        - context: dict để truyền vào .with_context()
        - create_vals: dict truyền giá trị cho lead
        """
        create_vals = create_vals or {}
        ctx = context or {"crm_create": True}
        lead = self.CrmLead.with_context(ctx).create({
            "partner_id": create_vals.get("partner_id", False),
            "th_origin_id": create_vals.get("th_origin_id", False),
            "th_status_group_id": create_vals.get("th_status_group_id", False),
            "th_status_detail_id": create_vals.get("th_status_detail_id", False),
            "th_ownership_id": create_vals.get("th_ownership_id", False),
            "th_source_group_id": create_vals.get("th_source_group_id", False),
            "th_channel_id": create_vals.get("th_channel_id", False),
        })

        if stage_id is not None:
            lead.stage_id = stage_id

        if days_ago is not None:
            lead.th_last_check = datetime.now() - timedelta(days=days_ago)
        return lead


    def test_create_new_lead(self):
        """ Cơ hội được tạo thành công và lưu lại các thông tin đã điền """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Tạo lead
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        lead = self._create_lead(create_vals=create_vals)

        # Test tạo cơ hội
        self.assertTrue(lead.id, "❌Tạo cơ hội thất bại")

    def test_check_existing_lead_within_7_days_level_0_SatusDetail_ChuaXuLy(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Chưa xử lý, Level L0
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chưa xử lý, Level L0
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True, "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_ChuaXuLy(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Chưa xử lý, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chưa xử lý, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True, "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_Lop12(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Lớp 12, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_Lop12, '❌Không tìm thấy trạng thái chi tiết "Lớp 12" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Lớp 12, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_Lop12.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_luukho(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Lưu kho, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_luukho, '❌Không tìm thấy trạng thái chi tiết "lưu kho" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Lưu kho, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_luukho.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    
    def test_check_existing_lead_within_7_days_level_1_SatusDetail_SaiDoiTuong(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Sai đối tượng, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiDoiTuong, '❌Không tìm thấy trạng thái chi tiết "Sai đối tượng" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Sai đối tượng, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiDoiTuong.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")


    def test_check_existing_lead_within_7_days_level_1_SatusDetail_SaiSo(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Sai số, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiSo, '❌Không tìm thấy trạng thái chi tiết "Sai số" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Sai số, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiSo.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_SaiVungTS(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Sai vùng TS, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiVungTS, '❌Không tìm thấy trạng thái chi tiết "Sai vùng TS" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Sai vùng TS, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiVungTS.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    
    def test_check_existing_lead_within_7_days_level_1_SatusDetail_CDNghe(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: CĐ Nghề/Kỹ sư thực hành, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_CDNghe, '❌Không tìm thấy trạng thái chi tiết "CĐ Nghề/Kỹ sư thực hành" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: CĐ Nghề/Kỹ sư thực hành, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_CDNghe.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    
    def test_check_existing_lead_within_7_days_level_1_SatusDetail_KhongCoCT(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Không có CT, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoCT, '❌Không tìm thấy trạng thái chi tiết "Không có CT" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Không có CT, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoCT.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        
        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False, "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_KhongCoNC(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Không có NC, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoNC, '❌Không tìm thấy trạng thái chi tiết "Không có NC" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Không có NC, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoNC.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,"❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_MayBan(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Máy bận, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Máy bận, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_MayBan.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,"❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_TrungContact(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Trùng Contact, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact, '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Trùng Contact, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TrungContact.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,"❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_KhongNMLan1(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Không nghe máy lần 1, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNMLan1, '❌Không tìm thấy trạng thái chi tiết "Không nghe máy lần 1" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Không nghe máy lần 1, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNMLan1.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,"❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_KhongNM(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Không NM, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Không NM, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNM.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,"❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_KllDuoc(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: KLL được, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: KLL được, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KllDuoc.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)


        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True, "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

    def test_check_existing_lead_within_7_days_level_1_SatusDetail_TiepTucGoi(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L1
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=2 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,  
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)


        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True, "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")


    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_ChuaXuLy(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Chưa xử lý, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_Lop12(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Lớp 12, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_Lop12, '❌Không tìm thấy trạng thái chi tiết "Lớp 12" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_Lop12.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_luukho(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Lưu kho, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_luukho, '❌Không tìm thấy trạng thái chi tiết "lưu kho" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_luukho.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_SaiDoiTuong(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Sai đối tượng, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiDoiTuong,
                        '❌Không tìm thấy trạng thái chi tiết "Sai đối tượng" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiDoiTuong.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_SaiSo(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Sai số, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiSo, '❌Không tìm thấy trạng thái chi tiết "Sai số" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiSo.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_SaiVungTS(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Sai vùng TS, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiVungTS, '❌Không tìm thấy trạng thái chi tiết "Sai vùng TS" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiVungTS.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_CDNghe(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: CĐ Nghề/Kỹ sư thực hành, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_CDNghe,
                        '❌Không tìm thấy trạng thái chi tiết "CĐ Nghề/Kỹ sư thực hành" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_CDNghe.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_KhongCoCT(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Không có CT, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoCT, '❌Không tìm thấy trạng thái chi tiết "Không có CT" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoCT.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_KhongCoNC(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Không có NC, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoNC, '❌Không tìm thấy trạng thái chi tiết "Không có NC" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoNC.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_MayBan(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Máy bận, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_MayBan.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển menu Trùng cơ hội")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_TrungContact(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Trùng Contact, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact,
                        '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TrungContact.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_KhongNMLan1(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Không nghe máy lần 1, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNMLan1,
                        '❌Không tìm thấy trạng thái chi tiết "Không nghe máy lần 1" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNMLan1.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_KhongNM(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Không NM, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNM.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_KllDuoc(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: KLL được, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KllDuoc.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_within_7_to_60_days_level_1_SatusDetail_TiepTucGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=10, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, True,
                         "❌Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_ChuaXuLy(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Chưa xử lý, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chưa xử lý, Level L1
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67 ,create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")


    def test_check_existing_lead_over_60_days_level_1_SatusDetail_Lop12(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Lớp 12, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_Lop12, '❌Không tìm thấy trạng thái chi tiết "Lớp 12" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_Lop12.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_luukho(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Lưu kho, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_luukho, '❌Không tìm thấy trạng thái chi tiết "lưu kho" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_luukho.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_SaiDoiTuong(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Sai đối tượng, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiDoiTuong,
                        '❌Không tìm thấy trạng thái chi tiết "Sai đối tượng" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiDoiTuong.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_SaiSo(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Sai số, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiSo, '❌Không tìm thấy trạng thái chi tiết "Sai số" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiSo.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_SaiVungTS(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Sai vùng TS, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_SaiVungTS, '❌Không tìm thấy trạng thái chi tiết "Sai vùng TS" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_SaiVungTS.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_CDNghe(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: CĐ Nghề/Kỹ sư thực hành, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_CDNghe,
                        '❌Không tìm thấy trạng thái chi tiết "CĐ Nghề/Kỹ sư thực hành" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_CDNghe.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_KhongCoCT(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Không có CT, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoCT, '❌Không tìm thấy trạng thái chi tiết "Không có CT" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoCT.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_KhongCoNC(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Không có NC, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongCoNC, '❌Không tìm thấy trạng thái chi tiết "Không có NC" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongCoNC.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_MayBan(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Máy bận, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_MayBan.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển menu Trùng cơ hội")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_TrungContact(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Trùng Contact, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact,
                        '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TrungContact.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_KhongNMLan1(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Không nghe máy lần 1, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNMLan1,
                        '❌Không tìm thấy trạng thái chi tiết "Không nghe máy lần 1" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNMLan1.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_KhongNM(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Không NM, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện tài chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KhongNM.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_KllDuoc(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: KLL được, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_KllDuoc.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

    def test_check_existing_lead_over_60_days_level_1_SatusDetail_TiepTucGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L1"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.Stage, '❌Không tìm level "L1"')

        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
            "th_ownership_id": self.OwnerShipUnit.id,
        }
        prev_lead = self._create_lead(stage_id=self.Stage.id, days_ago=67, create_vals=create_vals)

        # Tạo lead mới có cùng số điện thoại
        create_vals = {
            "partner_id": self.Partner.id,
            "th_origin_id": self.School.id,
            "th_status_group_id": self.StatusGroup.id,
            "th_status_detail_id": self.StatusDetail.id,
            "th_ownership_id": self.OwnerShipUnit.id,
            "th_source_group_id": self.SourceGroup.id,
            "th_channel_id": self.Channel.id,
        }
        new_lead = self._create_lead(create_vals=create_vals)

        # Kiểm tra phân xử cơ hội trùng
        self.assertEqual(new_lead.th_is_a_duplicate_opportunity, False,
                         "❌Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển menu Trùng cơ hội")
