from datetime import date

from odoo.tests.common import TransactionCase, tagged
import logging

_logger = logging.getLogger(__name__)

@tagged('test_crm_lead_create_order')
class TestCrmLeadCreateOrder(TransactionCase):

    def _create_product(self, name, price):
        p = self.env['product.product'].create({
            'name': name,
            'type': 'service',
            'list_price': price,
        })
        p.product_tmpl_id.write({
            'invoice_policy': 'order',
            'service_type': 'manual',
        })
        return p

    def setUp(self):
        self.Partner = self.env['res.partner'].create({
            'name': 'test',
            'phone': '016786576',
        })
        self.School = self.env['th.origin'].search([('name', '=', 'Học viện Tài Chính')], limit=1)
        self.StatusCategory = self.env['th.status.category'].search([
            ('name', '=', 'Chưa xử lý'), ('th_type', '=', 'crm')
        ], limit=1)
        self.StatusDetail = self.env['th.status.detail'].search([('name', '=', 'Chưa xử lý1')], limit=1)
        self.OwnershipUnit = self.env['th.ownership.unit'].search([('name', '=', 'AUM')], limit=1)
        self.Channel = self.env['th.info.channel'].search([('name', '=', 'Lọc')], limit=1)
        self.SourceGroup = self.env['th.source.group'].search([('name', '=', 'GIỚI THIỆU')], limit=1)
        self.ProductFee = self._create_product('Lệ phí', 300000)
        self.ProductTuition = self._create_product('Học phí', 3000000)

    def _create_lead(self, name):
        return self.env['crm.lead'].create({
            'name': name,
            'partner_id': self.Partner.id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

    def _create_order_and_invoice(self, lead, order_type, product):
        order = self.env['sale.order'].create({
            'partner_id': self.Partner.id,
            'opportunity_id': lead.id,
            'th_type_order': order_type,
            'order_line': [(0, 0, {
                'product_id': product.id,
                'product_uom_qty': 1,
                'price_unit': product.list_price,
            })]
        })
        order.action_confirm()
        if not any(order.order_line.mapped('qty_to_invoice')):
            order.order_line.write({'qty_delivered': 1, 'qty_invoiced': 0})
        invoice = order._create_invoices()
        self.assertTrue(invoice, f"Không tạo được hóa đơn cho {order_type}")
        return order, invoice

    def test_crm_create_summary_order(self):
        """Case 1: Tạo đơn hàng Tổng hợp"""
        lead = self._create_lead('Cơ hội đơn tổng hợp')
        order, invoice = self._create_order_and_invoice(lead, 'summary', self.ProductTuition)
        self.assertEqual(order.th_type_order, 'summary', "Loại đơn không phải Tổng hợp")
        _logger.info(f"Hóa đơn tổng hợp: {invoice.id} – {invoice.amount_total}")

    def test_crm_create_tuition_order(self):
        """Case 2: Tạo đơn hàng Học phí"""
        lead = self._create_lead('Cơ hội học phí')
        order, invoice = self._create_order_and_invoice(lead, 'tuition', self.ProductTuition)
        self.assertEqual(order.th_type_order, 'tuition', "Loại đơn không phải Học phí")
        _logger.info(f"Hóa đơn học phí: {invoice.id} – {invoice.amount_total}")

    def test_crm_create_fee_order(self):
        """Case 3: Tạo đơn hàng Lệ phí"""
        lead = self._create_lead('Cơ hội lệ phí')
        order, invoice = self._create_order_and_invoice(lead, 'fee', self.ProductFee)
        self.assertEqual(order.th_type_order, 'fee', "  Loại đơn không phải Lệ phí")
        _logger.info(f"Hóa đơn lệ phí: {invoice.id} – {invoice.amount_total}")
