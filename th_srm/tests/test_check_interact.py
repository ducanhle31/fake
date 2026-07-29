from odoo.tests import common, tagged
from odoo import fields


@tagged('test_check_interact')
class TestCheckInteractWizard(common.TransactionCase):

    def setUp(self):
        super().setUp()
        # === Tạo dữ liệu mẫu ===
        # Users
        self.user_leader = self.env['res.users'].create({
            'name': 'Test User',
            'login': 'test_user@example.com',
        })

        self.user_member = self.env['res.users'].create({
            'name': 'Member A',
            'login': 'member_a@example.com',
        })

        # Create a partner for the student
        self.partner = self.env['res.partner'].create({
            'name': 'Test Partner',
            'phone': '0000000011',
            'email': 'test_partner@example.com',
        })

        # Student
        self.student = self.env['th.student'].create({
            'name': 'Student A',
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU001',
        })

        # Lognotes
        self.lognote_1 = self.env['mail.message'].create({
            'model': 'th.student',
            'res_id': self.student.id,
            'message_type': 'comment',
            'body': 'Ghi chú của Member A',
            'create_uid': self.user_member.id,
        })

        self.lognote_2 = self.env['mail.message'].create({
            'model': 'th.student',
            'res_id': self.student.id,
            'message_type': 'comment',
            'body': 'Ghi chú khác của Leader A',
            'create_uid': self.user_leader.id,
        })



    def test_action_open_srm_lognote_list_by_individual(self):
        """Kiểm tra domain khi check theo cá nhân"""
        wizard = self.env['th.check.all.interact.wizard'].create({
            'th_team_user': 'individual',
            'th_srm_user_id': self.user_member.id,
        })

        action = wizard.action_open_srm_lognote_list()
        domain = action.get('domain')

        self.assertIn(('create_uid', '=', self.user_member.id), domain)
        self.assertIn(('message_type', '=', 'comment'), domain)
        self.assertIn(('model', '=', 'th.student'), domain)

    def test_action_open_srm_lognote_list_with_keyword(self):
        """Kiểm tra domain khi lọc theo từ khóa"""
        wizard = self.env['th.check.all.interact.wizard'].create({
            'th_team_user': 'individual',
            'th_srm_user_id': self.user_member.id,
            'th_keyword': 'Ghi chú',
        })

        action = wizard.action_open_srm_lognote_list()
        domain = action.get('domain')

        self.assertIn(('body', 'ilike', 'Ghi chú'), domain)
