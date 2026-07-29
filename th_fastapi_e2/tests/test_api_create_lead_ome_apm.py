# -*- coding: utf-8 -*-
"""
Test case cho API tạo đơn hàng từ website OME và tạo cơ hội APM
Author: AUM Company
Date: 2025-09-29
"""
import json
import time
import logging
from datetime import datetime, timedelta
from odoo.tests.common import HttpCase, tagged
from odoo.addons.th_fastapi_e2.models.sale_order import SaleOrder
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

# python odoo-bin -c odoo.conf -d <db_name> --test-tags=apm_ome_create_lead --stop-after-init

@tagged('apm_test_all','apm_ome_create_lead')
class TestAPICreateLeadOMEAPM(HttpCase):
    """
    Test case cho chức năng tạo cơ hội APM từ website OME thông qua API
    
    Quy trình test:
    1. Mô phỏng khách hàng truy cập website OME
    2. Chọn sản phẩm và thực hiện mua hàng
    3. Gọi API tạo đơn hàng 
    4. Kiểm tra đơn hàng được tạo thành công
    5. Kiểm tra cơ hội APM được tạo từ background task
    """

    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
        super().setUpClass()
        
        # Tạo FastAPI endpoint cho test
        cls.fastapi_endpoint = cls.env['fastapi.endpoint'].search([
            ('app', '=', 'e2_v1')
        ], limit=1)
        
        if not cls.fastapi_endpoint:
            raise ValueError("Không tìm thấy FastAPI endpoint với app='e2_v1'. Vui lòng tạo endpoint trước khi chạy test.")
        
        # Thiết lập API URLs từ endpoint configuration
        cls._setup_api_urls()
        
        # Tạo dữ liệu cần thiết cho test
        cls._setup_test_data()
    
    @classmethod
    def _setup_api_urls(cls):
        """Thiết lập URLs API dựa trên cấu hình FastAPI endpoint"""
        root_path = cls.fastapi_endpoint.root_path
        
        # Tạo base URL với port từ cấu hình
        base_url = cls.env['ir.config_parameter'].sudo().get_param('web.base.url')
        
        # URL đầy đủ = base_url + root_path + api_path
        cls.api_base_url = f"{base_url}{root_path}"
        cls.saleorders_url = f"{cls.api_base_url}/api/saleorders"
        
    @classmethod
    def _setup_test_data(cls):
        """Thiết lập dữ liệu test cần thiết"""
        
        # Tạo module APM reference nếu chưa có
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module', raise_if_not_found=False)
        if not cls.apm_module:
            cls.apm_module = cls.env['th.module'].create({
                'name': 'APM Module',
                'code': 'apm'
            })
            
        # Tạo origin VMC reference nếu chưa có
        cls.origin_vmc = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_vmc:
            cls.origin_vmc = cls.env['th.origin'].create({
                'name': 'VMC Origin',
                'code': 'vmc'
            })
            
        # Sử dụng sản phẩm có sẵn trong hệ thống để tránh vấn đề quyền truy cập
        # Tìm sản phẩm có sẵn và public có thể truy cập
        cls.vmc_variant = cls.env['product.product'].search([
            ('active', '=', True),
            ('sale_ok', '=', True),
            ('th_origin_id', '=', cls.origin_vmc.id)
        ], limit=1, order='id desc')
        
        if not cls.vmc_variant:
            raise ValueError("Không tìm thấy sản phẩm nào có sẵn để test")
            
        cls.test_product_vmc = cls.vmc_variant.product_tmpl_id
        
        # Tạo pricelist
        cls.test_pricelist = cls.env['product.pricelist'].create({
            'name': 'Test Pricelist',
            'currency_id': cls.env.company.currency_id.id,
        })

    def _get_api_headers(self):
        """Lấy headers cho API request"""
        return {
            'Content-Type': 'application/json',
            'api-key': self.fastapi_endpoint.th_api_key,
        }
    
    def _get_api_url(self, endpoint_path='saleorders'):
        if endpoint_path == 'saleorders':
            return self.saleorders_url
        else:
            return f"{self.api_base_url}/api/{endpoint_path}"
    
    def _debug_api_config(self):
        """Debug method để kiểm tra cấu hình API"""
        print(f"""
        DEBUG API Configuration:
        ============================================
        FastAPI Endpoint Info:
        • ID: {self.fastapi_endpoint.id}
        • Name: {self.fastapi_endpoint.name}
        • App: {self.fastapi_endpoint.app}
        • Root Path: {self.fastapi_endpoint.root_path}
        • API Key: {self.fastapi_endpoint.th_api_key}
        • Auth Method: {self.fastapi_endpoint.th_auth_method}
        
        Generated URLs:
        • Base URL: {self.api_base_url}
        • SaleOrders URL: {self.saleorders_url}
        
        Test Configuration:
        • Headers: {self._get_api_headers()}
        ============================================
        """)
    
    def test_00_api_connection_check(self):
        """
        Test kiểm tra kết nối API cơ bản
        """
        self._debug_api_config()
        
        try:
            response = self.url_open(
                self._get_api_url('saleorders'),
                data='{}',
                headers=self._get_api_headers()
            )
            print(f"API Response Status: {response.status_code}")
            if hasattr(response, 'text'):
                print(f"API Response Body: {response.text[:200]}...")
        except Exception as e:
            print(f"API Connection Error: {str(e)}")
            self.fail(f"Không thể kết nối đến API: {str(e)}")

    def test_01_comprehensive_workflow_simulation(self):
        """
        Test mô phỏng toàn bộ quy trình từ website OME đến APM
        
        Quy trình hoàn chỉnh:
        1. Khách hàng truy cập website OME
        2. Chọn sản phẩm VMC
        3. Điền thông tin và xác nhận
        4. Tạo đơn hàng qua API
        5. Background task tạo cơ hội APM
        6. Xác minh dữ liệu trong hệ thống Sambala
        """
        # Kiểm tra products tồn tại
        self.assertTrue(self.vmc_variant.exists(), "VMC product variant should exist")
        
        print(f"""
        Pre-test Validation:
        • VMC Product ID: {self.vmc_variant.id} - {self.vmc_variant.name}
        """)
        # Mô phỏng khách hàng chọn sản phẩm trên website
        customer_info = {
            "name": "Workflow Test",
            "phone": "0321456987",
            "email": "workflowtest@ome.com"
        }
        
        selected_product = self.test_product_vmc
        quantity = 2
        
        # Kiểm tra và đảm bảo products tồn tại trước khi sử dụng
        if not self.vmc_variant.exists():
            self.test_product_vmc._create_variant_ids()
            self.vmc_variant = self.test_product_vmc.product_variant_ids[0]
            
        # Validate products existence
        self.assertTrue(self.vmc_variant.exists(), f"VMC variant should exist. Current ID: {self.vmc_variant.id}")
        
        # Tạo dữ liệu order lines theo cấu trúc API mới
        order_lines_data = [
            {
                "product_id": self.vmc_variant.id,  
                "product_uom_qty": quantity,
                "discount": 5.0, 
                "price_unit": self.vmc_variant.list_price,
                "is_reward_line": False,
                "reward_id_sam": 0
            }
        ]
        
        # Tính tổng tiền cho order (tính từ order lines)
        total_amount = sum(
            line["price_unit"] * line["product_uom_qty"] * (1 - line["discount"]/100) 
            for line in order_lines_data
        )
        
        # Cập nhật thông tin đầy đủ theo cấu trúc API mới
        order_payload = {
            "name": f"OME-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "partner_id": 0, 
            "th_status": "draft",
            "ecm_type": "ome", 
            "th_order_ecm_id": 99999,
            "amount_total": total_amount,
            "th_utm_source": "website_ome_campaign",
            "state": "draft",
            "date_order": datetime.now().strftime('%Y-%m-%d'),  
            "order_lines": order_lines_data,
            "th_sale_order": "",  
            "partner_info": customer_info,
        }
        
        # Gọi API tạo đơn hàng
        start_time = time.time()
        response = self.url_open(
            self._get_api_url('saleorders'),
            data=json.dumps(order_payload),
            headers=self._get_api_headers()
        )
        api_response_time = time.time() - start_time
        
        #Kiểm tra kết quả API
        self.assertEqual(response.status_code, 200, f"API call should succeed. Response: {response.text}")
        
        try:
            response_data = response.json()
        except ValueError as e:
            self.fail(f"API không trả về JSON hợp lệ: {response.text}")
        
        if response_data.get('status_code') != 200:
            print(f"""
            API Error Details:
            • Status Code: {response_data.get('status_code')}
            • Message: {response_data.get('message')}
            • Order Payload: {json.dumps(order_payload, indent=2)}
            • Product VMC exists: {self.vmc_variant.exists()}
            • Product VMC ID: {self.vmc_variant.id}
            """)
            
        self.assertEqual(response_data['status_code'], 200, f"Business logic should succeed. Error: {response_data.get('message', 'Unknown error')}")
        
        created_order = self.env['sale.order'].search([
            ('th_order_ecm_id', '=', 99999)
        ], limit=1, order='create_date desc')
        
        self.assertTrue(created_order, "Order should be created in database")
        
        
        self.assertEqual(created_order.partner_id.name, customer_info['name'])
        self.assertEqual(created_order.partner_id.phone, customer_info['phone'])
        self.assertEqual(created_order.partner_id.email, customer_info['email'])
        self.assertEqual(len(created_order.order_line), 1, "Should have one order lines")
        
        # Kiểm tra order line VMC
        vmc_line = created_order.order_line.filtered(lambda l: l.product_id == self.vmc_variant)
        self.assertTrue(vmc_line, "Should have VMC product line")
        self.assertEqual(vmc_line.product_uom_qty, 2)
        self.assertEqual(vmc_line.discount, 5.0)
        self.assertTrue(vmc_line.name, "Order line should have product name")  # Kiểm tra name không null
        # Name sẽ được tự động điền từ product khi có product_id
        
        # Kiểm tra khách hàng được gán module APM
        partner = created_order.partner_id
        self.assertIn(self.apm_module, partner.th_module_ids, "Customer should have APM module assigned")
        
        # Tạo mock FastAPI instance với env
        class MockFastAPI:
            def __init__(self, env):
                self.env = env
        
        mock_fastapi = MockFastAPI(self.env)
        product_ids = [(6, 0, [self.vmc_variant.id])]
        
        partner = self.env['res.partner'].search([('phone', '=', '0321456987')], limit=1)
        self.assertTrue(partner, "Partner should exist for APM creation")  
        # Gọi hàm create_lead_account_move như static method
        result = SaleOrder.create_lead_account_move(
            created_order, 
            partner, 
            product_ids, 
            mock_fastapi
        )
        #kiểm tra tạo apm lead
        apm_lead = self.env['th.apm'].search([('id', '=', result.get('lead_id'))], limit=1)
        self.assertTrue(apm_lead, "APM lead should be created")
        self.assertEqual(apm_lead.th_partner_id, created_order.partner_id, "APM lead partner should match")
        self.assertEqual(apm_lead.th_product_ids.ids, [self.vmc_variant.id], "APM lead product should match")
        self.assertEqual(apm_lead.th_origin_id, self.vmc_variant.th_origin_id, "APM lead origin should be 'ome'")
        
    @classmethod
    def tearDownClass(cls):
        """Dọn dẹp sau mỗi test case"""
        super().tearDownClass()
        
        # Chỉ xóa dữ liệu được tạo trong test, không xóa test products cơ bản
        try:
            # Tìm partners test được tạo qua API và test trực tiếp
            test_partners = cls.env['res.partner'].search([
                ('phone', '=', '0321456987')
            ])
            
            if test_partners:
                # Tìm và xóa APM leads liên quan trước
                test_apm_leads = cls.env['th.apm'].search([
                    ('th_partner_id', 'in', test_partners.ids)
                ])
                if test_apm_leads:
                    test_apm_leads.unlink()
                    
                # Tìm và xóa sale orders
                test_orders = cls.env['sale.order'].search([
                    ('partner_id', 'in', test_partners.ids) 
                ])
                
                if test_orders:
                    test_orders.unlink()
                    
                test_partners.unlink()
            
            # Cleanup test pricelist nếu có
            test_pricelist = cls.env['product.pricelist'].search([('name', '=', 'Test Pricelist')])
            if test_pricelist:
                test_pricelist.unlink()
                
        except Exception as e:
            _logger.error(f"Lỗi khi cleanup test data: {str(e)}")
