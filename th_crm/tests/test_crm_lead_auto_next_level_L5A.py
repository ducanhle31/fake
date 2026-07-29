from itertools import product

from odoo.tests.common import TransactionCase
from odoo.tests import tagged

@tagged('th_crm', 'create_lead_aff')
class TestAutoNextLevelL5A(TransactionCase):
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
            {'name': 'Khách 4', 'phone': '0944444444'},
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

        self.Lead1, self.Lead2, self.Lead3, self.Lead4 = self.Leads

        self.Leads_order = [self.Lead3, self.Lead4]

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
        for lead in self.Leads_order:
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
                    'price_unit': 1,
                    'name': f'SP: {product.name}',
                })]
            })

            order.action_confirm()

            self.Orders.append(order)

        # Truy cập nhanh từng order (nếu bạn muốn dùng tên biến cụ thể)
        self.Order1, self.Order2 = self.Orders

    def test_profile_missing_no_order(self):
        """
        Kiểm tra nhảy level theo điều kiện: hồ sơ thiếu Chưa có đơn hàng
        """
        lead = self.Lead1

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'missing'
        })
        self.assertTrue(lead.th_student_profile_id.id, "Không tạo được hồ sơ")
        self.assertTrue(lead.stage_id.name == 'L5A1', f"Sai level tự động, phải là L5A1 thay vì {lead.stage_id.name}")


    def test_profile_full_no_order(self):
        """
        Kiểm tra nhảy level theo điều kiện: hồ sơ đủ Chưa có đơn hàng
        """
        lead = self.Lead2

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'full'
        })
        self.assertTrue(lead.th_student_profile_id.id, "Không tạo được hồ sơ")
        self.assertTrue(lead.stage_id.name == 'L5A2', f"Sai level tự động, phải là L5A2 thay vì {lead.stage_id.name}")

    def test_profile_missing_has_order(self):
        """
        Kiểm tra nhảy level theo điều kiện: hồ sơ thiếu
        Có đơn hàng chưa thanh toán
        """
        lead = self.Lead3

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'missing'
        })
        self.assertTrue(lead.th_student_profile_id.id, "Không tạo được hồ sơ")
        self.assertTrue(lead.stage_id.name == 'L5A1', f"Sai level tự động, phải là L5A1 thay vì {lead.stage_id.name}")

    def test_profile_full_has_order(self):
        """
        Kiểm tra nhảy level theo điều kiện: hồ sơ đủ
        Có đơn hàng chưa thanh toán
        """
        lead = self.Lead4

        ctx = lead.action_create_profile().get('context', {})
        profile = self.env['th.student.profile'].with_context(ctx).create({
            'th_profile_status': 'full'
        })
        self.assertTrue(lead.th_student_profile_id.id, "Không tạo được hồ sơ")
        self.assertTrue(lead.stage_id.name == 'L5A2', f"Sai level tự động, phải là L5A2 thay vì {lead.stage_id.name}")

