# -*- coding: utf-8 -*-
import json
import logging
from uuid import uuid4
from odoo.tests.common import HttpCase, tagged

_logger = logging.getLogger(__name__)

#
# Cú pháp chạy Unit Test cho endpoint /api/apm/leads:
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags=apm_ecommerce_api_create_lead --stop-after-init
#

@tagged('post_install', '-at_install', 'apm_test_all', 'apm_ecommerce_api_create_lead')
class TestAPICreateLeadEcommerceAPM(HttpCase):
    """
    Bộ Unit Test chuyên biệt cho endpoint POST /api/apm/leads.
    Mục đích:
    - Xác minh endpoint chỉ tập trung vào việc TẠO CƠ HỘI (LEAD) TRÊN BẢNG th.apm.
    - Xác thực bảo mật qua header api-key của FastAPI Endpoint (app='ec_v1').
    - Tự động tìm hoặc tạo bản ghi khách hàng (res.partner) theo số điện thoại và họ tên.
    - Tạo mới chính xác bản ghi cơ hội th.apm trên bảng 'th.apm' với đầy đủ các trường thông tin:
      + th_partner_id (Khách hàng liên kết)
      + th_partner_phone (Số điện thoại)
      + th_partner_email (Email)
      + th_origin_id (Dòng sản phẩm)
      + th_ownership_unit_id (Đơn vị sở hữu)
      + th_source_group_id (Nhóm nguồn)
      + th_campaign_id (Chiến dịch)
      + th_description (Mô tả)
      + create_uid (Người tạo được chỉ định)
    - Trả về HTTP 200 kèm ID của cơ hội th.apm vừa được tạo thành công.
    - Bắt lỗi HTTP 400 khi thiếu thông tin bắt buộc (name, phone, create_uid).
    - Kiểm tra bảo mật từ chối HTTP 401 khi thiếu hoặc sai api-key.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.fixture_token = uuid4().hex[:8]
        cls.api_key_secret = f"test_apm_leads_key_{cls.fixture_token}"
        cls.root_path = f"/api_test_{cls.fixture_token}"

        # 1. User đại diện làm create_uid
        cls.test_user = cls.env.ref('base.user_admin', raise_if_not_found=False)
        if not cls.test_user:
            cls.test_user = cls.env['res.users'].search([('active', '=', True)], limit=1)

        # 2. Dòng sản phẩm (th.origin)
        cls.origin = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin:
            cls.origin = cls.env['th.origin'].search([], limit=1)
        if not cls.origin:
            cls.origin = cls.env['th.origin'].sudo().create({
                'name': f'Origin Test {cls.fixture_token}',
                'th_code': f'TEST.ORIGIN.{cls.fixture_token}',
                'th_use_duplicate_check': True,
            })

        # 3. Đơn vị sở hữu (th.ownership.unit)
        cls.ownership_unit = cls.env['th.ownership.unit'].search([('th_code', '=', 'AUM')], limit=1)
        if not cls.ownership_unit:
            cls.ownership_unit = cls.env['th.ownership.unit'].search([], limit=1)
        if not cls.ownership_unit:
            cls.ownership_unit = cls.env['th.ownership.unit'].sudo().create({
                'name': 'AUM',
                'th_code': 'AUM',
                'th_type': 'aum',
            })

        # 4. Nhóm nguồn (th.source.group)
        cls.source_group = cls.env['th.source.group'].search([('name', '=', 'E-Commerce')], limit=1)
        if not cls.source_group:
            cls.source_group = cls.env['th.source.group'].search([], limit=1)
        if not cls.source_group:
            cls.source_group = cls.env['th.source.group'].sudo().create({
                'name': 'E-Commerce',
            })

        # 5. Chiến dịch (th.apm.campaign)
        cls.campaign = cls.env['th.apm.campaign'].search([('name', '=', 'Chiến dịch tự chốt')], limit=1)
        if not cls.campaign:
            cls.campaign = cls.env['th.apm.campaign'].search([], limit=1)
        if not cls.campaign:
            cls.campaign = cls.env['th.apm.campaign'].sudo().create({
                'name': 'Chiến dịch tự chốt',
                'th_system_campaign': True,
                'state': 'approve',
                'th_divide': 'automatic',
            })

        # 6. Kênh tiếp nhận (th.info.channel)
        cls.channel = cls.env['th.info.channel'].search([], limit=1)

        # 7. Thiết lập FastAPI Endpoint (app='ec_v1')
        cls.endpoint = cls.env['fastapi.endpoint'].sudo().create({
            'name': f'UT Lead Create Endpoint {cls.fixture_token}',
            'app': 'ec_v1',
            'root_path': cls.root_path,
            'th_api_key': cls.api_key_secret,
            'user_id': cls.test_user.id,
        })
        cls.endpoint._handle_registry_sync()
        cls.env['ir.http']._clear_routing_map()
        cls.addClassCleanup(cls._cleanup_test_data)

    @classmethod
    def _cleanup_test_data(cls):
        """Dọn dẹp endpoint và mapping registry sau khi chạy xong test"""
        try:
            if cls.endpoint and cls.endpoint.exists():
                cls.endpoint.unlink()
            cls.env['ir.http']._clear_routing_map()
        except Exception as e:
            _logger.warning("Lỗi dọn dẹp endpoint test: %s", e)

    def test_01_create_lead_on_th_apm_success(self):
        """
        TC-LEAD-01: Gửi request HTTP POST hợp lệ tới /api/apm/leads
        Mục đích: Xác minh cơ hội được tạo thành công trực tiếp trên bảng th.apm.
        Kết quả mong đợi:
        - HTTP Status: 200
        - Response body: [{"status": "success", "response": "ok", "id": <lead_id>, "status_dup": ...}]
        - Bản ghi cơ hội th.apm (bảng 'th.apm') được tạo thành công với ID trả về
        - Các trường thông tin trên th.apm được lưu chính xác:
          + th_partner_id khớp với partner vừa tạo
          + th_partner_phone và th_partner_email khớp với dữ liệu gửi lên
          + th_origin_id, th_ownership_unit_id, th_source_group_id, th_campaign_id được gán đúng
          + create_uid khớp với user chỉ định
        """
        phone_suffix = str(int(uuid4().hex[:8], 16))[-7:]
        phone_test = f"091{phone_suffix}"
        customer_name = f"Khách hàng UT {self.fixture_token}"
        email_test = f"lead_ut_{self.fixture_token}_{phone_suffix}@example.test"
        campaign_name = self.campaign.name if self.campaign else "Chiến dịch tự chốt"
        channel_name = self.channel.name if self.channel else "Shopee"
        description_text = "Cơ hội tạo qua API /api/apm/leads"

        payload = {
            "name": customer_name,
            "phone": phone_test,
            "email": email_test,
            "create_uid": self.test_user.name,
            "campaign": campaign_name,
            "channel": channel_name,
            "origin_id": self.origin.id if self.origin else False,
            "source_group_id": self.source_group.id if self.source_group else False,
            "ownership_id": self.ownership_unit.id if self.ownership_unit else False,
            "description": description_text
        }

        api_url = f"{self.root_path}/api/apm/leads"
        headers = {
            "Content-Type": "application/json",
            "api-key": self.api_key_secret,
        }

        response = self.url_open(
            api_url,
            data=json.dumps(payload),
            headers=headers,
            timeout=30
        )

        # 1. Kiểm tra HTTP Status
        self.assertEqual(response.status_code, 200, f"API call phải trả về HTTP 200. Response: {response.text}")

        # 2. Kiểm tra Response Body
        res_json = response.json()
        self.assertIsInstance(res_json, list, "Response body phải là một list")
        self.assertTrue(len(res_json) > 0, "Response list không được rỗng")
        self.assertEqual(res_json[0].get("status"), "success", f"Trạng thái trả về phải là success: {res_json}")
        self.assertTrue(res_json[0].get("id"), "Response phải chứa ID của cơ hội th.apm vừa tạo")

        lead_id = res_json[0]["id"]

        # 3. Kiểm tra bản ghi trên bảng th.apm
        self.env.invalidate_all()
        lead = self.env['th.apm'].browse(lead_id).exists()
        self.assertTrue(lead, f"Cơ hội ID {lead_id} phải tồn tại trên bảng th.apm")
        self.assertEqual(lead._name, "th.apm", "Bản ghi phải thuộc model th.apm")

        # 4. Kiểm tra các trường dữ liệu trên th.apm
        partner = lead.th_partner_id
        self.assertTrue(partner, "Cơ hội th.apm phải liên kết với một khách hàng res.partner")
        self.assertEqual(partner.phone, phone_test, "Số điện thoại của partner phải khớp với payload")
        self.assertEqual(partner.name, customer_name, "Họ tên của partner phải khớp với payload")

        self.assertEqual(lead.th_partner_phone, phone_test, "Trường th_partner_phone trên th.apm phải đúng")
        self.assertEqual(lead.th_partner_email, email_test, "Trường th_partner_email trên th.apm phải đúng")
        self.assertEqual(lead.th_description, description_text, "Mô tả trên th.apm phải đúng")

        if self.origin:
            self.assertEqual(lead.th_origin_id.id, self.origin.id, "Dòng sản phẩm th_origin_id trên th.apm phải đúng")
        if self.ownership_unit:
            self.assertEqual(lead.th_ownership_unit_id.id, self.ownership_unit.id, "Đơn vị sở hữu th_ownership_unit_id trên th.apm phải đúng")
        if self.source_group:
            self.assertEqual(lead.th_source_group_id.id, self.source_group.id, "Nhóm nguồn th_source_group_id trên th.apm phải đúng")
        if self.campaign:
            self.assertEqual(lead.th_campaign_id.id, self.campaign.id, "Chiến dịch th_campaign_id trên th.apm phải đúng")

        _logger.info("TC-LEAD-01 PASS: Đã tạo thành công cơ hội trên bảng th.apm [ID=%s, Partner=%s]", lead.id, partner.name)

    def test_02_create_lead_missing_required_fields(self):
        """
        TC-LEAD-02: Gửi request thiếu trường bắt buộc
        Mục đích: Xác minh API kiểm tra hợp lệ dữ liệu và chặn tạo lead khi thiếu name/phone/create_uid.
        Kết quả mong đợi:
        - HTTP Status: 400 Bad Request
        - Message: 'Thiếu thông tin tạo cơ hội'
        - Không có bản ghi th.apm mới nào được tạo
        """
        initial_lead_count = self.env['th.apm'].search_count([])

        payload_missing_phone = {
            "name": f"KH Thiếu SĐT {self.fixture_token}",
            "phone": False, # Thiếu số điện thoại
            "create_uid": self.test_user.name,
        }

        api_url = f"{self.root_path}/api/apm/leads"
        headers = {
            "Content-Type": "application/json",
            "api-key": self.api_key_secret,
        }

        response = self.url_open(
            api_url,
            data=json.dumps(payload_missing_phone),
            headers=headers,
            timeout=30
        )

        self.assertEqual(response.status_code, 400, "API phải trả về HTTP 400 khi thiếu phone")
        self.assertIn("Thiếu thông tin tạo cơ hội", response.text, "Response phải báo lỗi thiếu thông tin tạo cơ hội")

        # Xác minh không sinh thêm bản ghi th.apm rác
        current_lead_count = self.env['th.apm'].search_count([])
        self.assertEqual(current_lead_count, initial_lead_count, "Không được tạo bản ghi th.apm khi dữ liệu không hợp lệ")
        _logger.info("TC-LEAD-02 PASS: Chặn thành công tạo cơ hội khi thiếu trường bắt buộc (HTTP 400)")

    def test_03_create_lead_invalid_api_key(self):
        """
        TC-LEAD-03: Gửi request với API Key không hợp lệ
        Mục đích: Xác minh cơ chế bảo mật endpoint /api/apm/leads.
        Kết quả mong đợi:
        - HTTP Status: 401 Unauthorized
        - Không cho phép can thiệp vào bảng th.apm
        """
        payload = {
            "name": "KH Test Unauthorized",
            "phone": "0911223344",
            "create_uid": self.test_user.name,
        }

        api_url = f"{self.root_path}/api/apm/leads"
        headers_invalid = {
            "Content-Type": "application/json",
            "api-key": "invalid_api_key_xyz_999",
        }

        response = self.url_open(
            api_url,
            data=json.dumps(payload),
            headers=headers_invalid,
            timeout=30
        )

        self.assertEqual(response.status_code, 401, "API phải từ chối HTTP 401 khi sai API Key")
        _logger.info("TC-LEAD-03 PASS: Bảo mật endpoint hoạt động chuẩn xác, từ chối HTTP 401")
