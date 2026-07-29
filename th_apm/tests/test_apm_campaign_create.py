from odoo.tests.common import TransactionCase
from odoo import fields
from odoo.tests import tagged
from odoo.exceptions import ValidationError, UserError
# 
# python odoo-bin -c odoo.conf -d <database> --test-enable --test-tags apm_campaign_create --stop-after-init
# 

@tagged('apm_test_all','apm_campaign_create')
class TestApmCampaignCreate(TransactionCase):
    """
    Test cases cho chức năng tạo mới chiến dịch APM và tạo cơ hội tự động
    Kiểm thử theo testcase: Kiểm tra tạo chiến dịch và tự động tạo cơ hội
    - Kết quả mong đợi: Chiến dịch được tạo thành công và cơ hội được tự động tạo theo số lượng cấu hình
    - Dữ liệu kiểm tra: Có quyền truy cập module APM và dữ liệu cấu hình cần thiết
    """
    
    @classmethod
    def setUpClass(cls):
        """Thiết lập dữ liệu test ban đầu"""
        super().setUpClass()
        
        # Tạo module APM
        cls.apm_module = cls.env.ref('th_setup_parameters.th_apm_module')
        
        # Tạo dòng sản phẩm
        cls.origin_vmc = cls.env.ref('th_setup_parameters.th_origin_vmc', raise_if_not_found=False)
        if not cls.origin_vmc:
            cls.origin_vmc = cls.env['th.origin'].create({
                'name': 'VMC',
                'th_code': 'VMC',
                'th_use_duplicate_check': True,
            })
        
        # Tạo kênh thông tin
        cls.channel = cls.env['th.info.channel'].create({
            'name': 'Test Channel',
        })
        
        # Tạo đơn vị sở hữu
        cls.ownership_unit = cls.env['th.ownership.unit'].create({
            'name': 'AUM',
            'th_code': 'AUM',
            'th_type': 'aum',
        })
        
        # Tạo nhóm trạng thái
        cls.status_category = cls.env.ref('th_apm.th_no_process_category', raise_if_not_found=False)
        if not cls.status_category:
            cls.status_category = cls.env['th.status.category'].create({
                'name': 'Chưa xử lý',
                'th_type': 'apm',
                'th_categ_after_sale': False,
            })
        
        # Tạo trạng thái chi tiết
        cls.status_detail = cls.env.ref('th_apm.th_no_process_detail', raise_if_not_found=False)
        if not cls.status_detail:
            cls.status_detail = cls.env['th.status.detail'].create({
                'name': 'Chưa xử lý',
                'th_status_category_id': cls.status_category.id,
            })
        
        # Tìm hoặc tạo mối quan hệ (stage)
        cls.stage = cls.env['th.apm.level'].search([('th_first_status', '=', True)], limit=1)
        if not cls.stage:
            cls.stage = cls.env['th.apm.level'].create({
                'name': 'L1 - Khách hàng tiềm năng',
                'th_first_status': True,
                'th_origin_ids': [(6, 0, [cls.origin_vmc.id])],
            })
        
        # Liên kết status detail với stage
        cls.status_detail.write({
            'th_apm_level_ids': [(6, 0, [cls.stage.id])]
        })
        
        # Tạo nhóm sản phẩm
        cls.product_category = cls.env['product.category'].create({
            'name': 'Test Product Category',
            'th_module_ids': [(6, 0, [cls.apm_module.id])],
            'th_origin_ids': [(6, 0, [cls.origin_vmc.id])],
        })
        
        # Tạo sản phẩm
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product',
            'categ_id': cls.product_category.id,
            'sale_ok': True,
            'list_price': 1000000,
        })
        
        # Tạo user có quyền quản lý chiến dịch
        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test Campaign Manager',
            'login': 'test_campaign_manager@test.com',
            'email': 'test_campaign_manager@test.com',
            'groups_id': [(6, 0, [
                cls.env.ref('th_apm.group_apm_leader').id,
                cls.env.ref('base.group_user').id,
            ])],
        })
        
        # Tạo user member để gán vào vòng chia
        cls.user_member1 = cls.env['res.users'].create({
            'name': 'Test Member 1',
            'login': 'test_member1@test.com',
            'email': 'test_member1@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_user').id])],
        })
        
        cls.user_member2 = cls.env['res.users'].create({
            'name': 'Test Member 2',
            'login': 'test_member2@test.com',
            'email': 'test_member2@test.com',
            'groups_id': [(6, 0, [cls.env.ref('th_apm.group_apm_user').id])],
        })
        
        # Tạo vòng chia APM
        cls.apm_dividing_ring = cls.env['th.apm.dividing.ring'].create({
            'name': 'Vòng chia Test',
            'th_origin_id': cls.origin_vmc.id,
            'th_is_opportunity_dividing': True,
            'th_user_ids': [(6, 0, [cls.user_member1.id, cls.user_member2.id])],
        })
    
    def test_01_create_campaign_with_auto_opportunities(self):
        """
        TC01.1: Kiểm tra tạo chiến dịch với tự động tạo cơ hội
        
        Dữ liệu đầu vào:
        - Tên chiến dịch: Test Campaign Auto Create
        - Cách chia: Tự động
        - Không tạo cơ hội: False
        - Số cơ hội cần tạo: 5
        - Dòng sản phẩm: VMC
        - Vòng chia: Vòng chia Test
        
        Kết quả mong đợi:
        - Chiến dịch được tạo thành công
        - Sau khi duyệt, có 5 cơ hội được tạo tự động
        - Các cơ hội được phân công cho user trong vòng chia
        - Các cơ hội có đầy đủ thông tin từ chiến dịch
        """
        partners = []
        for i in range(5):
            partner = self.env['res.partner'].create({
                'name': f'Test Partner {i+1}',
                'phone': f'090000000{i}',
                'email': f'testpartner{i+1}@example.com',
                'th_module_ids': [(6, 0, [self.apm_module.id])],
            })
            # Tạo contact trait để partner được tính vào th_number_contact
            self.env['th.apm.contact.trait'].create({
                'th_partner_id': partner.id,
                'th_origin_id': self.origin_vmc.id,
                'th_apm_trait_id': False,  
            })
            partners.append(partner)
        
        campaign_data = {
            'name': 'Test Campaign Auto Create',  
            'th_divide': 'automatic', 
            'is_no_lead': False, 
            'qty': 5,  
            'th_origin_id': self.origin_vmc.id,  
            'th_product_category_id': self.product_category.id,
            'th_product_ids': [(6, 0, [self.product.id])],
            'th_apm_divide_ring_ids': [(6, 0, [self.apm_dividing_ring.id])],
        }
        
        # Tạo chiến dịch với user có quyền
        campaign = self.env['th.apm.campaign'].with_user(self.user_manager).create(campaign_data)
        
        # Kiểm tra chiến dịch được tạo thành công
        self.assertTrue(campaign.exists(), "Chiến dịch phải được tạo thành công")
        self.assertEqual(campaign.name, 'Test Campaign Auto Create', "Tên chiến dịch phải đúng")
        self.assertEqual(campaign.th_divide, 'automatic', "Cách chia phải là tự động")
        self.assertFalse(campaign.is_no_lead, "Không tạo cơ hội phải là False")
        self.assertEqual(campaign.qty, 5, "Số cơ hội cần tạo phải là 5")
        self.assertEqual(campaign.th_origin_id.id, self.origin_vmc.id, "Dòng sản phẩm phải đúng")
        self.assertEqual(campaign.state, 'draft', "Trạng thái ban đầu phải là nháp")
        
        # Kiểm tra th_number_contact phải >= qty để pass validation
        self.assertGreaterEqual(campaign.th_number_contact, 5, 
                               f"Số liên hệ tìm được ({campaign.th_number_contact}) phải >= số cơ hội cần tạo (5)")
        
        # Kiểm tra chưa có cơ hội nào được tạo
        opportunities_before = self.env['th.apm'].search([
            ('th_campaign_id', '=', campaign.id)
        ])
        self.assertEqual(len(opportunities_before), 0, "Chưa có cơ hội nào được tạo khi ở trạng thái nháp")
        
        campaign.with_user(self.user_manager).write({'state': 'pending'})
        self.assertEqual(campaign.state, 'pending', "Trạng thái phải chuyển sang chờ duyệt")

        # Duyệt chiến dịch để tạo cơ hội tự động
        campaign.with_user(self.user_manager).action_approved()
        self.assertEqual(campaign.state, 'approve', "Trạng thái phải chuyển sang đã duyệt")

        # Kiểm tra cơ hội được tạo tự động
        opportunities = self.env['th.apm'].search([
            ('th_campaign_id', '=', campaign.id)
        ])
        
        # Kiểm tra số lượng cơ hội được tạo
        self.assertEqual(len(opportunities), 5, 
                        f"Phải có đúng 5 cơ hội được tạo, nhưng có {len(opportunities)}")

        # Kiểm tra từng cơ hội được tạo
        for opportunity in opportunities:
            # Kiểm tra thông tin cơ bản
            self.assertTrue(opportunity.exists(), "Cơ hội phải tồn tại")
            self.assertEqual(opportunity.th_campaign_id.id, campaign.id, 
                           "Cơ hội phải thuộc chiến dịch vừa tạo")
            self.assertEqual(opportunity.th_origin_id.id, self.origin_vmc.id,
                           "Cơ hội phải có dòng sản phẩm từ chiến dịch")
            
            # Kiểm tra người chăm sóc được gán từ vòng chia
            self.assertTrue(opportunity.th_user_id, "Cơ hội phải được gán người chăm sóc")
            self.assertIn(opportunity.th_user_id.id, 
                         [self.user_member1.id, self.user_member2.id],
                         "Người chăm sóc phải thuộc vòng chia")
            
            # Kiểm tra vòng chia được gán
            self.assertEqual(opportunity.th_apm_dividing_ring_id.id, 
                           self.apm_dividing_ring.id,
                           "Vòng chia phải được gán đúng")
            
            # Kiểm tra trạng thái mặc định
            self.assertTrue(opportunity.th_stage_id, "Cơ hội phải có mối quan hệ")
            self.assertTrue(opportunity.th_status_category_id, "Cơ hội phải có nhóm trạng thái")
            self.assertTrue(opportunity.th_status_detail_id, "Cơ hội phải có trạng thái chi tiết")
        
    
    
    