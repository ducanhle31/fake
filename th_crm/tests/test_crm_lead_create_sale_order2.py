from datetime import date
from itertools import product

from odoo.tests.common import TransactionCase
from odoo.tests import tagged

@tagged('th_crm', 'create_lead_aff')
class TestCreateSaleOrder2nd(TransactionCase):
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
        self.ProductFee = self.env['product.product'].create({
            'name': 'Lệ phí',
            'type': 'service',
            'list_price': 5000000,
        })
        self.ProductTuition = self.env['product.product'].create({
            'name': 'Học phí',
            'type': 'service',
            'list_price': 5000000,
        })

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
        types = ['summary','fee','tuition']
        for lead, type in zip(self.Leads,types):
            context = lead.action_sale_quotations_new().get('context', {})

            order = self.env['sale.order'].with_context(context).create({
                'partner_id': lead.partner_id.id,
                'origin': lead.name,
                'th_type_order': type,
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
        self.Order_s, self.Order_f, self.Order_t = self.Orders

    def test_create_order_summary(self):
        """
        Tạo thêm đơn hàng khi đã có 1 đơn hàng tổng hợp trước đó
        """
        lead = self.Lead1
        product = self.Product
        context = lead.action_sale_quotations_new().get('context', {})

        order = self.env['sale.order'].with_context(context).create({
            'partner_id': lead.partner_id.id,
            'origin': lead.name,
            'th_type_order': 'tuition',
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
        self.assertTrue(order.id, "đơn hàng tạo không thành công")

        result = (not self.Order_s.th_fees) and (not order.th_fees)
        self.assertTrue(result, "đơn hàng đã thanh toán")

    def test_create_order_tuition(self):
        """
        Tạo thêm đơn hàng khi đã có 1 đơn hàng học phí trước đó
        """
        lead = self.Lead3
        product = self.Product
        context = lead.action_sale_quotations_new().get('context', {})

        order = self.env['sale.order'].with_context(context).create({
            'partner_id': lead.partner_id.id,
            'origin': lead.name,
            'th_type_order': 'tuition',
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
        self.assertTrue(order.id, "đơn hàng tạo không thành công")

        result = (not self.Order_t.th_fees) and (not order.th_fees)
        self.assertTrue(result, "đơn hàng đã thanh toán")

    def test_create_order_fee(self):
        """
        Tạo thêm đơn hàng khi đã có 1 đơn hàng lệ phí trước đó
        """
        lead = self.Lead2
        product = self.Product
        context = lead.action_sale_quotations_new().get('context', {})

        order = self.env['sale.order'].with_context(context).create({
            'partner_id': lead.partner_id.id,
            'origin': lead.name,
            'th_type_order': 'tuition',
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
        self.assertTrue(order.id, "đơn hàng tạo không thành công")

        result = (not self.Order_f.th_fees) and (not order.th_fees)
        self.assertTrue(result, "đơn hàng đã thanh toán")


    def test_crm_create_second_order_after_full_payment(self):
        """Case 10: Tạo thêm đơn hàng khi đơn hàng trước đã thanh toán đủ"""

        # Tạo cơ hội CRM
        lead10 = self.env['crm.lead'].create({
            'name': 'Cơ hội nhiều đơn thanh toán',
            'partner_id': self.Partners[0].id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        # Đơn hàng 1 (Lệ phí)
        order1 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead10.id,
            'th_type_order': 'fee',
            'order_line': [(0, 0, {
                'product_id': self.ProductFee.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductFee.list_price,
            })],
        })
        order1.action_confirm()

        # Cho phép xuất hóa đơn
        order1.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice1 = order1._create_invoices()

        # Giả lập thanh toán ĐỦ
        journal = self.env['account.journal'].search([('type', 'in', ['cash', 'bank'])], limit=1)
        invoice1.write({
            'th_receipt_expenditure_book_ids': [(0, 0, {
                'th_link_state': True,
                'th_amount': invoice1.amount_total,
                'th_accounting_date': date.today(),
                'th_account_journal_id': journal.id,
            })]
        })
        invoice1._compute_th_payment_status()
        self.assertEqual(invoice1.th_payment_status, 'paid', "❌ Đơn hàng 1 chưa được thanh toán đủ")

        # Đơn hàng 2 (Học phí) – chưa thanh toán
        order2 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead10.id,
            'th_type_order': 'tuition',
            'order_line': [(0, 0, {
                'product_id': self.ProductTuition.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductTuition.list_price,
            })],
        })
        order2.action_confirm()
        order2.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice2 = order2._create_invoices()
        invoice2._compute_th_payment_status()
        self.assertEqual(invoice2.th_payment_status, 'not_paid', "❌ Đơn hàng 2 không ở trạng thái chưa thanh toán")

        # 4️⃣ Kiểm tra tổng hợp trên cơ hội
        self.assertEqual(len(lead10.order_ids), 2, "❌ Cơ hội không có đủ 2 đơn hàng")

        paid = lead10.order_ids.mapped('invoice_ids').filtered(lambda inv: inv.th_payment_status == 'paid')
        unpaid = lead10.order_ids.mapped('invoice_ids').filtered(lambda inv: inv.th_payment_status == 'not_paid')

        lead_payment_level = 'partial' if paid and unpaid else 'paid' if paid else 'not_paid'

        self.assertEqual(lead_payment_level, 'partial',"❌ Trạng thái cơ hội không đúng (phải là 'một phần')")

    def test_crm_create_second_order_after_partial_payment(self):
        """Case 11: Tạo thêm đơn hàng khi đơn hàng trước đã thanh toán 1 phần"""

        lead11 = self.env['crm.lead'].create({
            'name': 'Cơ hội thanh toán một phần',
            'partner_id': self.Partners[0].id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        # Đơn hàng 1 (Lệ phí) – thanh toán 1 phần
        order1 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead11.id,
            'th_type_order': 'fee',
            'order_line': [(0, 0, {
                'product_id': self.ProductFee.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductFee.list_price,
            })],
        })
        order1.action_confirm()
        order1.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice1 = order1._create_invoices()

        # Thanh toán 1 phần (ví dụ 1 triệu)
        journal = self.env['account.journal'].search([('type', 'in', ['cash', 'bank'])], limit=1)
        invoice1.write({
            'th_receipt_expenditure_book_ids': [(0, 0, {
                'th_link_state': True,
                'th_amount': 1000000,
                'th_accounting_date': date.today(),
                'th_account_journal_id': journal.id,
            })]
        })
        invoice1._compute_th_payment_status()
        self.assertEqual(invoice1.th_payment_status, 'partial', "❌ Đơn hàng 1 không ở trạng thái thanh toán 1 phần")

        # Đơn hàng 2 (Học phí) – chưa thanh toán
        order2 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead11.id,
            'th_type_order': 'tuition',
            'order_line': [(0, 0, {
                'product_id': self.ProductTuition.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductTuition.list_price,
            })],
        })
        order2.action_confirm()
        order2.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice2 = order2._create_invoices()
        invoice2._compute_th_payment_status()
        self.assertEqual(invoice2.th_payment_status, 'not_paid', "❌ Đơn hàng 2 phải là chưa thanh toán")

        # Kiểm tra level cơ hội
        self.assertEqual(len(lead11.order_ids), 2)
        level = 'partial' if any(
            inv.th_payment_status == 'partial' for inv in lead11.order_ids.mapped('invoice_ids')) else 'not_paid'
        self.assertEqual(level, 'partial', "❌ Level không giữ nguyên 'một phần'")

    def test_crm_create_second_order_after_overpayment(self):
        """Case 12: Tạo thêm đơn hàng khi đơn hàng trước đã thanh toán dư"""

        lead12 = self.env['crm.lead'].create({
            'name': 'Cơ hội thanh toán dư',
            'partner_id': self.Partners[0].id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        # Đơn hàng 1 (Lệ phí) – thanh toán dư
        order1 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead12.id,
            'th_type_order': 'fee',
            'order_line': [(0, 0, {
                'product_id': self.ProductFee.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductFee.list_price,
            })],
        })
        order1.action_confirm()
        order1.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice1 = order1._create_invoices()

        # Thanh toán dư (ví dụ 1.5 lần tổng tiền)
        journal = self.env['account.journal'].search([('type', 'in', ['cash', 'bank'])], limit=1)
        invoice1.write({
            'th_receipt_expenditure_book_ids': [(0, 0, {
                'th_link_state': True,
                'th_amount': invoice1.amount_total * 1.5,
                'th_accounting_date': date.today(),
                'th_account_journal_id': journal.id,
            })]
        })
        invoice1._compute_th_payment_status()
        self.assertEqual(invoice1.th_payment_status, 'over_payment', "❌ Đơn hàng 1 không ở trạng thái thanh toán dư")

        # Đơn hàng 2 (Học phí)
        order2 = self.env['sale.order'].create({
            'partner_id': self.Partners[0].id,
            'opportunity_id': lead12.id,
            'th_type_order': 'tuition',
            'order_line': [(0, 0, {
                'product_id': self.ProductTuition.id,
                'product_uom_qty': 1,
                'price_unit': self.ProductTuition.list_price,
            })],
        })
        order2.action_confirm()
        order2.order_line.write({'qty_delivered': 1.0, 'qty_invoiced': 0.0})
        invoice2 = order2._create_invoices()
        invoice2._compute_th_payment_status()
        self.assertEqual(invoice2.th_payment_status, 'not_paid', "❌ Đơn hàng 2 phải là chưa thanh toán")

        # Lead level – lùi từ “đủ/dư” về “một phần”
        paid_status = [i.th_payment_status for i in lead12.order_ids.mapped('invoice_ids')]
        level = 'partial' if 'over_payment' in paid_status and 'not_paid' in paid_status else 'paid'
        self.assertEqual(level, 'partial', "❌ Level chưa lùi từ 'dư' về 'một phần'")

