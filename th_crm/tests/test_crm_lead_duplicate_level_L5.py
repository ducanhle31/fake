from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import datetime, timedelta

@tagged("crm_duplicate_l5")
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
        self.StatusDetail_L5B_Bo_Chua_QDTT = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L5B bỏ (Chưa có QĐTT)"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L5B_Bo_Co_QDTT = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L5B bỏ (Đã có QĐTT)"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L5B_TruotXet = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L5B trượt xét"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L8_CoDonRutHP = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L8-Có đơn rút HP"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L8_CoYDinhRutHP = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L8-Có ý định rút học phí"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L8_KTXN_BoKhongRut = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L8-KTXN-Bỏ Không Rút"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_L8_KTXN_RutHP = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L8-KTXN-Rút HP"),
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
        self.StatusDetail_NgungGoi = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Ngừng gọi"),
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
        self.StatusDetail_ChamSocSau = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Chăm sóc sau"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_ChamSocSau14Ngay = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Chăm sóc sau 14 ngày"), 
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_ChoXet = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Chờ xét"),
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
        self.StatusDetail_L8_BaoLuu = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "L8-Bảo Lưu"),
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
        self.StatusDetail_TiepTucGoiCoLichHen = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Tiếp Tục Gọi-Có Lịch Hẹn"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.StatusDetail_DaChot = self.env["th.status.detail"].search(
            [
                ("name", "ilike", "Đã chốt"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )

        # Tìm danh sách levels dùng chung từ L5A1 -> L5B6
        levels = ("L5A1", "L5A2", "L5B1", "L5B2", "L5B3", "L5B4", "L5B5", "L5B6")
        self.Stages = []
        for level in levels:
            stage = self.env["crm.stage"].with_context(lang="en_US").search([("name", "=", f"{level}")], limit=1)
            self.assertTrue(stage, f'❌Không tìm level "{level}"')
            self.Stages.append(stage)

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


    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l5b_bo_chua_qdtt(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L5B bỏ (Chưa có QĐTT), Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Chua_QDTT, '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Chưa có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L5B bỏ (Chưa có QĐTT), Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Chua_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l5b_bo_co_qdtt(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L5B bỏ (Đã có QĐTT), Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Co_QDTT, '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Đã có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L5B bỏ (Chưa có QĐTT), Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Co_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l5b_TruotXet(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L5B trượt xét, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_TruotXet, '❌Không tìm thấy trạng thái chi tiết "L5B trượt xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L5B trượt xét, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_TruotXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l8_CoDonRutHP(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L8-Có đơn rút HP, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoDonRutHP, '❌Không tìm thấy trạng thái chi tiết "L8-Có đơn rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L8-Có đơn rút HP, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoDonRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l8_CoYDinhRutHP(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L8-Có ý định rút học phí, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoYDinhRutHP, '❌Không tìm thấy trạng thái chi tiết "L8-Có ý định rút học phí" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L8-Có ý định rút học phí, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoYDinhRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l8_KTXN_BoKhongRut(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L8-KTXN-Bỏ Không Rút, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_BoKhongRut, '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Bỏ Không Rút" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L8-KTXN-Bỏ Không Rút, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_BoKhongRut.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_l8_KTXN_RutHP(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L8-KTXN-Rút HP, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_RutHP, '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L8-KTXN-Rút HP, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_RutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_MayBan(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Máy bận, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Máy bận, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_MayBan.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_NgungGoi(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Ngừng gọi, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_NgungGoi, '❌Không tìm thấy trạng thái chi tiết "Ngừng gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Ngừng gọi, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_NgungGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_TrungContact(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Trùng Contact, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact, '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Trùng Contact, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TrungContact.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_ChamSocSau(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Chăm sóc sau, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau, '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chăm sóc sau, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_ChamSocSau14Ngay(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Chăm sóc sau 14 ngày, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau14Ngay, '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau 14 ngày" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chăm sóc sau 14 ngày, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau14Ngay.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_ChoXet(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Chờ xét, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChoXet, '❌Không tìm thấy trạng thái chi tiết "Chờ xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []
        
        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Chờ xét, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChoXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_KhongNM(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Không NM, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []
        
        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: Không NM, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KhongNM.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_KllDuoc(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: KLL được, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []
        
        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: KLL được, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KllDuoc.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_L8_BaoLuu(self):
        """
            Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: L8-Bảo Lưu, Level L5A1->L5B6
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_BaoLuu, '❌Không tìm thấy trạng thái chi tiết "L8-Bảo Lưu" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []
        
        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            # Tạo lead cũ có LHC < 7 ngày, Trạng thái chi tiết: L8-Bảo Lưu, Level L5A1->L5B6
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_BaoLuu.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2 ,create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_TiepTucGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_TiepTucGoiCoLichHen(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Tiếp Tục Gọi-Có Lịch Hẹn, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoiCoLichHen, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi-Có Lịch hẹn" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoiCoLichHen.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))


    def test_check_existing_lead_within_7_days_levels_l5_SatusDetail_DaChot(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC dưới 7 ngày, Trạng thái chi tiết: Đã chốt, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_DaChot, '❌Không tìm thấy trạng thái chi tiết "Đã chốt" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_DaChot.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=2, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l5b_bo_chua_qdtt(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L5B bỏ (Chưa có QĐTT), Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Chua_QDTT,
                        '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Chưa có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Chua_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l5b_bo_co_qdtt(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L5B bỏ (Đã có QĐTT), Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Co_QDTT,
                        '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Đã có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Co_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l5b_TruotXet(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L5B trượt xét, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_TruotXet,
                        '❌Không tìm thấy trạng thái chi tiết "L5B trượt xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_TruotXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l8_CoDonRutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L8-Có đơn rút HP, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoDonRutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-Có đơn rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoDonRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l8_CoYDinhRutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày Trạng thái chi tiết: L8-Có ý định rút học phí, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoYDinhRutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-Có ý định rút học phí" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoYDinhRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l8_KTXN_BoKhongRut(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L8-KTXN-Bỏ Không Rút, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_BoKhongRut,
                        '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Bỏ Không Rút" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_BoKhongRut.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_l8_KTXN_RutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L8-KTXN-Rút HP, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_RutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_RutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_MayBan(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Máy bận, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_MayBan.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_NgungGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngàyy, Trạng thái chi tiết: Ngừng gọi, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_NgungGoi, '❌Không tìm thấy trạng thái chi tiết "Ngừng gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_NgungGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_TrungContact(self):
        """
             "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Trùng Contact, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact,
                        '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TrungContact.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_ChamSocSau(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Chăm sóc sau, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau, '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_ChamSocSau14Ngay(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Chăm sóc sau 14 ngày, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau14Ngay,
                        '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau 14 ngày" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau14Ngay.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_ChoXet(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Chờ Xét, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChoXet, '❌Không tìm thấy trạng thái chi tiết "Chờ xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChoXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_KhongNM(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Không NM, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KhongNM.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_KllDuoc(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: KLL được, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KllDuoc.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_L8_BaoLuu(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: L8-Bảo Lưu, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_BaoLuu, '❌Không tìm thấy trạng thái chi tiết "L8-Bảo Lưu" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_BaoLuu.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_TiepTucGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_TiepTucGoi_CoLichHen(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Tiếp Tục Gọi-Có Lịch Hẹn, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoiCoLichHen, '❌Không tìm thấy trạng thái chi tiết "Tiếp Tục Gọi-Có Lịch Hẹn" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoiCoLichHen.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_within_7_to_60_days_levels_l5_SatusDetail_DaChot(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC từ 7 đến 60 ngày, Trạng thái chi tiết: Đã chốt, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_DaChot, '❌Không tìm thấy trạng thái chi tiết "Đã chốt" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_DaChot.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=10, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))


    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l5b_bo_chua_qdtt(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L5B bỏ (Chưa có QĐTT), Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Chua_QDTT,
                        '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Chưa có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Chua_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l5b_bo_co_qdtt(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L5B bỏ (Đã có QĐTT), Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_Bo_Co_QDTT,
                        '❌Không tìm thấy trạng thái chi tiết "L5B bỏ (Đã có QĐTT)" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_Bo_Co_QDTT.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l5b_TruotXet(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L5B trượt xét, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L5B_TruotXet,
                        '❌Không tìm thấy trạng thái chi tiết "L5B trượt xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L5B_TruotXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l8_CoDonRutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L8-Có đơn rút HP, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoDonRutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-Có đơn rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoDonRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l8_CoYDinhRutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày Trạng thái chi tiết: L8-Có ý định rút học phí, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_CoYDinhRutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-Có ý định rút học phí" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_CoYDinhRutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l8_KTXN_BoKhongRut(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L8-KTXN-Bỏ Không Rút, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_BoKhongRut,
                        '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Bỏ Không Rút" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_BoKhongRut.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_l8_KTXN_RutHP(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L8-KTXN-Rút HP, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_KTXN_RutHP,
                        '❌Không tìm thấy trạng thái chi tiết "L8-KTXN-Rút HP" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_KTXN_RutHP.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_MayBan(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Máy bận, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_MayBan, '❌Không tìm thấy trạng thái chi tiết "Máy bận" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_MayBan.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_NgungGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngàyy, Trạng thái chi tiết: Ngừng gọi, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_NgungGoi, '❌Không tìm thấy trạng thái chi tiết "Ngừng gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_NgungGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_TrungContact(self):
        """
             "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Trùng Contact, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TrungContact,
                        '❌Không tìm thấy trạng thái chi tiết "Trùng Contact" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TrungContact.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_ChamSocSau(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Chăm sóc sau, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau, '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_ChamSocSau14Ngay(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Chăm sóc sau 14 ngày, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChamSocSau14Ngay,
                        '❌Không tìm thấy trạng thái chi tiết "Chăm sóc sau 14 ngày" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChamSocSau14Ngay.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_ChoXet(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Chờ Xét, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_ChoXet, '❌Không tìm thấy trạng thái chi tiết "Chờ xét" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_ChoXet.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_KhongNM(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Không NM, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KhongNM, '❌Không tìm thấy trạng thái chi tiết "Không NM" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KhongNM.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_KllDuoc(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: KLL được, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_KllDuoc, '❌Không tìm thấy trạng thái chi tiết "KLL được" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_KllDuoc.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_L8_BaoLuu(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: L8-Bảo Lưu, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_L8_BaoLuu, '❌Không tìm thấy trạng thái chi tiết "L8-Bảo Lưu" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_L8_BaoLuu.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_TiepTucGoi(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Tiếp tục gọi, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoi, '❌Không tìm thấy trạng thái chi tiết "Tiếp tục gọi" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoi.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện chuyển, cơ hội mới nhập được chuyển vào chăm sóc")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_TiepTucGoi_CoLichHen(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Tiếp Tục Gọi-Có Lịch Hẹn, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_TiepTucGoiCoLichHen, '❌Không tìm thấy trạng thái chi tiết "Tiếp Tục Gọi-Có Lịch Hẹn" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_TiepTucGoiCoLichHen.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

    def test_check_existing_lead_over_60_days_levels_l5_SatusDetail_DaChot(self):
        """
            "Kiểm tra cơ hội khi nhập vào check trùng có cơ hội đã có trên hệ thống
            Cơ hội cũ có LHC trên 60 ngày, Trạng thái chi tiết: Đã chốt, Level L5"
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(self.StatusGroup, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"')
        self.assertTrue(self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý" của lead mới')
        self.assertTrue(self.StatusDetail_DaChot, '❌Không tìm thấy trạng thái chi tiết "Đã chốt" của lead cũ')
        self.assertTrue(self.OwnerShipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')

        # Lưu danh sách log lỗi
        log_errors = []

        # Test từng trường hợp từ L5A1 -> L5B6
        for stage in self.Stages:
            create_vals = {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusGroup.id,
                "th_status_detail_id": self.StatusDetail_DaChot.id,
                "th_ownership_id": self.OwnerShipUnit.id,
            }
            prev_lead = self._create_lead(stage_id=stage.id, days_ago=67, create_vals=create_vals)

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

            if not new_lead.th_is_a_duplicate_opportunity:
                log_errors.append(
                    f"❌Trường hợp level {stage.name}: Cơ hội chạy qua ma trận có điều kiện giữ, cơ hội mới nhập được chuyển vào menu Trùng cơ hội")

            # Xóa lead cũ và lead mới để chạy tiếp trường hợp level tiếp theo
            prev_lead.unlink()
            new_lead.unlink()

        # In lỗi test nếu có:
        if log_errors:
            self.assertTrue(False, "\n".join(log_errors))

