# -*- coding: utf-8 -*-
import atexit
import json
import logging
import os
import re
import sys
from time import perf_counter

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

_logger = logging.getLogger(__name__)

# Kích hoạt ANSI escape sequence trên console Windows
if os.name == "nt":
    os.system("")

# ANSI Color Codes
CLR_RESET = "\033[0m"
CLR_BOLD = "\033[1m"
CLR_DIM = "\033[2m"
CLR_GREEN = "\033[92m"       # Xanh lá: PASS / Thành công
CLR_RED = "\033[91m"         # Đỏ: FAIL / Lỗi
CLR_YELLOW = "\033[93m"      # Vàng: RUNNING / Thời gian / Cảnh báo
CLR_BLUE = "\033[94m"        # Xanh dương: Dòng SP / Thông tin
CLR_MAGENTA = "\033[95m"     # Tím/Hồng: Vai trò người dùng
CLR_CYAN = "\033[96m"        # Xanh ngọc: Khung viền / Tiêu đề
CLR_WHITE = "\033[97m"       # Trắng sáng

_STAGE4_ALL_RESULTS = []
_STAGE4_PRINTED_CLASSES = set()
_STAGE4_FINAL_SUMMARY_PRINTED = False


def _safe_print(text="", flush=True):
    """In kết quả an toàn trên console Windows / mọi terminal."""
    encoding = sys.stdout.encoding or "utf-8"
    try:
        print(text, flush=flush)
    except UnicodeEncodeError:
        print(text.encode(encoding, errors="replace").decode(encoding), flush=flush)


def _format_summary_block(title, results):
    """Tạo khối log tổng kết kết quả kiểm thử theo chuẩn tương tự test_apm_lead_create."""
    if not results:
        return ""
    total = len(results)
    passed = [r for r in results if r["status"] == "PASS"]
    failed = [r for r in results if r["status"] != "PASS"]

    lines = []
    lines.append(f"\n{CLR_BOLD}{CLR_CYAN}{'=' * 95}{CLR_RESET}")
    lines.append(f"  {CLR_BOLD}{CLR_CYAN}[SUMMARY] {title}{CLR_RESET}")
    lines.append(f"  Tổng số testcase : {CLR_BOLD}{total}{CLR_RESET}")
    lines.append(f"  Passed           : {CLR_BOLD}{CLR_GREEN}{len(passed)}{CLR_RESET}")
    lines.append(f"  Failed           : {CLR_BOLD}{CLR_RED if failed else CLR_GREEN}{len(failed)}{CLR_RESET}")
    lines.append("")
    lines.append(f"  {CLR_BOLD}Chi tiết từng testcase:{CLR_RESET}")

    for idx, r in enumerate(results, start=1):
        status_badge = (
            f"{CLR_BOLD}{CLR_GREEN}[PASSED] ✅{CLR_RESET}"
            if r["status"] == "PASS"
            else f"{CLR_BOLD}{CLR_RED}[{r['status']}] ❌{CLR_RESET}"
        )
        line = (
            f"  {idx}. {status_badge} | "
            f"SP: {CLR_BOLD}{CLR_BLUE}{r['product']:<5}{CLR_RESET} | "
            f"Vai trò: {CLR_BOLD}{CLR_MAGENTA}{r['role_name']:<16}{CLR_RESET} | "
            f"User: {r['creator']:<45} | "
            f"Time: {CLR_YELLOW}{r['duration']:.3f}s{CLR_RESET}"
        )
        lines.append(line)
        if r.get("lead_info"):
            lines.append(f"     {CLR_DIM}↳ {r['lead_info']}{CLR_RESET}")

    lines.append("")
    if failed:
        lines.append(f"  {CLR_BOLD}{CLR_RED}[RESULT] CÓ TESTCASE BỊ FAIL:{CLR_RESET}")
        for r in failed:
            lines.append(f"  - [{r['product']}] {r['role_name']} ({r['method']}): {r['detail']}")
            if r.get("error_msg"):
                lines.append(f"    Lỗi: {r['error_msg']}")
    else:
        lines.append(f"  {CLR_BOLD}{CLR_GREEN}[RESULT] TẤT CẢ TESTCASE ĐÃ THÀNH CÔNG!{CLR_RESET}")

    lines.append(f"{CLR_BOLD}{CLR_CYAN}{'=' * 95}{CLR_RESET}\n")
    return "\n".join(lines)


def _print_final_summary_at_exit():
    """In bảng tổng kết hợp nhất khi kết thúc tiến trình nếu có nhiều hơn 1 class/sản phẩm chạy."""
    global _STAGE4_FINAL_SUMMARY_PRINTED
    if _STAGE4_FINAL_SUMMARY_PRINTED:
        return
    _STAGE4_FINAL_SUMMARY_PRINTED = True

    products = set(r["product"] for r in _STAGE4_ALL_RESULTS if "product" in r)
    if len(products) > 1:
        title = "TỔNG HỢP TOÀN BỘ KẾT QUẢ PHÂN CHIA CƠ HỘI THỦ CÔNG (STAGE 4)"
        _safe_print(_format_summary_block(title, _STAGE4_ALL_RESULTS))


atexit.register(_print_final_summary_at_exit)


class Stage4ManualLeadDivideMixin:
    """Three independent manual division cases shared by OME and VSTEP."""

    ORIGIN_XMLID = None
    PRODUCT_CODE = None
    PRODUCT_DIGIT = None
    STAGE4_FEATURE = "PHÂN CHIA CƠ HỘI THỦ CÔNG"
    STAGE4_CASE_DETAILS = {
        1: {
            "scenario": "Tạo thủ công cơ hội đầu tiên",
            "expected": "Cơ hội đầu tiên được giao cho nhân viên 1",
        },
        2: {
            "scenario": "Tạo thủ công đến cơ hội thứ hai",
            "expected": "Cơ hội thứ hai được giao cho nhân viên 2",
        },
        3: {
            "scenario": "Tạo thủ công đến cơ hội thứ ba",
            "expected": "Cơ hội thứ ba quay vòng về nhân viên 1",
        },
    }

    def _stage4_local_case_number(self):
        match = re.match(r"^test_(\d+)_", self._testMethodName)
        return int(match.group(1)) if match else 0

    @staticmethod
    def _stage4_result_count(result, counter_attribute, list_attribute=None):
        value = getattr(result, counter_attribute, None)
        if value is None and list_attribute:
            value = getattr(result, list_attribute, None)
        if value is None:
            return 0
        try:
            return len(value)
        except TypeError:
            return int(value)

    def run(self, result=None):
        if result is None:
            result = self.defaultTestResult()

        case_number = self._stage4_local_case_number()
        case_detail = self.STAGE4_CASE_DETAILS.get(case_number, {})
        role_key, role_name, role_group = self.STAGE4_CASE_ROLES.get(
            case_number,
            ("unknown", "KHÔNG XÁC ĐỊNH", ""),
        )
        creator_user = getattr(self, "creator_users", {}).get(role_key)
        creator_identity = (
            f"{creator_user.login} (ID {creator_user.id})"
            if creator_user
            else "Chưa khởi tạo"
        )
        scenario = case_detail.get("scenario", self._testMethodName)
        expected = case_detail.get("expected", "Hoàn thành không phát sinh lỗi")

        # In thông báo chạy testcase bằng màu vàng nổi bật
        _safe_print(
            f"\n{CLR_BOLD}{CLR_YELLOW}  -> [RUNNING]{CLR_RESET} "
            f"Dòng SP: {CLR_BOLD}{CLR_BLUE}{self.PRODUCT_CODE:<5}{CLR_RESET} | "
            f"Vai trò: {CLR_BOLD}{CLR_MAGENTA}{role_name:<16}{CLR_RESET} | "
            f"User: {creator_identity}"
        )

        tracked_attributes = {
            "failures": ("failures_count", "failures"),
            "errors": ("errors_count", "errors"),
            "skipped": ("skipped", "skipped"),
            "expectedFailures": ("expectedFailures", "expectedFailures"),
            "unexpectedSuccesses": ("unexpectedSuccesses", "unexpectedSuccesses"),
        }
        before = {
            name: self._stage4_result_count(result, *attributes)
            for name, attributes in tracked_attributes.items()
        }
        started_at = perf_counter()
        returned_result = super().run(result)
        duration = perf_counter() - started_at
        after = {
            name: self._stage4_result_count(result, *attributes)
            for name, attributes in tracked_attributes.items()
        }

        status = "PASS"
        result_detail = "Đạt toàn bộ assertion"
        error_msg = ""
        if after["errors"] > before["errors"]:
            status = "ERROR"
            result_detail = "Có lỗi thực thi; xem traceback ERROR ngay phía trên"
            if getattr(result, "errors", None):
                error_msg = str(result.errors[-1][1]).strip().splitlines()[-1]
        elif after["failures"] > before["failures"]:
            status = "FAIL"
            result_detail = "Assertion không đạt; xem traceback FAIL ngay phía trên"
            if getattr(result, "failures", None):
                error_msg = str(result.failures[-1][1]).strip().splitlines()[-1]
        elif after["unexpectedSuccesses"] > before["unexpectedSuccesses"]:
            status = "UNEXPECTED_SUCCESS"
            result_detail = "Test thành công ngoài dự kiến"
        elif after["skipped"] > before["skipped"]:
            status = "SKIP"
            result_detail = "Test bị bỏ qua; xem lý do skipped ngay phía trên"
        elif after["expectedFailures"] > before["expectedFailures"]:
            status = "XFAIL"
            result_detail = "Lỗi đúng như dự kiến"

        lead_info = getattr(self, "_last_lead_info", "")

        status_tag = (
            f"{CLR_BOLD}{CLR_GREEN}[PASSED] ✅{CLR_RESET}"
            if status == "PASS"
            else f"{CLR_BOLD}{CLR_RED}[{status}] ❌{CLR_RESET}"
        )
        box_color = CLR_CYAN if status == "PASS" else CLR_RED

        box_lines = [
            f"{box_color}┌─ [APM STAGE4] {CLR_RESET}"
            f"Dòng SP: {CLR_BOLD}{CLR_BLUE}{self.PRODUCT_CODE}{CLR_RESET} | "
            f"Quyền: {CLR_BOLD}{CLR_MAGENTA}{role_name}{CLR_RESET} | "
            f"Kết quả: {status_tag} {CLR_YELLOW}({duration:.3f}s){CLR_RESET}",
            f"{box_color}│{CLR_RESET}  Nhóm tính năng : {self.STAGE4_FEATURE}",
            f"{box_color}│{CLR_RESET}  Nhóm quyền     : {role_group}",
            f"{box_color}│{CLR_RESET}  User tạo       : {creator_identity}",
            f"{box_color}│{CLR_RESET}  Tình huống     : {scenario}",
            f"{box_color}│{CLR_RESET}  Kỳ vọng        : {expected}",
            f"{box_color}│{CLR_RESET}  Trạng thái     : {status_tag} - {result_detail}",
        ]
        if lead_info:
            box_lines.append(f"{box_color}│{CLR_RESET}  Phân bổ Lead   : {CLR_BOLD}{lead_info}{CLR_RESET}")
        box_lines.append(f"{box_color}└─ Method         : {self._testMethodName}{CLR_RESET}")

        _safe_print("\n".join(box_lines))

        _STAGE4_ALL_RESULTS.append({
            "class_name": self.__class__.__name__,
            "product": self.PRODUCT_CODE,
            "role_name": role_name,
            "creator": creator_identity,
            "method": self._testMethodName,
            "scenario": scenario,
            "duration": duration,
            "status": status,
            "detail": result_detail,
            "error_msg": error_msg,
            "lead_info": lead_info,
        })

        _logger.info(
            "[APM STAGE4] %s | origin=%s | role=%s | user=%s | duration=%.3fs | method=%s",
            status,
            self.PRODUCT_CODE,
            role_name,
            creator_identity,
            duration,
            self._testMethodName,
        )
        return returned_result

    @classmethod
    def _get_or_create(cls, model_name, domain, values):
        record = cls.env[model_name].sudo().with_context(active_test=False).search(
            domain, limit=1
        )
        return record or cls.env[model_name].sudo().create(values)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.apm_module = cls.env.ref("th_setup_parameters.th_apm_module")
        cls.origin = cls.env.ref(cls.ORIGIN_XMLID, raise_if_not_found=False)
        if not cls.origin or not cls.origin.th_code:
            raise AssertionError("Thiếu origin hợp lệ cho %s" % cls.PRODUCT_CODE)

        group_apm_user = cls.env.ref("th_apm.group_apm_user")
        cls.sales_users = cls.env["res.users"]
        for index in (1, 2):
            login = "ut_apm_stage4_%s_sales_%s@example.test" % (
                cls.PRODUCT_CODE.lower(), index
            )
            user = cls._get_or_create(
                "res.users",
                [("login", "=", login)],
                {
                    "name": "UT APM Stage4 %s Sales %s"
                    % (cls.PRODUCT_CODE, index),
                    "login": login,
                    "email": login,
                    "groups_id": [(6, 0, [group_apm_user.id])],
                },
            )
            cls.sales_users |= user
        cls.sales_users = cls.sales_users.sorted("id")

        ownership_code = "UT_APM_STAGE4_%s" % cls.PRODUCT_CODE
        cls.ownership_unit = cls._get_or_create(
            "th.ownership.unit",
            [("th_code", "=", ownership_code)],
            {
                "name": "UT APM Stage4 %s" % cls.PRODUCT_CODE,
                "th_code": ownership_code,
                "th_type": "aum",
            },
        )

        ring_name = "UT-APM-STAGE4-DIVIDE-%s" % cls.PRODUCT_CODE
        cls.dividing_ring = cls._get_or_create(
            "th.apm.dividing.ring",
            [("name", "=", ring_name)],
            {
                "name": ring_name,
                "th_user_ids": [(6, 0, cls.sales_users.ids)],
                "th_origin_id": cls.origin.id,
                "th_is_opportunity_dividing": True,
            },
        )
        if cls.dividing_ring.th_origin_id != cls.origin:
            raise AssertionError("%s đang gắn sai dòng sản phẩm" % ring_name)
        if set(cls.dividing_ring.th_user_ids.ids) != set(cls.sales_users.ids):
            raise AssertionError("%s đang có danh sách nhân viên không đúng" % ring_name)

        campaign_name = "UT APM Stage4 Divide %s" % cls.PRODUCT_CODE
        cls.campaign = cls._get_or_create(
            "th.apm.campaign",
            [("name", "=", campaign_name), ("th_origin_id", "=", cls.origin.id)],
            {
                "name": campaign_name,
                "state": "approve",
                "th_origin_id": cls.origin.id,
                "th_divide": "automatic",
                "th_apm_divide_ring_ids": [(6, 0, [cls.dividing_ring.id])],
            },
        )
        if cls.dividing_ring not in cls.campaign.th_apm_divide_ring_ids:
            raise AssertionError("Chiến dịch test chưa gắn vòng chia")

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        class_results = [
            r for r in _STAGE4_ALL_RESULTS if r.get("class_name") == cls.__name__
        ]
        if class_results and cls.__name__ not in _STAGE4_PRINTED_CLASSES:
            _STAGE4_PRINTED_CLASSES.add(cls.__name__)
            title = (
                f"KẾT QUẢ TEST PHÂN CHIA CƠ HỘI THỦ CÔNG - DÒNG SP: {cls.PRODUCT_CODE}"
            )
            _safe_print(_format_summary_block(title, class_results))

    def setUp(self):
        super().setUp()
        self.dividing_ring.sudo().write({"th_flag": json.dumps([0, False])})
        self._last_lead_info = ""

    def _partner(self, index):
        phone = "07%s01%05d" % (self.PRODUCT_DIGIT, index)
        return self._get_or_create(
            "res.partner",
            [("phone", "=", phone)],
            {
                "name": "UT APM Stage4 %s Manual %s"
                % (self.PRODUCT_CODE, index),
                "phone": phone,
                "email": "ut.apm.stage4.%s.manual.%s@example.test"
                % (self.PRODUCT_CODE.lower(), index),
                "th_module_ids": [(6, 0, [self.apm_module.id])],
            },
        )

    def _create_manual_lead(self, index):
        partner = self._partner(index)
        lead = self.env["th.apm"].create(
            {
                "name": "UT APM Stage4 %s Manual %s"
                % (self.PRODUCT_CODE, index),
                "th_partner_id": partner.id,
                "th_campaign_id": self.campaign.id,
                "th_origin_id": self.origin.id,
                "th_ownership_unit_id": self.ownership_unit.id,
                "th_apm_dividing_ring_id": self.dividing_ring.id,
            }
        )
        self.assertEqual(lead.th_apm_dividing_ring_id, self.dividing_ring)
        return lead

    def _assert_creator_role_keeps_round_robin(self, role_key):
        creator_user = self.creator_users[role_key]
        leads = [
            self._create_manual_lead(index, creator_user)
            for index in (1, 2, 3)
        ]
        self._last_lead_info = "Chia vòng tròn: " + " | ".join(
            f"Lead #{ld.id} → {ld.th_user_id.name or ld.th_user_id.login}"
            for ld in leads
        )

        self.assertEqual(
            [lead.th_user_id.id for lead in leads],
            [self.sales_users[0].id, self.sales_users[1].id],
        )
        self.assertEqual(
            json.loads(self.dividing_ring.th_flag),
            [0, self.sales_users[0].id],
        )

    def test_03_manual_third_lead_wraps_to_first_user(self):
        leads = self._create_manual_leads(3)

        self.assertEqual(
            [lead.th_user_id.id for lead in leads],
            [self.sales_users[0].id, self.sales_users[1].id, self.sales_users[0].id],
        )
        self.assertEqual(
            json.loads(self.dividing_ring.th_flag),
            [1, self.sales_users[1].id],
        )


@tagged("apm_stage4", "apm_stage4_divide", "apm_stage4_divide_ome")
class TestApmStage4OmeLeadDivide(Stage4ManualLeadDivideMixin, TransactionCase):
    ORIGIN_XMLID = "th_setup_parameters.th_origin_vmc"
    PRODUCT_CODE = "OME"
    PRODUCT_DIGIT = "1"


@tagged("apm_stage4", "apm_stage4_divide", "apm_stage4_divide_vstep")
class TestApmStage4VstepLeadDivide(Stage4ManualLeadDivideMixin, TransactionCase):
    ORIGIN_XMLID = "th_setup_parameters.th_origin_vstep"
    PRODUCT_CODE = "VSTEP"
    PRODUCT_DIGIT = "2"
