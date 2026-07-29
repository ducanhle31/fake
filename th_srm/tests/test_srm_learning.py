from odoo.tests.common import TransactionCase, tagged
from datetime import date


@tagged('test_learning')
class TestLearning(TransactionCase):

    def setUp(self):
        super(TestLearning, self).setUp()
        # Tạo user test
        self.user = self.env['res.users'].create({
            'name': 'User Test',
            'login': 'user_test@example.com',
        })
        self.user2 = self.env['res.users'].create({
            'name': 'User Test2',
            'login': 'user_test2@example.com',
        })
        # Tạo partner
        self.partner = self.env['res.partner'].create({
            'name': 'Sinh viên test partner',
            'email': 'student@example.com',
            'phone': '05454848282',
        })
        # Tạo module
        self.module = self.env['therp.module'].create({
            'name': 'srm',
        })
        # Tạo trường
        self.origin = self.env['th.origin'].create({
            'name': 'Trường Đại học Test',
            'th_code': 'test',
            'th_module_ids': self.module
        })
        # Tạo loại phiếu
        self.ballot_type = self.env['th.ballot.type'].create({
            'name': 'Loại phiếu test'
        })
        # Tạo sinh viên
        self.student = self.env['th.student'].create({
            'name': 'Sinh viên test',
            'th_partner_id': self.partner.id,
            'th_partner_email': 'student@example.com',
            'th_partner_phone': '062895858',
            'th_origin_id': self.origin.id,
            'th_code': 'ST001',
            'th_student_code': 'SV001',
            'th_class': 'K2025',
            'th_status': 'on_learning',
        })

        # Tạo đợt học tập
        self.learning_period = self.env['th.learning.period'].create({
            'name': 'Đợt chăm sóc học tập 2025',
            'th_user_id': self.user.id,
            'th_origin_id': self.origin.id,
            'th_start_date': date(2025, 9, 1),
            'th_end_date': date(2025, 9, 30),
            'th_ballot_type': self.ballot_type.id,
            'th_list_student_selected': [(6, 0, [self.student.id])],
            'th_team_user': 'individual',
            'th_individual_id': self.user2.id,
        })

    def test_create_learning_ticket(self):
        # Tạo đợt học tập
        learning_period = self.env['th.learning.period'].create({
            'name': 'Đợt chăm sóc học tập 2025',
            'th_user_id': self.user.id,
            'th_origin_id': self.origin.id,
            'th_start_date': date(2025, 9, 1),
            'th_end_date': date(2025, 9, 30),
            'th_ballot_type': self.ballot_type.id,
            'th_list_student_selected': [(6, 0, [self.student.id])],
            'th_team_user': 'individual',
            'th_individual_id': self.user2.id,
        })
        """Test tạo phiếu học tập từ đợt học tập"""
        learning_period.action_create_learning_ticket()

        # Tạo đợt học tập không có các trường bắt buộc
        # learning_period_not_field_required = self.env['th.learning.period'].create({
        #     # 'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     # 'th_origin_id': self.origin.id,
        #     # 'th_start_date': date(2025, 9, 1),
        #     # 'th_end_date': date(2025, 9, 30),
        #     # 'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     # 'th_team_user': 'individual',
        #     # 'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập không có tên đợt
        # learning_period_not_name = self.env['th.learning.period'].create({
        #     # 'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     'th_origin_id': self.origin.id,
        #     'th_start_date': date(2025, 9, 1),
        #     'th_end_date': date(2025, 9, 30),
        #     'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     'th_team_user': 'individual',
        #     'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập bỏ trống ngày chăm sóc
        # learning_period_not_date_care = self.env['th.learning.period'].create({
        #     'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     'th_origin_id': self.origin.id,
        #     # 'th_start_date': date(2025, 9, 1),
        #     # 'th_end_date': date(2025, 9, 30),
        #     'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     'th_team_user': 'individual',
        #     'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập ngày sau nhỏ hơn ngày trước
        # learning_period_error_date = self.env['th.learning.period'].create({
        #     'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     'th_origin_id': self.origin.id,
        #     'th_end_date': date(2025, 9, 1),
        #     'th_start_date': date(2025, 9, 30),
        #     'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     'th_team_user': 'individual',
        #     'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập trống loại phiếu
        # learning_period = self.env['th.learning.period'].create({
        #     'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     'th_origin_id': self.origin.id,
        #     'th_start_date': date(2025, 9, 1),
        #     'th_end_date': date(2025, 9, 30),
        #     # 'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     'th_team_user': 'individual',
        #     'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập không có trường
        # learning_period = self.env['th.learning.period'].create({
        #     'name': 'Đợt chăm sóc học tập 2025',
        #     'th_user_id': self.user.id,
        #     # 'th_origin_id': self.origin.id,
        #     'th_start_date': date(2025, 9, 1),
        #     'th_end_date': date(2025, 9, 30),
        #     'th_ballot_type': self.ballot_type.id,
        #     'th_list_student_selected': [(6, 0, [self.student.id])],
        #     'th_team_user': 'individual',
        #     'th_individual_id': self.user2.id,
        # })

        # Tạo đợt học tập không chọn sinh viên
        learning_period_not_student = self.env['th.learning.period'].create({
            'name': 'Đợt chăm sóc học tập 2025',
            'th_user_id': self.user.id,
            'th_origin_id': self.origin.id,
            'th_start_date': date(2025, 9, 1),
            'th_end_date': date(2025, 9, 30),
            'th_ballot_type': self.ballot_type.id,
            # 'th_list_student_selected': [(6, 0, [self.student.id])],
            'th_team_user': 'individual',
            'th_individual_id': self.user2.id,
        })

        tickets = self.env['th.learning.ticket'].search([('th_learning_period_id', '=', learning_period.id)])
        self.assertEqual(len(tickets), 1, "Phải tạo được 1 phiếu học tập")
        self.assertEqual(learning_period.th_status, 'created_ticket')
        self.assertEqual(learning_period_not_student.th_status, 'draft')
        self.assertFalse(learning_period_not_student.th_learning_ticket_ids.id)
