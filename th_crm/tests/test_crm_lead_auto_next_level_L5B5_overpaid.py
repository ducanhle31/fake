from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import date


@tagged("auto_l5b5_overpaid")
class TestAutoNextLevelL5B5Overpaid(TransactionCase):
    def setUp(self):

        # Tham chiếu dữ liệu dùng chung
        self.CrmLead = self.env["crm.lead"]
        self.Profile = self.env["th.student.profile"]
        self.ProductTemplate = self.env["product.template"].search([("name","=","AOF-Lệ phí")], limit=1)
        self.Order = self.env["sale.order"]
        self.ExpenditureBook = self.env["th.receipt.expenditure.book"]
        self.AccountJournal = self.env["account.journal"].search([("name", "=", "TH.BIDV LHT")], limit=1)

        self.School = self.env["th.origin"].search(
            [("name", "=", "Học viện Tài Chính")], limit=1
        )
        self.StatusCategory = self.env["th.status.category"].search(
            [("name", "=", "Chưa xử lý"), ("th_type", "=", "crm")], limit=1
        )
        self.StatusDetail = self.env["th.status.detail"].search(
            [("th_status_category_id", "=", self.StatusCategory.id), ("name", "ilike", "Chưa xử lý"), ("th_type", "=", "crm")], limit=1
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


    def test_auto_level_incomplete_profile_overpaid_hp_lp(self):
        """
        Kiểm tra nhảy level theo điều kiện: Hồ sơ thiếu, Đã nộp dư HP, LP
        """

        # Kiểm tra dữ liệu kiểm tra và tiền điều kiện
        self.assertTrue(self.School, "❌Không tìm thấy trường \"Học viện Tài Chính\"")
        self.assertTrue(self.StatusCategory, "❌Không tìm thấy nhóm tình trạng cơ hội \"Chưa xử lý\"")
        self.assertTrue(self.StatusDetail, "❌Không tìm thấy trạng thái chi tiết \"Chưa xử lý\"")
        self.assertTrue(self.OwnershipUnit, "❌Không tìm thấy đơn vị sở hữu \"AUM\"")
        self.assertTrue(self.SourceGroup, "❌Không tìm thấy nhóm nguồn \"GIỚI THIỆU\"")
        self.assertTrue(self.Channel, "❌Không tìm thấy kênh \"Lọc\"")
        self.assertTrue(self.ProductTemplate, "❌Không tìm thấy sản phẩm \"AOF-Lệ phí\"")
        self.assertEqual(self.ProductTemplate.list_price, 3000000,"❌Tiền sản phẩm \"AOF-Lệ phí\" phải bằng 3 triệu")
        self.assertTrue(self.AccountJournal, "❌Không tìm thấy sổ nhật ký \"TH.BIDV LHT\"")
        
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

        profile = self.Profile.with_context(context1).create({
            "th_profile_status":"missing",
        })

        self.assertTrue(profile.id, "❌Không tạo được hồ sơ")

        # Tạo đơn hàng
        context2 = lead.action_sale_quotations_new().get("context", {})

        product = self.ProductTemplate.product_variant_id

        order = (
            self.Order
            .with_context(context2)
            .create(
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
        )

        order.action_confirm()

        self.assertTrue(order.id, "❌Không tạo được đơn hàng")

        # Tạo phiếu thu chi dư
        context = order.invoice_ids.th_action_register_receipt_expenditure().get("context", {})

        expenditure_book = self.ExpenditureBook.with_context(context).create({
            "th_accounting_date": date.today(),
            "th_account_journal_id": self.AccountJournal.id,
            "th_amount": 4000000
        })

        # Ép flush và reload dữ liệu
        self.env.flush_all()
        self.env.invalidate_all()

        
        self.assertEqual(
            lead.stage_id.name, "L5B5",
            f"❌❌❌Sai level tự động, phải là L5B5 thay vì {lead.stage_id.name}",
        )


