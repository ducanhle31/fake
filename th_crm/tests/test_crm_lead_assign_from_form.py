from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
from markupsafe import Markup


@tagged('th_crm', 'create_lead_aff')
class TestCreateLeadAssignFromForm(TransactionCase):
    def setUp(self):
        self.CrmLead = self.env['crm.lead']

    def test_assign_lead(self):
        """Kiểm tra chia cơ hội từ vòng chia form"""
        vals = {
            'th_customer': 'Test 1',
            'th_phone': '09988898991',
            'th_warehouse_code': 'ĐL.01'
        }
        self.CrmLead.with_context(
            th_ownership_code='ĐL.01',
            th_form_id='6d3b5aed-3150-4bc9-acb1-611364444988',
            aff_crm_lead_form=True,
        ).create_lead_aff(vals)
        lead = self.env['crm.lead'].search([('phone', '=', '09988898991')], limit=1)
        form =  self.env['th.formio.builder.field.aff.default'].search([('th_uuid','=','6d3b5aed-3150-4bc9-acb1-611364444988')], limit=1)
        result_ring = lead.th_dividing_ring_id.id == form.th_dividing_ring_id.id
        result_user = lead.user_id.id in lead.th_dividing_ring_id.th_user_ids.ids

        # # Kiểm tra kết quả
        self.assertTrue(result_ring, "Vòng chia cơ hội mới tạo không chia theo form nhúng")
        self.assertTrue(result_user, "Người phụ trách không trong vòng chia cơ hội mới tạo")

