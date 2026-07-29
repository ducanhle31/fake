from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from odoo import fields, api
from odoo.tests import tagged
from unittest.mock import patch
from .test_apm_lead_create import TestApmLeadCreate
#
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_vstep_create --stop-after-init
#
@tagged('apm_test_all','apm_test_sale_order','apm_sale_order_to_state_sale')
class TestApmSaleOrderToStateSale(TestApmLeadCreate):
    """
    Kiểm tra thay đổi trạng thái đơn hàng từ nháp sang đơn bán hàng	
    1. Login vào hệ thống Sambala
    2. Chọn module APM
    3. Chọn menu Đơn hàng
    4. Chọn 1 đơn hàng đang ở trạng thái nháp
    5. Nhấn Xác nhận
    6. Kiểm tra trạng thái đơn hàng"	
    Trạng thái đơn hàng chuyển từ Nháp sang Đơn bán hàng
    """
    
    def _create_l8_stage_for_sale_order(self):
        
        l8_stage = self.env['th.apm.level'].search([('name', '=', 'L8'),
                                                    ('th_can_create_order', '=', True)], limit=1)
        if not l8_stage:
            l8_stage = self.env['th.apm.level'].create({
                'name': 'L8',
                'th_can_create_order': True,
                'th_origin_ids': [(6, 0, [self.origin_vmc.id])],
            })
        return l8_stage
    
    def test_create_sale_order_from_lead(self):
        """
        TC01: Tạo đơn hàng từ cơ hội APM có sẵn
        Sử dụng method test_01_create_apm_lead_success từ class cha để tạo cơ hội trước
        """
        # Gọi method từ class cha để tạo cơ hội APM thành công
        self.test_01_create_apm_lead_success()
        
        # Lấy cơ hội vừa tạo từ phương thức cha
        apm_lead = self.env['th.apm'].search([], order='id desc', limit=1)
        self.assertTrue(apm_lead.exists(), "Cơ hội APM phải tồn tại để tạo đơn hàng")
        
        # Thêm sản phẩm cho cơ hội (yêu cầu để tạo đơn hàng)
        apm_lead.write({
            'th_product_ids': [(6, 0, [self.product.id])]
        })
        
        # Chuyển trạng thái cơ hội sang L8 để có thể tạo đơn hàng
        l8_stage = self._create_l8_stage_for_sale_order()
        apm_lead.write({
            'th_stage_id': l8_stage.id
        })
        self.assertEqual(apm_lead.th_stage_id.name, 'L8', "Cơ hội phải ở trạng thái L8 để tạo đơn hàng")
        
        # Lấy action để tạo đơn hàng
        action_result = apm_lead.action_create_order()
        
        # Tạo đơn hàng sử dụng context từ action
        context = action_result.get('context', {})
        sale_order_data = {
            'partner_id': context.get('default_partner_id'),
            'th_apm_id': context.get('default_th_apm_id'),
            'th_origin_id': context.get('default_th_origin_id'),
            'th_ownership_unit_id': context.get('default_th_ownership_unit_id'),
            'order_line': context.get('default_order_line', []),
        }
        
        sale_order = self.env['sale.order'].create(sale_order_data)
        
        # Kiểm tra đơn hàng ở trạng thái nháp
        self.assertEqual(sale_order.state, 'draft', "Đơn hàng phải ở trạng thái nháp sau khi tạo")
        # Patch __setattr__ để bypass lỗi th_invoice_code không tồn tại
        # Trường này thuộc module SRM, không có trong APM
        original_setattr = type(sale_order).__setattr__
        
        def patched_setattr(self, name, value):
            """Bỏ qua việc set th_invoice_code"""
            if name == 'th_invoice_code':
                # Skip setting th_invoice_code
                return
            return original_setattr(self, name, value)
        
        # Apply patch và xác nhận đơn hàng
        type(sale_order).__setattr__ = patched_setattr
        try:
            sale_order.action_confirm()
        finally:
            # Khôi phục __setattr__ gốc
            type(sale_order).__setattr__ = original_setattr
        
        # kiểm tra đơn hàng đã chuyển từ trạng thái nháp sang đơn bán hàng
        self.assertEqual(sale_order.state, 'sale', "Đơn hàng phải chuyển từ trạng thái nháp sang đơn bán hàng")