from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import date


@tagged("auto_l7a3")
class TestAutoNextLevelL7A3(TransactionCase):
    def setUp(self):

        # Tham chiếu dữ liệu dùng chung
        self.CrmLead = self.env["crm.lead"]
        self.Profile = self.env["th.student.profile"]
        self.ProfileHandoverSession = self.env["th.profile.handover.session"]
        self.AdmissionList = self.env["th.admission.list"]
        self.AdmissionDecision = self.env["th.admission.decision"]
        self.EnrollmentList = self.env["th.enrollment.list"]
        self.ProductTemplate = self.env["product.template"].search(
            [("name", "=", "AOF-Lệ phí")], limit=1
        )
        self.Order = self.env["sale.order"]
        self.ExpenditureBook = self.env["th.receipt.expenditure.book"]
        self.AccountJournal = self.env["account.journal"].search(
            [("name", "=", "TH.BIDV LHT")], limit=1
        )

        self.School = self.env["th.origin"].search(
            [("name", "=", "Học viện Tài Chính")], limit=1
        )
        self.StatusCategory = self.env["th.status.category"].search(
            [("name", "=", "Chưa xử lý"), ("th_type", "=", "crm")], limit=1
        )
        self.StatusDetail = self.env["th.status.detail"].search(
            [
                ("th_status_category_id", "=", self.StatusCategory.id),
                ("name", "ilike", "Chưa xử lý"),
                ("th_type", "=", "crm")
            ],
            limit=1,
        )
        self.OwnershipUnit = self.env["th.ownership.unit"].search(
            [("name", "=", "AUM")], limit=1
        )
        self.Channel = self.env["th.info.channel"].search(
            [("name", "=", "Lọc")], limit=1
        )
        self.SourceGroup = self.env["th.source.group"].search(
            [("name", "=", "GIỚI THIỆU")], limit=1
        )

        # Tạo khách hàng
        self.Partner = self.env["res.partner"].create(
            {"name": "test", "phone": "016786576"}
        )

        self.Partner1 = self.env["res.partner"].create(
            {"name": "test1", "phone": "016786577"}
        )

        self.Partner2 = self.env["res.partner"].create(
            {"name": "test2", "phone": "016786578"}
        )

        self.Partner3 = self.env["res.partner"].create(
            {"name": "test3", "phone": "016786579"}
        )


    def test_auto_level_l7a3_incomplete_profile_paid_full_hp_lp(self):
        """
        Kiểm tra nhảy level theo điều kiện: Đã nộp đủ HP, LP và Hồ sơ thiếu
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(
            self.StatusCategory, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"'
        )
        self.assertTrue(
            self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"'
        )
        self.assertTrue(self.OwnershipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.ProductTemplate, '❌Không tìm thấy sản phẩm "AOF-Lệ phí"')
        self.assertEqual(
            self.ProductTemplate.list_price,
            3000000,
            '❌Tiền sản phẩm "AOF-Lệ phí" phải bằng 3 triệu',
        )
        self.assertTrue(
            self.AccountJournal, '❌Không tìm thấy sổ nhật ký "TH.BIDV LHT"'
        )

        # Tạo cơ hội lead
        lead = self.CrmLead.create(
            {
                "partner_id": self.Partner.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusCategory.id,
                "th_status_detail_id": self.StatusDetail.id,
                "th_ownership_id": self.OwnershipUnit.id,
                "th_channel_id": self.Channel.id,
                "th_source_group_id": self.SourceGroup.id,
            }
        )

        # Tạo hồ sơ
        context1 = lead.action_create_profile().get("context", {})

        profile = self.Profile.with_context(context1).create(
            {
                "th_profile_status": "missing",
                "th_handover_status": "handing_over",
            }
        )

        self.assertTrue(profile.id, "❌Không tạo được hồ sơ")

        # Tạo đợt bàn giao hồ sơ
        profile.th_action_select_profile_handover()
        profile_handover_session = self.ProfileHandoverSession.create(
            {
                "name": f"Đợt test bàn giao hồ sơ 1",
                "th_origin_id": self.School.id,
                "th_student_profile_ids": [(6, 0, [profile.id])],
            }
        )

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt bàn giao hồ sơ 1"
        )

        # Tạo danh sách xét tuyển
        admission_list = self.AdmissionList.create(
            {
                "name": "Đợt test danh sách xét tuyển 1",
                "th_origin_id": self.School.id,
                "th_crm_lead_ids": [(6, 0, [lead.id])],
            }
        )
        lead.th_admission_list_id = admission_list.id
        lead.change_admission()
        admission_list.th_settlement_batch = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt danh sách xét tuyển 1"
        )

        # Tạo quyết định trúng tuyển
        admission_decision = self.AdmissionDecision.create(
            {
                "name": "Quyết định trúng tuyển đợt test",
                "th_origin_id": self.School.id,
                "th_decision_date": date.today(),
                "th_admission_list_id": [(6, 0, [admission_list.id])],
            }
        )

        lead.write(
            {
                "th_admission_decision": True,
                "th_decision_id": admission_decision.id,
                "th_acceptance": (
                    admission_decision.name if admission_decision.name else False
                ),
            }
        )
        if lead.th_student_profile_id:
            lead.th_student_profile_id.write(
                {
                    "th_decision_name": admission_decision.name,
                    "th_decision_date": admission_decision.th_decision_date,
                    "th_student_code": (
                        profile.th_student_code if profile.th_student_code else False
                    ),
                }
            )
        admission_list.th_settlement = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được quyết định trúng tuyển"
        )

        # Tạo đơn hàng
        context2 = lead.action_sale_quotations_new().get("context", {})

        product = self.ProductTemplate.product_variant_id

        order = self.Order.with_context(context2).create(
            {
                "partner_id": lead.partner_id.id,
                "origin": lead.name,
                "th_type_order": "summary",
                "note": "Tạo từ setUp",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "name": f"SP: {product.name}",
                            "product_uom_qty": 1,
                            "product_uom": product.uom_id.id,
                            "price_unit": product.list_price,
                            "discount": 0,
                        },
                    )
                ],
            }
        )

        order.action_confirm()

        self.assertTrue(order.id, "❌Không tạo được đơn hàng")

        # Tạo phiếu thu chi
        context = order.invoice_ids.th_action_register_receipt_expenditure().get(
            "context", {}
        )

        expenditure_book = self.ExpenditureBook.with_context(context).create(
            {
                "th_accounting_date": date.today(),
                "th_account_journal_id": self.AccountJournal.id,
                "th_amount": 3000000,
            }
        )

        # Ép flush và reload dữ liệu
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(
            lead.stage_id.name,
            "L7A3",
            f"❌❌❌Sai level tự động, phải là L7A3 thay vì {lead.stage_id.name}",
        )

    def test_auto_level_l7a3_complete_profile_paid_full_hp_lp(self):
        """
        Kiểm tra nhảy level theo điều kiện: Đã nộp đủ HP, LP và Hồ sơ đủ
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(
            self.StatusCategory, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"'
        )
        self.assertTrue(
            self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"'
        )
        self.assertTrue(self.OwnershipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.ProductTemplate, '❌Không tìm thấy sản phẩm "AOF-Lệ phí"')
        self.assertEqual(
            self.ProductTemplate.list_price,
            3000000,
            '❌Tiền sản phẩm "AOF-Lệ phí" phải bằng 3 triệu',
        )
        self.assertTrue(
            self.AccountJournal, '❌Không tìm thấy sổ nhật ký "TH.BIDV LHT"'
        )

        # Tạo cơ hội lead
        lead = self.CrmLead.create(
            {
                "partner_id": self.Partner1.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusCategory.id,
                "th_status_detail_id": self.StatusDetail.id,
                "th_ownership_id": self.OwnershipUnit.id,
                "th_channel_id": self.Channel.id,
                "th_source_group_id": self.SourceGroup.id,
            }
        )

        # Tạo hồ sơ
        context1 = lead.action_create_profile().get("context", {})

        profile = self.Profile.with_context(context1).create(
            {
                "th_profile_status": "full",
                "th_handover_status": "handing_over",
            }
        )

        self.assertTrue(profile.id, "❌Không tạo được hồ sơ")

        # Tạo đợt bàn giao hồ sơ
        profile.th_action_select_profile_handover()
        profile_handover_session = self.ProfileHandoverSession.create(
            {
                "name": "Đợt test bàn giao hồ sơ 2",
                "th_origin_id": self.School.id,
                "th_student_profile_ids": [(6, 0, [profile.id])],
            }
        )

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt bàn giao hồ sơ 2"
        )

        # Tạo danh sách xét tuyển
        admission_list = self.AdmissionList.create(
            {
                "name": "Đợt test danh sách xét tuyển 2",
                "th_origin_id": self.School.id,
                "th_crm_lead_ids": [(6, 0, [lead.id])],
            }
        )
        lead.th_admission_list_id = admission_list.id
        lead.change_admission()
        admission_list.th_settlement_batch = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt danh sách xét tuyển 2"
        )

        # Tạo quyết định trúng tuyển
        admission_decision = self.AdmissionDecision.create(
            {
                "name": "Quyết định trúng tuyển đợt test",
                "th_origin_id": self.School.id,
                "th_decision_date": date.today(),
                "th_admission_list_id": [(6, 0, [admission_list.id])],
            }
        )

        lead.write(
            {
                "th_admission_decision": True,
                "th_decision_id": admission_decision.id,
                "th_acceptance": (
                    admission_decision.name if admission_decision.name else False
                ),
            }
        )
        if lead.th_student_profile_id:
            lead.th_student_profile_id.write(
                {
                    "th_decision_name": admission_decision.name,
                    "th_decision_date": admission_decision.th_decision_date,
                    "th_student_code": (
                        profile.th_student_code if profile.th_student_code else False
                    ),
                }
            )
        admission_list.th_settlement = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được quyết định trúng tuyển"
        )

        # Tạo đơn hàng
        context2 = lead.action_sale_quotations_new().get("context", {})

        product = self.ProductTemplate.product_variant_id

        order = self.Order.with_context(context2).create(
            {
                "partner_id": lead.partner_id.id,
                "origin": lead.name,
                "th_type_order": "summary",
                "note": "Tạo từ setUp",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "name": f"SP: {product.name}",
                            "product_uom_qty": 1,
                            "product_uom": product.uom_id.id,
                            "price_unit": product.list_price,
                            "discount": 0,
                        },
                    )
                ],
            }
        )

        order.action_confirm()

        self.assertTrue(order.id, "❌Không tạo được đơn hàng")

        # Tạo phiếu thu chi
        context = order.invoice_ids.th_action_register_receipt_expenditure().get(
            "context", {}
        )

        expenditure_book = self.ExpenditureBook.with_context(context).create(
            {
                "th_accounting_date": date.today(),
                "th_account_journal_id": self.AccountJournal.id,
                "th_amount": 3000000,
            }
        )

        # Ép flush và reload dữ liệu
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(
            lead.stage_id.name,
            "L7A3",
            f"❌❌❌Sai level tự động, phải là L7A3 thay vì {lead.stage_id.name}",
        )

    def test_auto_level_l7a3_complete_profile_paid_over_hp_lp(self):
        """
        Kiểm tra nhảy level theo điều kiện: Nộp dư HP, LP và Hồ sơ đủ
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(
            self.StatusCategory, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"'
        )
        self.assertTrue(
            self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"'
        )
        self.assertTrue(self.OwnershipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.ProductTemplate, '❌Không tìm thấy sản phẩm "AOF-Lệ phí"')
        self.assertEqual(
            self.ProductTemplate.list_price,
            3000000,
            '❌Tiền sản phẩm "AOF-Lệ phí" phải bằng 3 triệu',
        )
        self.assertTrue(
            self.AccountJournal, '❌Không tìm thấy sổ nhật ký "TH.BIDV LHT"'
        )

        # Tạo cơ hội lead
        lead = self.CrmLead.create(
            {
                "partner_id": self.Partner2.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusCategory.id,
                "th_status_detail_id": self.StatusDetail.id,
                "th_ownership_id": self.OwnershipUnit.id,
                "th_channel_id": self.Channel.id,
                "th_source_group_id": self.SourceGroup.id,
            }
        )

        # Tạo hồ sơ
        context1 = lead.action_create_profile().get("context", {})

        profile = self.Profile.with_context(context1).create(
            {
                "th_profile_status": "full",
                "th_handover_status": "handing_over",
            }
        )

        self.assertTrue(profile.id, "❌Không tạo được hồ sơ")

        # Tạo đợt bàn giao hồ sơ
        profile.th_action_select_profile_handover()
        profile_handover_session = self.ProfileHandoverSession.create(
            {
                "name": "Đợt test bàn giao hồ sơ 3",
                "th_origin_id": self.School.id,
                "th_student_profile_ids": [(6, 0, [profile.id])],
            }
        )

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt bàn giao hồ sơ 3"
        )

        # Tạo danh sách xét tuyển
        admission_list = self.AdmissionList.create(
            {
                "name": "Đợt test danh sách xét tuyển 3",
                "th_origin_id": self.School.id,
                "th_crm_lead_ids": [(6, 0, [lead.id])],
            }
        )
        lead.th_admission_list_id = admission_list.id
        lead.change_admission()
        admission_list.th_settlement_batch = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt danh sách xét tuyển 3"
        )

        # Tạo quyết định trúng tuyển
        admission_decision = self.AdmissionDecision.create(
            {
                "name": "Quyết định trúng tuyển đợt test",
                "th_origin_id": self.School.id,
                "th_decision_date": date.today(),
                "th_admission_list_id": [(6, 0, [admission_list.id])],
            }
        )

        lead.write(
            {
                "th_admission_decision": True,
                "th_decision_id": admission_decision.id,
                "th_acceptance": (
                    admission_decision.name if admission_decision.name else False
                ),
            }
        )
        if lead.th_student_profile_id:
            lead.th_student_profile_id.write(
                {
                    "th_decision_name": admission_decision.name,
                    "th_decision_date": admission_decision.th_decision_date,
                    "th_student_code": (
                        profile.th_student_code if profile.th_student_code else False
                    ),
                }
            )
        admission_list.th_settlement = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được quyết định trúng tuyển"
        )

        # Tạo đơn hàng
        context2 = lead.action_sale_quotations_new().get("context", {})

        product = self.ProductTemplate.product_variant_id

        order = self.Order.with_context(context2).create(
            {
                "partner_id": lead.partner_id.id,
                "origin": lead.name,
                "th_type_order": "summary",
                "note": "Tạo từ setUp",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "name": f"SP: {product.name}",
                            "product_uom_qty": 1,
                            "product_uom": product.uom_id.id,
                            "price_unit": product.list_price,
                            "discount": 0,
                        },
                    )
                ],
            }
        )

        order.action_confirm()

        self.assertTrue(order.id, "❌Không tạo được đơn hàng")

        # Tạo phiếu thu chi
        context = order.invoice_ids.th_action_register_receipt_expenditure().get(
            "context", {}
        )

        expenditure_book = self.ExpenditureBook.with_context(context).create(
            {
                "th_accounting_date": date.today(),
                "th_account_journal_id": self.AccountJournal.id,
                "th_amount": 4000000,
            }
        )

        # Ép flush và reload dữ liệu
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(
            lead.stage_id.name,
            "L7A3",
            f"❌❌❌Sai level tự động, phải là L7A3 thay vì {lead.stage_id.name}",
        )

    def test_auto_level_l7a3_incomplete_profile_paid_over_hp_lp(self):
        """
        Kiểm tra nhảy level theo điều kiện: Nộp dư HP, LP và Hồ sơ thiếu
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, '❌Không tìm thấy trường "Học viện Tài Chính"')
        self.assertTrue(
            self.StatusCategory, '❌Không tìm thấy nhóm tình trạng cơ hội "Chưa xử lý"'
        )
        self.assertTrue(
            self.StatusDetail, '❌Không tìm thấy trạng thái chi tiết "Chưa xử lý"'
        )
        self.assertTrue(self.OwnershipUnit, '❌Không tìm thấy đơn vị sở hữu "AUM"')
        self.assertTrue(self.SourceGroup, '❌Không tìm thấy nhóm nguồn "GIỚI THIỆU"')
        self.assertTrue(self.Channel, '❌Không tìm thấy kênh "Lọc"')
        self.assertTrue(self.ProductTemplate, '❌Không tìm thấy sản phẩm "AOF-Lệ phí"')
        self.assertEqual(
            self.ProductTemplate.list_price,
            3000000,
            '❌Tiền sản phẩm "AOF-Lệ phí" phải bằng 3 triệu',
        )
        self.assertTrue(
            self.AccountJournal, '❌Không tìm thấy sổ nhật ký "TH.BIDV LHT"'
        )

        # Tạo cơ hội lead
        lead = self.CrmLead.create(
            {
                "partner_id": self.Partner3.id,
                "th_origin_id": self.School.id,
                "th_status_group_id": self.StatusCategory.id,
                "th_status_detail_id": self.StatusDetail.id,
                "th_ownership_id": self.OwnershipUnit.id,
                "th_channel_id": self.Channel.id,
                "th_source_group_id": self.SourceGroup.id,
            }
        )

        # Tạo hồ sơ
        context1 = lead.action_create_profile().get("context", {})

        profile = self.Profile.with_context(context1).create(
            {
                "th_profile_status": "missing",
                "th_handover_status": "handing_over",
            }
        )

        self.assertTrue(profile.id, "❌Không tạo được hồ sơ")

        # Tạo đợt bàn giao hồ sơ
        profile.th_action_select_profile_handover()
        profile_handover_session = self.ProfileHandoverSession.create(
            {
                "name": "Đợt test bàn giao hồ sơ 4",
                "th_origin_id": self.School.id,
                "th_student_profile_ids": [(6, 0, [profile.id])],
            }
        )

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt bàn giao hồ sơ 4"
        )

        # Tạo danh sách xét tuyển
        admission_list = self.AdmissionList.create(
            {
                "name": "Đợt test danh sách xét tuyển 4",
                "th_origin_id": self.School.id,
                "th_crm_lead_ids": [(6, 0, [lead.id])],
            }
        )
        lead.th_admission_list_id = admission_list.id
        lead.change_admission()
        admission_list.th_settlement_batch = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được đợt danh sách xét tuyển 4"
        )

        # Tạo quyết định trúng tuyển
        admission_decision = self.AdmissionDecision.create(
            {
                "name": "Quyết định trúng tuyển đợt test 4",
                "th_origin_id": self.School.id,
                "th_decision_date": date.today(),
                "th_admission_list_id": [(6, 0, [admission_list.id])],
            }
        )

        lead.write(
            {
                "th_admission_decision": True,
                "th_decision_id": admission_decision.id,
                "th_acceptance": (
                    admission_decision.name if admission_decision.name else False
                ),
            }
        )
        if lead.th_student_profile_id:
            lead.th_student_profile_id.write(
                {
                    "th_decision_name": admission_decision.name,
                    "th_decision_date": admission_decision.th_decision_date,
                    "th_student_code": (
                        profile.th_student_code if profile.th_student_code else False
                    ),
                }
            )
        admission_list.th_settlement = True

        self.assertTrue(
            profile_handover_session.id, "❌Không tạo được quyết định trúng tuyển 4"
        )

        # Tạo đơn hàng
        context2 = lead.action_sale_quotations_new().get("context", {})

        product = self.ProductTemplate.product_variant_id

        order = self.Order.with_context(context2).create(
            {
                "partner_id": lead.partner_id.id,
                "origin": lead.name,
                "th_type_order": "summary",
                "note": "Tạo từ setUp",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": product.id,
                            "name": f"SP: {product.name}",
                            "product_uom_qty": 1,
                            "product_uom": product.uom_id.id,
                            "price_unit": product.list_price,
                            "discount": 0,
                        },
                    )
                ],
            }
        )

        order.action_confirm()

        self.assertTrue(order.id, "❌Không tạo được đơn hàng")

        # Tạo phiếu thu chi
        context = order.invoice_ids.th_action_register_receipt_expenditure().get(
            "context", {}
        )

        expenditure_book = self.ExpenditureBook.with_context(context).create(
            {
                "th_accounting_date": date.today(),
                "th_account_journal_id": self.AccountJournal.id,
                "th_amount": 4000000,
            }
        )

        # Ép flush và reload dữ liệu
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertEqual(
            lead.stage_id.name,
            "L7A3",
            f"❌❌❌Sai level tự động, phải là L7A3 thay vì {lead.stage_id.name}",
        )