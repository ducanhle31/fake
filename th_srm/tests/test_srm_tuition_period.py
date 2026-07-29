from odoo.tests.common import TransactionCase, tagged

@tagged('test_tuition_period')
class TestTuitionPeriod(TransactionCase):

    def setUp(self):
        super(TestTuitionPeriod, self).setUp()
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
        # Tạo sản phẩm học phí
        self.product = self.env['product.product'].create({
            'name': 'Học phí kỳ I',
        })
        self.student = self.env['th.student'].create({
            'th_partner_id': self.partner.id,
            'th_student_code': 'STU004',
            'th_user_id': self.user.id,
        })

    def test_create_tuition_period(self):
        # Tạo sinh viên

        tuition_period = self.env['th.tuition.period'].create({
            'name': 'Đợt thu học phí 2024-2025',
            'th_start_date': '2024-09-01',
            'th_end_date': '2025-06-30',
            'th_user_id': self.user.id,
            'th_list_student_in_tuition_period_ids': [
                (0, 0, {
                    'th_student_id': self.student.id,
                    'th_code': self.student.th_student_code,
                    'th_identifier_code': 'ID001',
                    'th_class': '10A1',
                    'th_product_id': self.product.id,
                    'th_quantity': 1,
                    'th_uom': 'buổi',
                    'th_amount': 1000000,
                    'th_semester': 'HK1',
                    'th_caregiver': self.env.user.partner_id.id,
                    'th_credit_unit_price': 500000,
                })
            ]
        })
        tuition_period.action_create_tuition_ticket()

        # Case lỗi tạo đợt học phí không có sinh viên
        tuition_period_not_student = self.env['th.tuition.period'].create({
            'name': 'Đợt thu học phí 2024-2025',
            'th_start_date': '2024-09-01',
            'th_end_date': '2025-06-30',
            'th_user_id': self.user.id,
        })
        tuition_period_not_student.action_create_tuition_ticket()

        # Assert lại kết quả
        self.assertTrue(tuition_period.id)
        self.assertEqual(tuition_period.name, 'Đợt thu học phí 2024-2025')
        self.assertEqual(tuition_period.th_status, 'posted')
