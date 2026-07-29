# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged


class ApmLeadDivideBase(TransactionCase):
    """Base class: Chuẩn bị dữ liệu chung cho các test case"""

    def setUp(self):
        super().setUp()

        # User chăm sóc
        self.user_sales = self.env['res.users'].create({
            'name': 'Sales User',
            'login': 'sales_user',
        })

        # Module & nguồn
        self.apm_module = self.env.ref('th_setup_parameters.th_apm_module')
        self.origin_vmc = self.env.ref(
            'th_setup_parameters.th_origin_vmc', raise_if_not_found=False
        ) or self.env['th.origin'].create({'name': 'VMC', 'th_code': 'VMC'})

        # Vòng chia
        self.dividing_ring = self.env['th.apm.dividing.ring'].create({
            'name': 'CSKH',
            'th_user_ids': [(6, 0, [self.user_sales.id])],
            'th_origin_id': self.origin_vmc.id,
            'th_is_opportunity_dividing': True
        })

        # Chiến dịch có vòng chia
        self.campaign = self.env['th.apm.campaign'].create({
            'name': 'Chiến dịch vstep tháng 6',
            'state': 'approve',
            'th_origin_id': self.origin_vmc.id,
            'th_divide': 'automatic',
            'th_apm_divide_ring_ids': [(6, 0, [self.dividing_ring.id])]
        })

        # Đơn vị sở hữu
        self.ownership_unit = self.env['th.ownership.unit'].create({
            'name': 'AUM', 'th_code': 'AUM', 'th_type': 'aum'
        })

        # Khách hàng test
        self.partner = self.env['res.partner'].create({
            'name': 'Huyền test',
            'phone': '0911222333',
            'email': 'test@test.com',
            'th_module_ids': [(6, 0, [self.apm_module.id])]
        })

        # Danh sách cơ hội
        self.leads = self.env['th.apm'].create([
            {'name': f'Cơ hội {i}', 'th_partner_id': self.partner.id,
             'th_campaign_id': self.campaign.id,
             'th_ownership_unit_id': self.ownership_unit.id}
            for i in range(1, 5)
        ])
        self.lead, self.lead_2, self.lead_3, self.lead_4 = self.leads


# ===================================================================
#  TEST 01 - Gán vòng chia và người chăm sóc
# ===================================================================
@tagged('apm_lead_divide', 'apm_lead_divide_01')
class TestApmLeadDivide01(ApmLeadDivideBase):
    """TC01: Kiểm tra gán vòng chia và người chăm sóc"""

    def test_01_divide_lead_round(self):
        self.assertFalse(self.lead.th_apm_dividing_ring_id)
        self.assertFalse(self.lead.th_user_id)

        self.lead.write({'th_apm_dividing_ring_id': self.dividing_ring.id})
        self.lead.onchange_th_apm_dividing_ring_id()

        self.assertEqual(self.lead.th_apm_dividing_ring_id.id, self.dividing_ring.id)
        self.assertEqual(self.lead.th_user_id.id, self.user_sales.id)


# ===================================================================
#  TEST 02 - Chia cơ hội theo người chăm sóc cá nhân
# ===================================================================
@tagged('apm_lead_divide', 'apm_lead_divide_02')
class TestApmLeadDivide02(ApmLeadDivideBase):
    """TC02: Chia cơ hội theo người chăm sóc cá nhân"""

    def test_02_divide_lead_individual(self):
        self.assertFalse(self.lead_4.th_user_id)
        self.lead_4.write({'th_user_id': self.user_sales.id})
        self.assertEqual(self.lead_4.th_user_id.id, self.user_sales.id)


# ===================================================================
#  TEST 03 - Chia cơ hội hàng loạt theo vòng chia
# ===================================================================
@tagged('apm_lead_divide', 'apm_lead_divide_03')
class TestApmLeadDivide03(ApmLeadDivideBase):
    """TC03: Chia cơ hội hàng loạt theo vòng chia"""

    def test_03_action_share_dividing_ring(self):
        self.assertFalse(self.lead_3.th_user_id)

        wizard = self.env['apm.assign.leads'].create({
            'th_team_user': 'dividing_ring',
            'th_dividing_ring_id': self.dividing_ring.id,
        })
        wizard.with_context(
            active_model='th.apm',
            active_ids=[self.lead_3.id]
        ).action_share_the_chance()

        self.assertEqual(self.lead_3.th_user_id.id, self.user_sales.id)


# ===================================================================
#  TEST 04 - Chia cơ hội cho cá nhân
# ===================================================================
@tagged('apm_lead_divide', 'apm_lead_divide_04')
class TestApmLeadDivide04(ApmLeadDivideBase):
    """TC04: Chia cơ hội cho cá nhân"""

    def test_04_action_share_the_chance_individual(self):
        self.assertFalse(self.lead_2.th_user_id)

        wizard = self.env['apm.assign.leads'].create({
            'th_team_user': 'individual',
            'th_user_apm_lead_id': self.user_sales.id,
        })
        wizard.with_context(
            active_model='th.apm',
            active_ids=[self.lead_2.id]
        ).action_share_the_chance()

        self.assertEqual(self.lead_2.th_user_id.id, self.user_sales.id)
# ===================================================================
#  TEST 05 - Chia cơ hội theo Form nhúng
# ===================================================================
@tagged('apm_lead_divide', 'apm_lead_divide_05')
class TestApmLeadDivide05(ApmLeadDivideBase):
    """TC05: Kiểm tra chia cơ hội từ vòng chia Form nhúng"""

    def test_05_divide_lead_by_form(self):
        """Mô phỏng tạo cơ hội từ Form nhúng có vòng chia"""

        # Tạo form nhúng
        form_builder = self.env['th.formio.builder.field.aff.default'].create({
            'th_uuid': '1111-2222-3333-4444',
            'th_module': 'apm',
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_apm_dividing_ring_id': self.dividing_ring.id,
        })

        #  Mô phỏng dữ liệu form
        form_data = {
            'th_customer': 'Nguyễn Văn Test',
            'th_phone': '0999888777',
            'th_email': 'testform@sambala.com',
            'context': {
                'th_ownership_code': self.ownership_unit.th_code,
                'th_form_id': form_builder.th_uuid,
                'aff_apm_lead': True
            }
        }

        # Tạo partner (giống API)
        partner = self.env['res.partner'].create({
            'name': form_data['th_customer'],
            'phone': form_data['th_phone'],
            'email': form_data['th_email'],
            'th_module_ids': [(6, 0, [self.apm_module.id])],
        })

        # Tạo lead gắn partner
        lead = self.env['th.apm'].create({
            'name': form_data['th_customer'],
            'th_partner_id': partner.id,
            'th_apm_phone': form_data['th_phone'],
            'th_apm_email': form_data['th_email'],
            'th_ownership_unit_id': self.ownership_unit.id,
            'th_apm_dividing_ring_id': form_builder.th_apm_dividing_ring_id.id,
        })

        # Onchange vòng chia → tự gán nhân viên
        lead.onchange_th_apm_dividing_ring_id()

        #  Kiểm tra kết quả
        self.assertTrue(lead)
        self.assertEqual(lead.th_apm_dividing_ring_id.id, self.dividing_ring.id)
        self.assertEqual(lead.th_user_id.id, self.user_sales.id)
        self.assertEqual(lead.th_ownership_unit_id.id, self.ownership_unit.id)
        self.assertEqual(lead.th_partner_id.id, partner.id)

        print(f"""
        ✅ Lead được chia từ Form nhúng:
        • KH: {partner.name}
        • Vòng chia: {lead.th_apm_dividing_ring_id.name}
        • Nhân viên CSKH: {lead.th_user_id.name}
        • Đơn vị sở hữu: {lead.th_ownership_unit_id.name}
        """)