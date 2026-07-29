from odoo.tests.common import TransactionCase, tagged

@tagged('test_tuition_ticket_manual')
class TestTuitionTicketManual(TransactionCase):

    def setUp(self):
        super(TestTuitionTicketManual, self).setUp()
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

    def test_create_tuition_ticket_manual(self):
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
        tuition_ticket_manual = self.env['th.tuition.ticket'].with_context(is_manual_tuition_ticket=True).create({
            'th_care_schedule_date_from': tuition_period.th_start_date,
            'th_care_schedule_date_to': tuition_period.th_end_date,
            'th_tuition_period_id': tuition_period.id,
            'th_partner_id': self.student.id,
            'th_product_id': self.product.id,
            'th_semester': '1',
            'th_amount': 1000000,
            'th_quantity': 1,
        })
        # testcase phiếu thủ công k có sinh viên
        # tuition_ticket_manual_not_student = self.env['th.tuition.ticket'].with_context(is_manual_tuition_ticket=True).create({
        #     'th_care_schedule_date_from': tuition_period.th_start_date,
        #     'th_care_schedule_date_to': tuition_period.th_end_date,
        #     'th_tuition_period_id': tuition_period.id,
        #     # 'th_partner_id': self.student.id,
        #     'th_product_id': self.product.id,
        #     'th_semester': '1',
        #     'th_amount': 1000000,
        #     'th_quantity': 1,
        # })

        # testcase tạo phiếu thủ công không có sản phẩm
        # tuition_ticket_manual_not_product = self.env['th.tuition.ticket'].with_context(is_manual_tuition_ticket=True).create({
        #     'th_care_schedule_date_from': tuition_period.th_start_date,
        #     'th_care_schedule_date_to': tuition_period.th_end_date,
        #     'th_tuition_period_id': tuition_period.id,
        #     'th_partner_id': self.student.id,
        #     # 'th_product_id': self.product.id,
        #     'th_semester': '1',
        #     'th_amount': 1000000,
        #     'th_quantity': 1,
        # })

        # testcase tạo phiếu thủ công không có số lượng
        # tuition_ticket_manual_not_quantity = self.env['th.tuition.ticket'].with_context(is_manual_tuition_ticket=True).create({
        #     'th_care_schedule_date_from': tuition_period.th_start_date,
        #     'th_care_schedule_date_to': tuition_period.th_end_date,
        #     'th_tuition_period_id': tuition_period.id,
        #     'th_partner_id': self.student.id,
        #     'th_product_id': self.product.id,
        #     'th_semester': '1',
        #     'th_amount': 1000000,
        #     # 'th_quantity': 1,
        # })

        # testcase tạo phiếu thủ công không có giá
        # tuition_ticket_manual_not_amount = self.env['th.tuition.ticket'].with_context(is_manual_tuition_ticket=True).create({
        #     'th_care_schedule_date_from': tuition_period.th_start_date,
        #     'th_care_schedule_date_to': tuition_period.th_end_date,
        #     'th_tuition_period_id': tuition_period.id,
        #     'th_partner_id': self.student.id,
        #     'th_product_id': self.product.id,
        #     'th_semester': '1',
        #     # 'th_amount': 1000000,
        #     'th_quantity': 1,
        # })

        self.assertTrue(tuition_period.th_tuition_ticket_ids)
        self.assertEqual(tuition_ticket_manual.th_care_schedule_date_from.strftime("%Y-%m-%d"),"2024-09-01")
        self.assertTrue(tuition_ticket_manual.sale_order_ids.id)
