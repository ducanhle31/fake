# -*- coding: utf-8 -*-
#
# Cách chạy:
# python odoo-bin -c <odoo.conf> -d <database> --test-enable \
#     --test-tags=apm_embedded_form_create_api --stop-after-init
#
import json
import sys
from time import perf_counter
from urllib.parse import urlparse
from uuid import uuid4

import requests

from odoo.tests import tagged
from odoo.tests.common import HttpCase


_ORIGINAL_SESSION_REQUEST = requests.sessions.Session.request

_FORM_CREATE_SUMMARY = {
    "products": [],
    "total_tests": 0,
    "passed_tests": 0,
    "total_calls": 0,
    "started_calls": 0,
    "passed_calls": 0,
    "failed_calls": 0,
    "blocked_sync_attempts": 0,
    "external_http_attempts": 0,
    "sync_mappings": 0,
    "sync_queues": 0,
    "isolation_audits": 0,
}


def _safe_print(message, *args):
    """In kết quả an toàn trên console Windows có bảng mã giới hạn."""
    output = message % args
    encoding = sys.stdout.encoding or "utf-8"
    print(output.encode(encoding, errors="backslashreplace").decode(encoding))


class EmbeddedFormLeadCreateApiMixin:
    """
    TC04 - Kiểm tra tạo cơ hội APM từ form nhúng thành công.

    Mixin được dùng chung cho OME và VSTEP. Mỗi testcase chỉ gọi API một lần
    và kiểm tra dữ liệu tạo cơ hội; không cấu hình hoặc kiểm tra vòng chia.

    Phạm vi kiểm thử:
    - Gọi thật POST /api/apmleads qua HTTP localhost.
    - Endpoint tự tạo partner mới từ payload của form nhúng.
    - Lead lưu đúng partner, campaign Form.io, dòng sản phẩm, ownership,
      trạng thái ban đầu và kênh mặc định.
    - Không gọi bên thứ ba, không tạo mapping hoặc queue chờ đồng bộ B2B.
    """

    ORIGIN_XMLID = None
    PRODUCT_CODE = None
    PRODUCT_DIGIT = None

    FIXTURE_CONTEXT = {
        "th_sync": True,
        "tracking_disable": True,
        "mail_create_nosubscribe": True,
        "mail_notify_force_send": False,
        "no_reset_password": True,
    }

    @classmethod
    def _create_fixture(cls, model_name, values):
        """Tạo dữ liệu giả và vô hiệu hóa side effect trong lúc dựng fixture."""
        return (
            cls.env[model_name]
            .sudo()
            .with_context(**cls.FIXTURE_CONTEXT)
            .create(values)
        )

    @classmethod
    def setUpClass(cls):
        """Tạo form/endpoint giả và thiết lập các hàng rào cô lập."""
        super().setUpClass()

        cls.fixture_token = uuid4().hex
        cls.fixture_phone_suffix = str(
            int(cls.fixture_token[:12], 16)
        ).zfill(15)[-6:]
        cls.fixture_number = int(cls.fixture_token[:12], 16) % 90_000_000
        cls.external_http_attempts = []
        cls.blocked_sync_attempts = []

        # Chỉ cho phép request tới đúng Odoo test server của HttpCase.
        allowed_origin = urlparse(cls.base_url())
        allowed_target = (
            allowed_origin.scheme,
            allowed_origin.hostname,
            allowed_origin.port or 80,
        )

        def localhost_only_request(session, method, url, *args, **kwargs):
            target_url = urlparse(str(url))
            target = (
                target_url.scheme,
                target_url.hostname,
                target_url.port
                or (443 if target_url.scheme == "https" else 80),
            )
            if target != allowed_target:
                attempt = "%s %s" % (str(method).upper(), url)
                cls.external_http_attempts.append(attempt)
                raise AssertionError(
                    "External HTTP request is forbidden: %s" % attempt
                )
            return _ORIGINAL_SESSION_REQUEST(
                session, method, url, *args, **kwargs
            )

        cls.classPatch(
            requests.sessions.Session,
            "request",
            localhost_only_request,
        )

        # Nếu database có module đồng bộ, chặn ngay hai điểm vào có thể tạo
        # th.mapping.id/th.clipboard. classPatch tự khôi phục sau class test.
        def blocked_sync_trigger(model_name):
            def block_sync(recordset, records, action, th_type_sync=None):
                cls.blocked_sync_attempts.append(
                    {
                        "model": model_name,
                        "record_ids": records.ids,
                        "action": action,
                        "sync_type": th_type_sync,
                    }
                )
                return None

            return block_sync

        for model_name, method_name in (
            ("res.partner", "th_trigger_update_contact"),
            ("th.apm", "th_trigger_apm_lead"),
        ):
            model_class = type(cls.env[model_name])
            if hasattr(model_class, method_name):
                cls.classPatch(
                    model_class,
                    method_name,
                    blocked_sync_trigger(model_name),
                )

        fastapi_form_module = cls.env["ir.module.module"].search(
            [("name", "=", "th_fastapi_form")],
            limit=1,
        )
        if fastapi_form_module.state != "installed":
            raise AssertionError(
                "Test yêu cầu module th_fastapi_form đã được cài đặt"
            )

        # Các bản ghi nền chỉ được đọc, không chỉnh sửa.
        cls.apm_module = cls.env.ref("th_setup_parameters.th_apm_module")
        cls.origin = cls.env.ref(
            cls.ORIGIN_XMLID,
            raise_if_not_found=False,
        )
        cls.campaign = cls.env.ref("th_apm.campaign_lead_formio")
        cls.no_process_category = cls.env.ref(
            "th_apm.th_no_process_category"
        )
        cls.no_process_detail = cls.env.ref("th_apm.th_no_process_detail")
        cls.unknown_channel = cls.env.ref(
            "th_setup_parameters.th_channel_unknown"
        )
        if not cls.origin or not cls.origin.th_code:
            raise AssertionError(
                "Thiếu origin hợp lệ cho %s" % cls.PRODUCT_CODE
            )

        # Ownership là fixture nội bộ; side effect đồng bộ ra dịch vụ bên ngoài
        # không thuộc phạm vi testcase và không được rời khỏi Odoo test server.
        ownership_model_class = type(cls.env["th.ownership.unit"])
        if not hasattr(ownership_model_class, "create_ownership_unit"):
            raise AssertionError(
                "Missing th.ownership.unit.create_ownership_unit"
            )

        def skip_ownership_unit_sync(recordset, data):
            return None

        cls.classPatch(
            ownership_model_class,
            "create_ownership_unit",
            skip_ownership_unit_sync,
        )

        cls.ownership_unit = cls._create_fixture(
            "th.ownership.unit",
            {
                "name": "AUM - UT %s %s"
                % (cls.PRODUCT_CODE, cls.fixture_token[:8]),
                "th_code": "UT_FORM_%s_%s"
                % (
                    cls.PRODUCT_CODE,
                    cls.fixture_token[:12].upper(),
                ),
                "th_type": "aum",
                "th_is_sync": False,
            },
        )

        # Form fixture không có vòng chia vì TC04 chỉ kiểm tra tạo cơ hội.
        cls.form_builder = cls._create_fixture(
            "th.formio.builder.field.aff.default",
            {
                "th_uuid": "ut-form-create-%s-%s"
                % (cls.PRODUCT_CODE.lower(), cls.fixture_token),
                "th_module": "apm",
                "th_origin_id": cls.origin.id,
                "th_ownership_unit_id": cls.ownership_unit.id,
            },
        )
        if cls.form_builder.th_apm_dividing_ring_id:
            raise AssertionError(
                "TC04 tạo cơ hội không được cấu hình vòng chia"
            )

        # Endpoint form động dùng root path/API key duy nhất cho lần chạy test.
        cls.fastapi_endpoint = cls._create_fixture(
            "fastapi.endpoint",
            {
                "name": "UT Embedded Form Create API %s %s"
                % (cls.PRODUCT_CODE, cls.fixture_token[:8]),
                "root_path": "/ut-form-create-%s-%s"
                % (cls.PRODUCT_CODE.lower(), cls.fixture_token),
                "app": "form",
                "user_id": cls.env.ref("base.user_admin").id,
                "th_auth_method": "api_key",
                "th_api_key": "ut-form-create-%s-%s"
                % (cls.PRODUCT_CODE.lower(), cls.fixture_token),
            },
        )
        cls.fastapi_endpoint._handle_registry_sync()
        cls.env["ir.http"]._clear_routing_map()
        cls.addClassCleanup(cls._cleanup_fastapi_endpoint)

    @classmethod
    def _cleanup_fastapi_endpoint(cls):
        """Gỡ endpoint động khỏi registry sau khi test."""
        cls.fastapi_endpoint._unregister_controllers()
        cls.env["ir.http"]._clear_routing_map()

    def setUp(self):
        """Khởi tạo bộ đếm và danh sách artifact của từng testcase."""
        super().setUp()
        self.test_started = False
        self.test_passed = False
        self.test_failed = False
        self.partner_ids = []
        self.lead_ids = []
        self.sync_mapping_count = 0
        self.sync_queue_count = 0
        self.isolation_audited = False
        self.addCleanup(self._collect_and_print_summary)

    def _collect_and_print_summary(self):
        """Gộp kết quả OME/VSTEP và in tổng kết sau lượt VSTEP."""
        _FORM_CREATE_SUMMARY["products"].append(self.PRODUCT_CODE)
        _FORM_CREATE_SUMMARY["total_tests"] += 1
        _FORM_CREATE_SUMMARY["passed_tests"] += int(self.test_passed)
        _FORM_CREATE_SUMMARY["total_calls"] += 1
        _FORM_CREATE_SUMMARY["started_calls"] += int(self.test_started)
        _FORM_CREATE_SUMMARY["passed_calls"] += int(self.test_passed)
        _FORM_CREATE_SUMMARY["failed_calls"] += int(self.test_failed)
        _FORM_CREATE_SUMMARY["blocked_sync_attempts"] += len(
            self.blocked_sync_attempts
        )
        _FORM_CREATE_SUMMARY["external_http_attempts"] += len(
            self.external_http_attempts
        )
        _FORM_CREATE_SUMMARY["sync_mappings"] += self.sync_mapping_count
        _FORM_CREATE_SUMMARY["sync_queues"] += self.sync_queue_count
        _FORM_CREATE_SUMMARY["isolation_audits"] += int(
            self.isolation_audited
        )

        if self.PRODUCT_CODE != "VSTEP":
            return

        _safe_print(
            "\n"
            "============================================================\n"
            "APM EMBEDDED FORM CREATE API SUMMARY - %s\n"
            "Tests     : %s total | %s passed | %s failed\n"
            "API calls : %s planned | %s started | %s passed | "
            "%s failed | %s not run\n"
            "Isolation : %s sync attempts blocked | %s external HTTP\n"
            "Artifacts : %s sync mappings | %s sync queues | "
            "%s/%s audits\n"
            "============================================================",
            ", ".join(_FORM_CREATE_SUMMARY["products"]),
            _FORM_CREATE_SUMMARY["total_tests"],
            _FORM_CREATE_SUMMARY["passed_tests"],
            _FORM_CREATE_SUMMARY["total_tests"]
            - _FORM_CREATE_SUMMARY["passed_tests"],
            _FORM_CREATE_SUMMARY["total_calls"],
            _FORM_CREATE_SUMMARY["started_calls"],
            _FORM_CREATE_SUMMARY["passed_calls"],
            _FORM_CREATE_SUMMARY["failed_calls"],
            _FORM_CREATE_SUMMARY["total_calls"]
            - _FORM_CREATE_SUMMARY["started_calls"],
            _FORM_CREATE_SUMMARY["blocked_sync_attempts"],
            _FORM_CREATE_SUMMARY["external_http_attempts"],
            _FORM_CREATE_SUMMARY["sync_mappings"],
            _FORM_CREATE_SUMMARY["sync_queues"],
            _FORM_CREATE_SUMMARY["isolation_audits"],
            _FORM_CREATE_SUMMARY["total_tests"],
        )

    def _find_sync_artifacts(self):
        """Tìm mapping/queue B2B chỉ thuộc partner và lead vừa tạo."""
        target_domain = [
            ("th_system", "=", "b2b"),
            "|",
            "&",
            ("th_model_name", "=", "res.partner"),
            ("th_internal_id", "in", self.partner_ids),
            "&",
            ("th_model_name", "=", "th.apm"),
            ("th_internal_id", "in", self.lead_ids),
        ]
        mappings = self.env["th.mapping.id"].sudo().search(target_domain)
        queues = self.env["th.clipboard"].sudo().search(target_domain)
        return mappings, queues

    def _print_failure(self, response, result, error, elapsed):
        """In lỗi mà không thực hiện thêm truy vấn ORM."""
        status_code = getattr(response, "status_code", "NO RESPONSE")
        response_text = getattr(response, "text", "") or "-"
        response_text = " ".join(response_text.split())
        if len(response_text) > 500:
            response_text = "%s..." % response_text[:500]
        apm_id = (
            result.get("apm_id", "-")
            if isinstance(result, dict)
            else "-"
        )

        _safe_print(
            "\n"
            "┌─ EMBEDDED FORM CREATE API %s ERROR\n"
            "│  HTTP       : %s POST /api/apmleads\n"
            "│  Response   : %s\n"
            "│  Lead ID    : %s\n"
            "│  Lỗi        : %s: %s\n"
            "└─ Thời gian  : %.3fs",
            self.PRODUCT_CODE,
            status_code,
            response_text,
            apm_id,
            type(error).__name__,
            str(error),
            elapsed,
        )

    def test_01_create_lead_from_embedded_form_success(self):
        """
        Gửi một form hợp lệ và kiểm tra đầy đủ dữ liệu cơ hội ban đầu.

        Test không kiểm tra vòng chia hoặc thứ tự người chăm sóc; nội dung đó
        thuộc testcase riêng "Chia cơ hội từ form nhúng theo vòng chia".
        """
        response = None
        result = {}
        started_at = perf_counter()
        self.test_started = True

        external_id = (
            1_200_000_000
            + self.fixture_number * 10
            + int(self.PRODUCT_DIGIT)
        )
        # Giữ cách đặt dữ liệu gần checklist để dễ đối chiếu, nhưng luôn gắn
        # token riêng và dùng miền .test để không trùng khách hàng thật.
        customer_name = "Test cts form %s 22 - UT %s" % (
            self.PRODUCT_CODE,
            self.fixture_token[:8],
        )
        phone = "0978%s" % self.fixture_phone_suffix
        email = "%sform222.ut.%s@example.test" % (
            self.PRODUCT_CODE.lower(),
            self.fixture_token,
        )
        description = "UT create lead from embedded form %s" % (
            self.PRODUCT_CODE
        )
        payload = {
            "id": external_id,
            "th_customer": customer_name,
            "th_email": email,
            "th_phone": phone,
            "th_affiliate_code": False,
            "th_utm_medium": False,
            "th_utm_campaign": False,
            "th_utm_term": False,
            "th_utm_content": False,
            "th_channel_id": False,
            "th_warehouse_code": self.origin.th_code,
            "th_description": description,
            "context": {
                "th_ownership_code": self.ownership_unit.th_code,
                "th_form_id": self.form_builder.th_uuid,
                "aff_apm_lead": True,
            },
        }

        try:
            # UUID/email/phone là duy nhất, nên endpoint phải tạo partner mới.
            self.assertFalse(
                self.env["res.partner"].sudo().search(
                    [
                        "|",
                        ("phone", "=", phone),
                        ("email", "=", email),
                    ],
                    limit=1,
                )
            )

            response = self.url_open(
                "%s/api/apmleads" % self.fastapi_endpoint.root_path,
                data=json.dumps(payload),
                headers={
                    "Content-Type": "application/json",
                    "api-key": self.fastapi_endpoint.th_api_key,
                },
                timeout=30,
            )
            self.assertEqual(response.status_code, 200, response.text)
            result = response.json()
            self.assertTrue(result.get("apm_id"), result)
            self.assertIs(result.get("duplicate"), False, result)

            self.env.invalidate_all()
            lead = self.env["th.apm"].browse(result["apm_id"]).exists()
            self.assertTrue(lead)
            partner = lead.th_partner_id
            self.assertTrue(partner)
            self.partner_ids.append(partner.id)
            self.lead_ids.append(lead.id)

            # Thông tin khách hàng được tạo mới từ payload.
            self.assertEqual(partner.name, customer_name)
            self.assertEqual(partner.phone, phone)
            self.assertEqual(partner.email, email)
            self.assertIn(self.apm_module, partner.th_module_ids)

            # Thông tin chính của cơ hội theo yêu cầu TC04.
            self.assertEqual(lead.th_opportunity_aff_id, external_id)
            self.assertEqual(lead.th_apm_phone, phone)
            self.assertEqual(lead.th_apm_email, email)
            self.assertEqual(lead.th_description, description)
            self.assertEqual(lead.th_campaign_id, self.campaign)
            self.assertEqual(lead.th_origin_id, self.origin)
            self.assertEqual(
                lead.th_ownership_unit_id,
                self.ownership_unit,
            )
            self.assertEqual(
                lead.th_status_category_id,
                self.no_process_category,
            )
            self.assertEqual(
                lead.th_status_detail_id,
                self.no_process_detail,
            )
            self.assertEqual(lead.th_channel_id, self.unknown_channel)

            # TC04 không cấu hình vòng chia.
            self.assertFalse(lead.th_apm_dividing_ring_id)

            sync_mappings, sync_queues = self._find_sync_artifacts()
            self.sync_mapping_count = len(sync_mappings)
            self.sync_queue_count = len(sync_queues)
            self.isolation_audited = True
            self.assertFalse(
                sync_mappings,
                "Sync mappings detected: %s" % sync_mappings.ids,
            )
            self.assertFalse(
                sync_queues,
                "Sync queues detected: %s" % sync_queues.ids,
            )
            self.assertFalse(
                self.external_http_attempts,
                "Outbound HTTP attempts detected: %s"
                % self.external_http_attempts,
            )

            self.test_passed = True
            _safe_print(
                "\n"
                "┌─ EMBEDDED FORM CREATE API %s PASS\n"
                "│  HTTP       : %s POST /api/apmleads\n"
                "│  Lead/Partner: %s / %s\n"
                "│  Campaign   : %s\n"
                "│  Dòng sản phẩm: %s\n"
                "│  Ownership  : %s\n"
                "│  Trạng thái : %s / %s\n"
                "│  Mapping/Queue: %s / %s\n"
                "└─ Thời gian  : %.3fs",
                self.PRODUCT_CODE,
                response.status_code,
                lead.id,
                partner.id,
                lead.th_campaign_id.display_name,
                lead.th_origin_id.display_name,
                lead.th_ownership_unit_id.display_name,
                lead.th_status_category_id.display_name,
                lead.th_status_detail_id.display_name,
                self.sync_mapping_count,
                self.sync_queue_count,
                perf_counter() - started_at,
            )
        except Exception as error:
            self.test_failed = True
            self._print_failure(
                response=response,
                result=result,
                error=error,
                elapsed=perf_counter() - started_at,
            )
            raise


@tagged(
    "post_install",
    "-at_install",
    "apm_embedded_form_create_api",
    "apm_embedded_form_create_api_ome",
)
class TestApmOmeLeadCreateFromEmbeddedFormApi(
    EmbeddedFormLeadCreateApiMixin,
    HttpCase,
):
    ORIGIN_XMLID = "th_setup_parameters.th_origin_vmc"
    PRODUCT_CODE = "OME"
    PRODUCT_DIGIT = "1"


@tagged(
    "post_install",
    "-at_install",
    "apm_embedded_form_create_api",
    "apm_embedded_form_create_api_vstep",
)
class TestApmVstepLeadCreateFromEmbeddedFormApi(
    EmbeddedFormLeadCreateApiMixin,
    HttpCase,
):
    ORIGIN_XMLID = "th_setup_parameters.th_origin_vstep"
    PRODUCT_CODE = "VSTEP"
    PRODUCT_DIGIT = "2"
