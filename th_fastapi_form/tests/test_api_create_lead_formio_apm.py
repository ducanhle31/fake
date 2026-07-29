# -*- coding: utf-8 -*-
"""
Test case cho API tạo cơ hội APM từ form formio
Author: AUM Company  
Date: 2025-09-29
"""
import json
import time
import base64
import hashlib
import requests
from datetime import datetime, timedelta
from cryptography.fernet import Fernet
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import ValidationError

# python odoo-bin -c odoo.conf -d <db_name> --test-tags=apm_formio_create_lead --stop-after-init

@tagged('apm_test_all','apm_formio_create_lead')
class TestAPICreateLeadFormioAPM(TransactionCase):
    """
    Test case cho chức năng tạo cơ hội APM từ form formio thông qua API
    
    Quy trình test:
    1. Chuẩn bị dữ liệu test
    2. Điền các thông tin form (Tên, Số điện thoại, Email)
    3. Gọi API /api/formio/apmleads bằng requests.post
    4. Kiểm tra cơ hội APM được tạo thành công
    5. Kiểm tra dữ liệu trong hệ thống Sambala
    """

    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
        super().setUpClass()
        
        # Tìm FastAPI endpoint cho test
        cls.fastapi_endpoint = cls.env['fastapi.endpoint'].search([
            ('app', '=', 'form')
        ], limit=1)
        
        if not cls.fastapi_endpoint:
            raise ValueError("Không tìm thấy FastAPI endpoint với app='form'. Vui lòng tạo endpoint trước khi chạy test.")
        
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
        cls.formio_apmleads_url = f"{cls.api_base_url}/api/apmleads"
        
    @classmethod
    def _setup_test_data(cls):
        """Thiết lập dữ liệu test cần thiết"""
        
        # Tạo hoặc lấy module APM reference
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module', raise_if_not_found=False)
        if not cls.apm_module:
            cls.apm_module = cls.env['th.module'].create({
                'name': 'APM Module',
                'code': 'apm'
            })
            
        # Tạo hoặc lấy channel unknown reference
        cls.channel_unknown = cls.env.ref('th_setup_parameters.th_channel_unknown', raise_if_not_found=False)
        if not cls.channel_unknown:
            cls.channel_unknown = cls.env['th.info.channel'].create({
                'name': 'Channel Unknown',
                'code': 'unknown'
            })
            
        # Tạo hoặc lấy campaign formio reference
        cls.campaign_lead_formio = cls.env.ref('th_apm.campaign_lead_formio', raise_if_not_found=False)
        if not cls.campaign_lead_formio:
            cls.campaign_lead_formio = cls.env['th.apm.campaign'].create({
                'name': 'Campaign Lead Formio',
                'code': 'lead_formio'
            })
            
        # Tạo hoặc lấy status category no process
        cls.no_process_category = cls.env.ref('th_apm.th_no_process_category', raise_if_not_found=False)
        if not cls.no_process_category:
            cls.no_process_category = cls.env['th.status.category'].create({
                'name': 'Chưa xử lý',
                'code': 'no_process'
            })
            
        # Tạo ownership unit test
        cls.test_ownership = cls.env['th.ownership.unit'].search([('th_code', '=', 'AUM')], limit=1)
        if not cls.test_ownership:
            cls.test_ownership = cls.env['th.ownership.unit'].create({
                'name': 'AUM Test Ownership',
                'th_code': 'AUM'
            })

        # Tạo origin test
        cls.test_origin = cls.env['th.origin'].search([('name', '=', 'VMC')], limit=1)
        if not cls.test_origin:
            cls.test_origin = cls.env['th.origin'].create({
                'name': 'VMC',
                'th_code': 'VMC'
            })
        
        # Tạo partner referred test
        cls.test_partner_referred = cls.env['res.partner'].create({
            'name': 'Test Partner Referred',
            'th_affiliate_code': 'TEST_AFF_001'
        })
        
        # Tạo dividing ring test
        if not cls.env['th.apm.dividing.ring'].search([('name', '=', 'Test Dividing Ring')], limit=1):
            cls.test_dividing_ring = cls.env['th.apm.dividing.ring'].create({
                'name': 'Test Dividing Ring',
                'th_origin_id': cls.test_origin.id,
                'th_is_opportunity_dividing': True,
            })
        else:
            cls.test_dividing_ring = cls.env['th.apm.dividing.ring'].search([('name', '=', 'Test Dividing Ring')], limit=1)
        
        # Tạo formio builder field aff default test
        if not cls.env['th.formio.builder.field.aff.default'].search([('th_uuid', '=', "0b1c7e78-79b8-463d-a8d9-a444a868s331")], limit=1):
            cls.test_formio_builder = cls.env['th.formio.builder.field.aff.default'].create({
                'th_uuid': "0b1c7e78-79b8-463d-a8d9-a444a868s331",
                'th_module': "apm",
                'th_ownership_unit_id': cls.test_ownership.id,
                'th_apm_dividing_ring_id': cls.test_dividing_ring.id
            })
        else:
            cls.test_formio_builder = cls.env['th.formio.builder.field.aff.default'].search([('th_uuid', '=', "0b1c7e78-79b8-463d-a8d9-a444a868s331")], limit=1)
        # Commit để API có thể thấy dữ liệu test setup
        cls.env.cr.commit()

    def _get_api_headers(self):
        """Lấy headers cho API request"""
        return {
            'Content-Type': 'application/json',
            'api-key': self.fastapi_endpoint.th_api_key,
        }
    
    def _encrypt_data(self, data):
        """Mã hóa dữ liệu giống như trong frontend"""
        key = '610f25e22dbccb07171886c016103a86'
        key_bytes = bytes.fromhex(key)
        key_32 = hashlib.sha256(key_bytes).digest()
        fernet_key = base64.urlsafe_b64encode(key_32)
        cipher = Fernet(fernet_key)
        return cipher.encrypt(data.encode()).decode()
    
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
        • Formio APM Leads URL: {self.formio_apmleads_url}
        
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
            response = requests.post(
                self.formio_apmleads_url,
                json={},  # Gửi empty JSON payload
                headers=self._get_api_headers(),
                timeout=30
            )
            print(f"API Response Status: {response.status_code}")
            if hasattr(response, 'text'):
                print(f"API Response Body: {response.text[:200]}...")
        except Exception as e:
            print(f"API Connection Error: {str(e)}")
            print("Cảnh báo: Không thể kết nối đến API. Kiểm tra FastAPI service đã chạy chưa.")

    def test_01_create_lead_new_customer_basic(self):
        """
        Mô phỏng:
        1. Khách hàng truy cập trang web có nhúng form
        2. Điền thông tin cơ bản: tên, SĐT, email
        3. Submit form qua API
        4. Kiểm tra cơ hội được tạo thành công
        5. Xác minh dữ liệu trong hệ thống Sambala
        """
        # Kiểm tra dữ liệu test setup trước khi bắt đầu
        self.assertTrue(self.test_formio_builder.exists(), "Formio builder config should exist")
        self.assertTrue(self.test_dividing_ring.exists(), "Dividing ring should exist")
        self.assertTrue(self.test_ownership.exists(), "Ownership unit should exist")
        
        print(f"""
        Pre-test Validation:
        • Formio Builder UUID: {self.test_formio_builder.th_uuid}
        • Dividing Ring ID: {self.test_dividing_ring.id} - {self.test_dividing_ring.name}
        • Ownership Unit: {self.test_ownership.th_code}
        """)
        
        # Dữ liệu form cơ bản
        customer_info = {
            "th_customer": "Test formio customer",
            "th_phone": "0123456789",
            "th_email": "test@formio.com"
        }
        
        # Mã hóa dữ liệu nhạy cảm
        encrypted_phone = self._encrypt_data(customer_info["th_phone"])
        encrypted_email = self._encrypt_data(customer_info["th_email"])
        
        # Chuẩn bị payload API
        form_payload = {
            "id": 12345,  
            "th_customer": customer_info["th_customer"],
            "th_phone": encrypted_phone,
            "th_email": encrypted_email,
            "th_description": "Khách hàng quan tâm sản phẩm từ website",
            "context": {
                "th_ownership_code": 'AUM',
                "th_form_id": "0b1c7e78-79b8-463d-a8d9-a444a868s331",
                "aff_apm_lead": True
            }
        }
        
        # Gọi API tạo lead bằng requests.post
        start_time = time.time()
        try:
            response = requests.post(
                self.formio_apmleads_url,
                json=form_payload,
                headers=self._get_api_headers(),
                timeout=30
            )
        except requests.exceptions.RequestException as e:
            # Skip test nếu không thể kết nối API
            self.skipTest(f"Không thể kết nối đến API: {str(e)}")
        
        api_response_time = time.time() - start_time
        
        # Kiểm tra kết quả API
        self.assertEqual(response.status_code, 200, f"API call should succeed. Response: {response.text}")
        
        try:
            response_data = response.json()
        except ValueError as e:
            self.fail(f"API không trả về JSON hợp lệ: {response.text}")
        
        # Kiểm tra business logic success trong response
        if response_data.get('status_code') and response_data.get('status_code') != 200:
            print(f"""
            API Error Details:
            • Status Code: {response_data.get('status_code')}
            • Message: {response_data.get('message')}
            • Form Payload: {json.dumps(form_payload, indent=2)}
            • Formio Builder exists: {self.test_formio_builder.exists()}
            • Dividing Ring exists: {self.test_dividing_ring.exists()}
            """)
            self.fail(f"Business logic should succeed. Error: {response_data.get('message', 'Unknown error')}")
        
        # Kiểm tra response data
        self.assertIn('apm_id', response_data, "Response should contain apm_id")
        self.assertIn('duplicate', response_data, "Response should contain duplicate flag")
        
        # Đợi API xử lý và commit
        time.sleep(3)
        
        # Tạo connection mới để đọc dữ liệu từ API
        with self.env.registry.cursor() as new_cr:
            from odoo import api
            new_env = api.Environment(new_cr, self.env.uid, self.env.context)
            
            # Tìm partner được tạo bởi API với connection mới
            created_partner = new_env['res.partner'].search([
                ('phone', '=', customer_info["th_phone"])
            ], limit=1, order='create_date desc')
            
            self.assertTrue(created_partner, f"Partner should be created in database with phone {customer_info['th_phone']}")
        
            # Kiểm tra cơ hội được tạo trong database với connection mới
            created_lead = new_env['th.apm'].search([
                ('th_partner_id', '=', created_partner.id)
            ], limit=1, order='create_date desc')
            
            self.assertTrue(created_lead, "APM lead should be created in database")
            
            print(f"""
            Debug Created Lead:
            • Lead ID: {created_lead.id}
            • Partner: {created_partner.name} (ID: {created_partner.id})
            • Phone: {created_partner.phone}
            • Email: {created_partner.email}
            • Opportunity ID: {created_lead.th_opportunity_aff_id}
            • Campaign: {created_lead.th_campaign_id.name if created_lead.th_campaign_id else 'None'}
            • API Response Time: {api_response_time:.2f}s
            """)

            # Kiểm tra thông tin khách hàng chi tiết
            partner = created_lead.th_partner_id
            self.assertEqual(partner.name, customer_info["th_customer"])
            self.assertEqual(partner.phone, customer_info["th_phone"])
            self.assertEqual(partner.email, customer_info["th_email"])
            
            # Lấy test data từ new_env để so sánh
            test_dividing_ring_new = new_env['th.apm.dividing.ring'].browse(self.test_dividing_ring.id)
            campaign_lead_formio_new = new_env['th.apm.campaign'].browse(self.campaign_lead_formio.id)
            no_process_category_new = new_env['th.status.category'].browse(self.no_process_category.id)
            channel_unknown_new = new_env['th.info.channel'].browse(self.channel_unknown.id)
            
            # Kiểm tra thông tin cơ hội chi tiết
            self.assertEqual(created_lead.th_apm_dividing_ring_id, test_dividing_ring_new)
            self.assertEqual(created_lead.th_opportunity_aff_id, form_payload["id"])
            self.assertEqual(created_lead.th_apm_phone, customer_info["th_phone"])
            self.assertEqual(created_lead.th_apm_email, customer_info["th_email"])
            self.assertEqual(created_lead.th_ownership_unit_id.th_code, 'AUM', f"Ownership unit should match. Current: {created_lead.th_ownership_unit_id.th_code if created_lead.th_ownership_unit_id else 'None'}")
            self.assertEqual(created_lead.th_campaign_id, campaign_lead_formio_new)
            self.assertEqual(created_lead.th_status_category_id, no_process_category_new)
            self.assertEqual(created_lead.th_channel_id, channel_unknown_new)
            
    @classmethod
    def tearDownClass(cls):
        """Dọn dẹp sau test"""
        print("=== tearDownClass: Cleaning up test data ===")
        try:
            # Cleanup dữ liệu được tạo qua API với connection mới
            with cls.env.registry.cursor() as cleanup_cr:
                from odoo import api
                cleanup_env = api.Environment(cleanup_cr, cls.env.uid, cls.env.context)
                
                # Tìm và xóa partners test được tạo qua API
                test_partners = cleanup_env['res.partner'].search([
                    ('phone', '=', '0123456789')
                ])
                
                if test_partners:
                    test_apm = cleanup_env['th.apm'].search([
                        ('th_partner_id', 'in', test_partners.ids) 
                    ])
                    
                    if test_apm:
                        test_apm.unlink()
                        
                    test_partners.unlink()
                    
                cleanup_cr.commit()
                print(f"Cleaned up {len(test_partners)} partners and their leads")
                
                
            # Xóa dữ liệu test tạo trong setUpClass
                if cls.test_formio_builder and cls.test_formio_builder.exists():
                    cls.test_formio_builder.unlink()
                if cls.test_dividing_ring and cls.test_dividing_ring.exists():
                    cls.test_dividing_ring.unlink()
                if cls.test_ownership and cls.test_ownership.exists():
                    cls.test_ownership.unlink()
                
        except Exception as e:
            print(f"Error during cleanup: {str(e)}")
            
        super().tearDownClass()
        
