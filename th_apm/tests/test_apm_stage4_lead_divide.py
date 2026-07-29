# -*- coding: utf-8 -*-
import json
import logging
import re
from time import perf_counter

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

class Stage4ManualLeadDivideMixin:
    """Manual division for three APM roles, shared by OME and VSTEP."""

    ORIGIN_XMLID = None
    PRODUCT_CODE = None
    PRODUCT_DIGIT = None
    STAGE4_FEATURE = "PHÂN CHIA CƠ HỘI THỦ CÔNG"
    STAGE4_CASE_ROLES = {
        1: ("employee", "NHÂN VIÊN", "th_apm.group_apm_user"),
        2: ("manager", "QUẢN LÝ", "th_apm.group_apm_leader"),
        3: ("administrator", "QUẢN TRỊ VIÊN", "th_apm.group_apm_administrator"),
    }
    STAGE4_CASE_DETAILS = {
        1: {
            "scenario": "Nhân viên tạo thủ công ba cơ hội",
            "expected": "Tạo đúng quyền và chia NV1 → NV2 → NV1",
        },
        2: {
            "scenario": "Quản lý tạo thủ công ba cơ hội",
            "expected": "Tạo đúng quyền và chia NV1 → NV2 → NV1",
        },
        3: {
            "scenario": "Quản trị viên tạo thủ công ba cơ hội",
            "expected": "Tạo đúng quyền và chia NV1 → NV2 → NV1",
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
        if after["errors"] > before["errors"]:
            status = "ERROR"
            result_detail = "Có lỗi thực thi; xem traceback ERROR ngay phía trên"
        elif after["failures"] > before["failures"]:
            status = "FAIL"
            result_detail = "Assertion không đạt; xem traceback FAIL ngay phía trên"
        elif after["unexpectedSuccesses"] > before["unexpectedSuccesses"]:
            status = "UNEXPECTED_SUCCESS"
            result_detail = "Test thành công ngoài dự kiến"
        elif after["skipped"] > before["skipped"]:
            status = "SKIP"
            result_detail = "Test bị bỏ qua; xem lý do skipped ngay phía trên"
        elif after["expectedFailures"] > before["expectedFailures"]:
            status = "XFAIL"
            result_detail = "Lỗi đúng như dự kiến"

        case_number = self._stage4_local_case_number()
        case_detail = self.STAGE4_CASE_DETAILS.get(case_number, {})
        role_key, role_name, role_group = self.STAGE4_CASE_ROLES.get(
            case_number,
            ("unknown", "KHÔNG XÁC ĐỊNH", ""),
        )
        creator_user = getattr(self, "creator_users", {}).get(role_key)
        creator_identity = (
            "%s (ID %s)" % (creator_user.login, creator_user.id)
            if creator_user
            else "Chưa khởi tạo"
        )
        scenario = case_detail.get("scenario", self._testMethodName)
        expected = case_detail.get("expected", "Hoàn thành không phát sinh lỗi")
        logging.getLogger(self.__class__.__module__).info(
            "\n"
            "┌─ APM STAGE4 - QUYỀN %s - %s\n"
            "│  Sản phẩm   : %s | Nhóm: %s\n"
            "│  Nhóm quyền : %s\n"
            "│  User tạo   : %s\n"
            "│  Tình huống : %s\n"
            "│  Kỳ vọng    : %s\n"
            "│  Kết quả    : %s | %.3fs\n"
            "└─ Method     : %s",
            role_name,
            status,
            self.PRODUCT_CODE,
            self.STAGE4_FEATURE,
            role_group,
            creator_identity,
            scenario,
            expected,
            result_detail,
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

        cls.creator_users = {}
        creator_role_specs = (
            ("employee", "Nhân viên", "th_apm.group_apm_user"),
            ("manager", "Quản lý", "th_apm.group_apm_leader"),
            ("administrator", "Quản trị viên", "th_apm.group_apm_administrator"),
        )
        for role_key, role_name, group_xmlid in creator_role_specs:
            login = "ut_apm_stage4_%s_creator_%s@example.test" % (
                cls.PRODUCT_CODE.lower(), role_key
            )
            cls.creator_users[role_key] = cls._get_or_create(
                "res.users",
                [("login", "=", login)],
                {
                    "name": "UT APM Stage4 %s Creator %s"
                    % (cls.PRODUCT_CODE, role_name),
                    "login": login,
                    "email": login,
                    "groups_id": [(6, 0, [cls.env.ref(group_xmlid).id])],
                },
            )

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

    def setUp(self):
        super().setUp()
        self.dividing_ring.sudo().write({"th_flag": json.dumps([0, False])})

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

    def _create_manual_lead(self, index, creator_user):
        partner = self._partner(index)
        lead = self.env["th.apm"].with_user(creator_user).create(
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
        self.assertEqual(lead.create_uid, creator_user)
        self.assertEqual(lead.th_apm_dividing_ring_id, self.dividing_ring)
        return lead

    def _assert_creator_role_keeps_round_robin(self, role_key):
        creator_user = self.creator_users[role_key]
        leads = [
            self._create_manual_lead(index, creator_user)
            for index in (1, 2, 3)
        ]

        self.assertEqual(
            [lead.create_uid.id for lead in leads],
            [creator_user.id, creator_user.id, creator_user.id],
        )
        self.assertEqual(
            [lead.th_user_id.id for lead in leads],
            [self.sales_users[0].id, self.sales_users[1].id, self.sales_users[0].id],
        )
        self.assertEqual(
            json.loads(self.dividing_ring.th_flag),
            [1, self.sales_users[1].id],
        )

    def test_01_employee_role_creates_round_robin_leads(self):
        self._assert_creator_role_keeps_round_robin("employee")

    def test_02_manager_role_creates_round_robin_leads(self):
        self._assert_creator_role_keeps_round_robin("manager")

    def test_03_administrator_role_creates_round_robin_leads(self):
        self._assert_creator_role_keeps_round_robin("administrator")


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
