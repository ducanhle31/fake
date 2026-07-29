from itertools import product

from odoo.tests.common import TransactionCase
from odoo.tests import tagged
from datetime import date, datetime, time

@tagged('th_crm', 'auto_next_level')
class TestAutoNextLevelL6A(TransactionCase):
    def setUp(self):
        super().setUp()

        # Tham chiếu dữ liệu dùng chung
        self.School = self.env['th.origin'].search([('name', '=', 'Học viện Tài Chính')], limit=1)
        self.StatusCategory = self.env['th.status.category'].search([
            ('name', '=', 'Chưa xử lý'), ('th_type', '=', 'crm')
        ], limit=1)
        self.StatusDetail = self.env['th.status.detail'].search([('name', '=', 'Chưa xử lý1')], limit=1)
        self.OwnershipUnit = self.env['th.ownership.unit'].search([('name', '=', 'AUM')], limit=1)
        self.Channel = self.env['th.info.channel'].search([('name', '=', 'Lọc')], limit=1)
        self.SourceGroup = self.env['th.source.group'].search([('name', '=', 'GIỚI THIỆU')], limit=1)

        # Tạo danh sách khách hàng
        self.Partners = self.env['res.partner'].create([
            {'name': 'Khách 1', 'phone': '0911111111'},
            {'name': 'Khách 2', 'phone': '0922222222'},
            {'name': 'Khách 3', 'phone': '0933333333'},
        ])

        # Tạo danh sách lead
        self.Leads = []
        for partner in self.Partners:
            lead = self.env['crm.lead'].create({
                'partner_id': partner.id,
                'th_origin_id': self.School.id,
                'th_status_group_id': self.StatusCategory.id,
                'th_status_detail_id': self.StatusDetail.id,
                'th_ownership_id': self.OwnershipUnit.id,
                'th_channel_id': self.Channel.id,
                'th_source_group_id': self.SourceGroup.id,
            })
            self.Leads.append(lead)

        self.Lead1, self.Lead2, self.Lead3 = self.Leads



        # Tìm sản phẩm mẫu
        template = self.env['product.template'].search([
            ('name', '=', 'AOF-Lệ phí')
        ], limit=1)

        if not template:
            raise ValueError("❌ Không tìm thấy product.template với tên: [AOF.LP] AOF-Lệ phí")

        product = template.product_variant_id
        self.Product = product

        # Tạo đơn hàng
        self.Orders = []
        for lead in self.Leads:
            context = lead.action_sale_quotations_new().get('context', {})

            order = self.env['sale.order'].with_context(context).create({
                'partner_id': lead.partner_id.id,
                'origin': lead.name,
                'th_type_order': 'summary',
                'note': 'Tạo từ setUp',
                'order_line': [(0, 0, {
                    'product_id': product.id,
                    'product_uom_qty': 1,
                    'product_uom': product.uom_id.id,
                    'price_unit': 1000,
                    'name': f'SP: {product.name}',
                })]
            })

            order.action_confirm()

            self.Orders.append(order)

        # Truy cập nhanh từng order (nếu bạn muốn dùng tên biến cụ thể)
        self.Order1, self.Order2, self.Order3 = self.Orders




    def test_mising_profile_partial_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ thiếu
        Đã bàn gia hồ sơ
        Đã nộp lệ phí,học phí một phần"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'missing',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 500,
        })
        lead.th_auto_next_level()
        # print(lead.stage_id.name)
        self.assertTrue(lead.stage_id.name == 'L6A1', f"Sai level tự động, phải là L6A1 thay vì {lead.stage_id.name}")

    def test_full_profile_partial_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ đủ
        Đã bàn gia hồ sơ
        Đã nộp lệ phí,học phí một phần"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'full',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 500,
        })
        lead.th_auto_next_level()
        # print(lead.stage_id.name)
        self.assertTrue(lead.stage_id.name == 'L6A1', f"Sai level tự động, phải là L6A1 thay vì {lead.stage_id.name}")

    def test_mising_profile_full_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ thiếu
        Đã bàn gia hồ sơ
        Đã nộp lệ phí,học phí toàn phần"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'missing',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 1000,
        })
        lead.th_auto_next_level()
        self.assertTrue(lead.stage_id.name == 'L6A2', f"Sai level tự động, phải là L6A2 thay vì {lead.stage_id.name}")

    def test_full_profile_full_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ đủ
        Đã bàn gia hồ sơ
        Đã nộp lệ phí,học phí toàn phần"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'full',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 1000,
        })
        lead.th_auto_next_level()
        self.assertTrue(lead.stage_id.name == 'L6A2', f"Sai level tự động, phải là L6A2 thay vì {lead.stage_id.name}")

    def test_mising_profile_over_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ thiếu
        Đã bàn gia hồ sơ
        Nộp lệ phí,học phí dư"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'missing',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 1100,
        })
        lead.th_auto_next_level()
        self.assertTrue(lead.stage_id.name == 'L6A2', f"Sai level tự động, phải là L6A2 thay vì {lead.stage_id.name}")

    def test_full_profile_over_paid_handover(self):
        """
        "Kiểm tra nhảy level theo điều kiện:
        Hồ sơ đủ
        Đã bàn gia hồ sơ
        Nộp lệ phí,học phí dư"
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'full',
            'th_handover_status': 'handing_over',
        })

        # 🔹 Tạo đợt bàn giao
        handover = self.env['th.profile.handover.session'].create({
            'name': 'Đợt bàn giao Học viện Tài Chính',
            'th_origin_id': self.School.id,
        })

        result = handover.action_take_profile()
        profile.th_handover_list_id = handover.id
        profile.th_check_handover = True
        profile.th_selected_handover = True
        handover._compute_th_student_profile_count()
        handover.action_handover()

        journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)

        invoice_ctx = self.Order2.invoice_ids[0].th_action_register_receipt_expenditure().get('context', {})
        invoice = self.env['th.receipt.expenditure.book'].with_context(invoice_ctx).create({
            'th_accounting_date': date.today(),
            'th_account_journal_id': journal.id,
            'th_amount': 1100,
        })
        lead.th_auto_next_level()
        self.assertTrue(lead.stage_id.name == 'L6A2', f"Sai level tự động, phải là L6A2 thay vì {lead.stage_id.name}")