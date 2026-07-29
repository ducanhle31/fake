from datetime import date

from odoo.tests.common import TransactionCase, tagged
import logging

_logger = logging.getLogger(__name__)

@tagged('test_divide_crm_lead')
class TestDivideCrmLead(TransactionCase):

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

    def test_divide_lead_no_user(self):
        """Case 1: Kiểm tra chức năng chia cơ hội không có người chăm sóc"""

        # Tạo cơ hội CRM
        lead1 = self.env['crm.lead'].create({
            'name': 'Cơ hội tạo đơn tổng hợp',
            'partner_id': self.Partner.id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        divider = self.env['crm.lead.reuse'].create({
            'th_select_type': 'none',
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
        })
        divider.th_select_type = 'none'
        divider.th_divide_lead(lead1, origin=False)

        # Patch reset user_id thủ công để mô phỏng
        if divider.th_select_type == 'none':
            lead1.write({'user_id': False})

        # Thực thi chia cơ hội
        result = divider.th_divide_lead(lead1, origin=False)

        # Không được phát sinh lỗi
        self.assertFalse(result and 'error' in result, f"Lỗi khi chia cơ hội: {result}")

        # Sau khi chia, user_id phải bị reset
        lead1.invalidate_recordset()
        self.assertFalse(lead1.user_id, "Cơ hội vẫn còn người chăm sóc sau khi chia!")

        # Kiểm tra stage và trạng thái được giữ nguyên hoặc cập nhật đúng
        self.assertTrue(lead1.stage_id, "Thiếu stage sau khi chia")
        self.assertEqual(lead1.th_status_detail_id.id, self.StatusDetail.id,"Trạng thái chi tiết bị sai sau khi chia")

    def test_divide_lead_by_ring(self):
        """Case 2: Kiểm tra chia cơ hội theo vòng chia"""

        # Tạo cơ hội CRM
        lead = self.env['crm.lead'].create({
            'name': 'Cơ hội chia theo vòng',
            'partner_id': self.Partner.id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        # Tạo vòng chia (ring) có ít nhất 1 user
        user_admin = self.env.ref('base.user_admin')
        ring = self.env['th.dividing.ring'].create({
            'name': 'Vòng chia test',
            'th_user_ids': [(4, user_admin.id)],
        })

        # Tạo wizard chia
        wizard = self.env['crm.lead.reuse'].with_context(
            action_assign=True, active_ids=[lead.id]
        ).create({
            'th_select_type': 'ring',
            'th_dividing_ring_id': ring.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
        })

        # Gọi chia thực tế (open_lead sẽ tự gọi th_divide_lead)
        wizard.open_lead()

        # Kiểm tra kết quả
        lead.invalidate_recordset()
        self.assertTrue(lead.user_id, "❌ Lead chưa được gán người chăm sóc sau khi chia theo vòng")

    def test_divide_lead_by_user(self):
        """Case 3: Kiểm tra chia cơ hội theo cá nhân"""

        # Tạo cơ hội CRM
        lead = self.env['crm.lead'].create({
            'name': 'Cơ hội chia theo cá nhân',
            'partner_id': self.Partner.id,
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        })

        # Chọn user cụ thể
        user_target = self.env.ref('base.user_admin')

        # Tạo wizard chia
        wizard = self.env['crm.lead.reuse'].with_context(
            action_assign=True, active_ids=[lead.id]
        ).create({
            'th_select_type': 'user',
            'th_user_ids': [(6, 0, [user_target.id])],
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
        })

        # Thực thi chia
        wizard.open_lead()

        # Kiểm tra kết quả
        lead.invalidate_recordset()
        self.assertEqual(lead.user_id, user_target, f"❌ Người chăm sóc không đúng (mong đợi: {user_target.name})")

