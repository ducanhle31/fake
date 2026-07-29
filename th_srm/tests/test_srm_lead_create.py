from odoo.tests.common import TransactionCase, tagged

@tagged('test_student')
class TestStudent(TransactionCase):

    def setUp(self):
        super(TestStudent, self).setUp()
        # Create a user for testing
        self.user = self.env['res.users'].create({
            'name': 'Test User',
            'login': 'test_user@example.com',
        })
        # Create a partner for the student
        self.partner = self.env['res.partner'].create({
            'name': 'Test Partner',
            'phone': '0000000011',
            'email': 'test_partner@example.com',
        })
        # Tạo user
        self.user1 = self.env['res.users'].create({
            'name': 'User 1',
            'login': 'user1@example.com',
        })
        self.user2 = self.env['res.users'].create({
            'name': 'User 2',
            'login': 'user2@example.com',
        })
        # Partner chung cho sinh viên
        self.partner = self.env['res.partner'].create({
            'name': 'Test Partner',
            'phone': '0999999999',
            'email': 'partner@example.com',
        })
        # Tạo sinh viên
        self.student1 = self.env['th.student'].create({
            'name': 'Student 1',
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU001',
        })
        self.student2 = self.env['th.student'].create({
            'name': 'Student 2',
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU002',
        })
        self.student3 = self.env['th.student'].create({
            'name': 'Student 3',
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU003',
        })
        self.students = self.student1 | self.student2 | self.student3

    def test_create_and_update_student(self):
        # Create a student record
        student = self.env['th.student'].create({
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU004',
            'th_user_id': self.user.id,
        })
        # Assert the student is created
        self.assertTrue(student.id, "Không tạo được bản ghi Sinh Viên")
        self.assertEqual(student.th_user_id.id, self.user.id, "Người Phụ Trách SRM không đúng")

        # Update the 'th_user_id' field
        new_user = self.env['res.users'].create({
            'name': 'New User',
            'login': 'new_user@example.com',
        })
        student.write({'th_user_id': new_user.id})

        # Assert the field is updated
        self.assertEqual(student.th_user_id.id, new_user.id, "Người Phụ Trách SRM không đúng sau khi cập nhật")

    def test_share_chance_individual(self):
        wizard = self.env['srm.assign.leads'].with_context(
            active_ids=self.students.ids,
            active_model='th.student',
            th_team_user='individual',
            user_id=[self.user1.id, self.user2.id],
        ).create({
            'th_team_user': 'individual',
            'th_user_id': [(6, 0, [self.user1.id, self.user2.id])]
        })

        wizard.action_share_the_chance()

        # Sau khi share, check round-robin phân user
        self.assertEqual(self.students[0].th_user_id.id, self.user1.id, "Student 1 chưa được gán đúng user")
        self.assertEqual(self.students[1].th_user_id.id, self.user2.id, "Student 2 chưa được gán đúng user")
        self.assertEqual(self.students[2].th_user_id.id, self.user1.id, "Student 3 chưa được gán đúng user")
