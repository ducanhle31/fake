from odoo.tests.common import TransactionCase
import io
import base64
from odoo.tests import tagged

@tagged('th_crm_import', 'create_lead_import')
class TestCrmLeadImport(TransactionCase):

    def setUp(self):
        super(TestCrmLeadImport, self).setUp()

        self.School = self.env['th.origin'].search([('th_module_ids.name', 'in', ['CRM'])], limit=1)
        self.StatusCategory = self.env['th.status.category'].search([('th_type', '=', 'crm')], limit=1)
        self.StatusDetail = self.env['th.status.detail'].search([('th_type', '=', 'crm')], limit=1)
        self.OwnershipUnit = self.env['th.ownership.unit'].search([('name', '=', 'AUM')], limit=1)
        self.Channel = self.env['th.info.channel'].search([], limit=1)
        self.SourceGroup = self.env['th.source.group'].search([], limit=1)
        # Tạo một KH (partner) mẫu để sử dụng trong các lead
        self.Partner = self.env['res.partner'].create({
            'name': 'Test Partner',
            'phone': '0955300555',
            'email': 'test1@example.com'
        })

# Kiểm thử import cơ hội khi CHƯA CÓ liên hệ
    def test_import_crm_lead_without_partner(self):
        # Chuẩn bị dữ liệu
        fields = [
            'name_import',
            'th_import_phone',
            'th_import_email',
            'th_origin_id/.id',
            'th_status_group_id/.id',
            'th_status_detail_id/.id',
            'th_ownership_id/.id',
            'th_channel_id/.id',
            'th_source_group_id/.id',
        ]
        data = [[
            'Lien hẹ test import',
            '0452476743411',
            'test1@example.com',
            self.School.id,
            self.StatusCategory.id,
            self.StatusDetail.id,
            self.OwnershipUnit.id,
            self.Channel.id,
            self.SourceGroup.id,
        ]]

        # Gọi import
        result = self.env['crm.lead'].with_context(import_file=True).load(fields, data)
        # Kiểm tra kết quả
        self.assertTrue(result['ids'], "Không có cơ hội nào được tạo khi import")
        new_leads = self.env['crm.lead'].browse(result['ids'])
        for new_lead in new_leads:
            if new_lead and new_lead.th_is_a_duplicate_opportunity:
                self.assertFalse(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới đang bị trùng và thua')
            elif new_lead and not new_lead.th_is_a_duplicate_opportunity and (new_lead.th_duplicate_processed_lead or new_lead.th_duplicate_type == 'no_results'):
                self.assertFalse(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới đang bị trùng và thắng')
        self.assertTrue(self.School, "Không tìm thấy Trường")
        self.assertTrue(self.StatusCategory, "Không tìm thấy Nhóm trạng thái")
        self.assertTrue(self.StatusDetail, "Không tìm thấy TRạng thái chi tiết")
        self.assertTrue(self.OwnershipUnit, "Không tìm thấy Đơn vị sở hữu")
        self.assertTrue(self.Channel, "Không tìm thấy Kênh")
        self.assertTrue(self.SourceGroup, "Không tìm thấy Nguồn")

# Kiểm thử import cơ hội khi có liên hệ
    def test_import_crm_lead_with_partner(self):
        # Chuẩn bị dữ liệu
        fields = [
            'partner_id/.id',
            'th_origin_id/.id',
            'th_status_group_id/.id',
            'th_status_detail_id/.id',
            'th_ownership_id/.id',
            'th_channel_id/.id',
            'th_source_group_id/.id',
        ]
        data = [[
            self.Partner.id,
            self.School.id,
            self.StatusCategory.id,
            self.StatusDetail.id,
            self.OwnershipUnit.id,
            self.Channel.id,
            self.SourceGroup.id,
        ]]
        # Gọi import
        result = self.env['crm.lead'].with_context(import_file=True).load(fields, data)
        # Kiểm tra kết quả
        self.assertTrue(result['ids'], "Không có cơ hội nào được tạo khi import")
        self.assertTrue(self.School, "Không tìm thấy Trường")
        self.assertTrue(self.StatusCategory, "Không tìm thấy Nhóm trạng thái")
        self.assertTrue(self.StatusDetail, "Không tìm thấy TRạng thái chi tiết")
        self.assertTrue(self.OwnershipUnit, "Không tìm thấy Đơn vị sở hữu")
        self.assertTrue(self.Channel, "Không tìm thấy Kênh")
        self.assertTrue(self.SourceGroup, "Không tìm thấy Nguồn")

# Kiểm tra cơ hội trùng thắng hoặc thua khi import cơ hội
    def test_import_crm_lead_with_partner_dup(self):
        # Chuẩn bị dữ liệu
        fields = [
            'name_import',
            'th_import_phone',
            'th_import_email',
            'th_origin_id/.id',
            'th_status_group_id/.id',
            'th_status_detail_id/.id',
            'th_ownership_id/.id',
            'th_channel_id/.id',
            'th_source_group_id/.id',
        ]
        data = [[
            'Lien hẹ test import',
            '0452476743411',
            'test1@example.com',
            self.School.id,
            self.StatusCategory.id,
            self.StatusDetail.id,
            self.OwnershipUnit.id,
            self.Channel.id,
            self.SourceGroup.id,
        ]]
        value = {
            'name_import': 'Lien hẹ test import',
            'th_import_phone': '0452476743411',
            'th_import_email': 'test1@example.com',
            'th_origin_id': self.School.id,
            'th_status_group_id': self.StatusCategory.id,
            'th_status_detail_id': self.StatusDetail.id,
            'th_ownership_id': self.OwnershipUnit.id,
            'th_channel_id': self.Channel.id,
            'th_source_group_id': self.SourceGroup.id,
        }
        # tạo trước 1 lead để vào trùng
        lead_old = self.env['crm.lead'].with_context(import_file=True).create(value)
        # Gọi import
        result = self.env['crm.lead'].with_context(import_file=True).load(fields, data)
        # Kiểm tra kết quả
        self.assertTrue(result['ids'], "Không có cơ hội nào được tạo khi import")
        new_leads = self.env['crm.lead'].browse(result['ids'])
        for new_lead in new_leads:
            if new_lead and new_lead.th_is_a_duplicate_opportunity:
                self.assertFalse(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới đang bị trùng và thua')
            elif new_lead and not new_lead.th_is_a_duplicate_opportunity and (new_lead.th_duplicate_processed_lead or new_lead.th_duplicate_type == 'no_results'):
                self.assertTrue(new_lead.th_is_a_duplicate_opportunity, 'Cơ hội mới đang bị trùng và thắng')
        self.assertTrue(self.School, "Không tìm thấy Trường")
        self.assertTrue(self.StatusCategory, "Không tìm thấy Nhóm trạng thái")
        self.assertTrue(self.StatusDetail, "Không tìm thấy TRạng thái chi tiết")
        self.assertTrue(self.OwnershipUnit, "Không tìm thấy Đơn vị sở hữu")
        self.assertTrue(self.Channel, "Không tìm thấy Kênh")
        self.assertTrue(self.SourceGroup, "Không tìm thấy Nguồn")


