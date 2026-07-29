from odoo import models, fields, api


class HrEmployeePublic(models.Model):
    _inherit = ["hr.employee.public"]

    currency_id = fields.Many2one("res.currency",
                                  related="company_id.currency_id")
    th_email = fields.Char(string='Email AUM')
    th_email_personal = fields.Char(string='Email Cá nhân')
    parent_id = fields.Many2one(string="Quản lý trực tiếp")
    th_state = fields.Selection(string="Trạng thái của nhân viên",
                                related="employee_id.th_state")
    registration_number = fields.Char(string='Mã nhân viên')

    country_id = fields.Many2one('res.country',
                                 string='Quốc tịch')
    th_type_of_id = fields.Selection(string='Loại ID',
                                     related='employee_id.th_type_of_id')
    identification_id = fields.Char(string='Số ID')
    th_issued_date = fields.Date(string='Ngày cấp')
    th_place_of_issued = fields.Char(string='Nơi cấp')
    birthday = fields.Date(string='Ngày sinh')
    place_of_birth = fields.Char(string='Nơi sinh')
    gender = fields.Selection([('male', 'Nam'),
                               ('female', 'Nữ'),
                               ('other', 'Khác')],
                              string='Giới tính')
    th_occupation = fields.Char(string='Nghề nghiệp',
                                related='employee_id.th_occupation')
    th_employee_position_id = fields.Many2one('th.employee.position',
                                              string='Chức vụ nhân viên',
                                              related='employee_id.th_employee_position_id')

    th_tax_no = fields.Char('Mã số thuế')
    th_tax_code_issuance_date = fields.Date(string='Ngày cấp mã số thuế')
    th_tax_code_management_agency = fields.Char(string='Cơ quan quản lý mã số thuế')

    th_household_code = fields.Char(string='Mã hộ gia đình')
    th_place_of_origin = fields.Char(string='Nguyên quán')
    th_place_of_permanent_residence = fields.Char(string='Nơi đăng ký thường trú')
    th_current_address = fields.Char(string='Địa chỉ hiện tại')

    certificate = fields.Selection([('graduate', 'Tốt nghiệp'),
                                    ('bachelor', 'Cử nhân'),
                                    ('master', 'Thạc sĩ'),
                                    ('doctor', 'Tiến sĩ'),
                                    ('other', 'Khác')],
                                   string="Trình độ học vấn")
    study_field = fields.Char(string="Chuyên ngành")
    study_school = fields.Char(string="Trường học")

    emergency_contact = fields.Char(string="Tên liên hệ")
    th_emergency_rela = fields.Char('Mối quan hệ')
    emergency_phone = fields.Char(string="SĐT liên hệ")
    th_emergency_address = fields.Char('Địa chỉ')

    marital = fields.Selection([('single', 'Chưa kết hôn'),
                                ('married', 'Đã kết hôn'),
                                ('cohabitant', 'Đồng giới'),
                                ('widower', 'Góa'),
                                ('divorced', 'Ly hôn')],
                               string='Tình trạng hôn nhân')
    spouse_complete_name = fields.Char(string='Tên đầy đủ vợ/ chồng')
    spouse_birthdate = fields.Date(string='Ngày sinh vợ/ chồng')
    children = fields.Integer(string='Số người phụ thuộc')
    child_information = fields.One2many("children.employee",
                                        "th_child_information",
                                        string='Thông tin người phụ thuộc')

    th_qualifications = fields.One2many('th.qualifications',
                                        'th_employee_id',
                                        string='Thông tin bằng cấp')

    th_bank_ids = fields.One2many('res.partner.bank',
                                  'th_employee_id',
                                  string='Ngân hàng')

    th_joined_date = fields.Date(string="Ngày bắt đầu làm việc")
    th_employee_official_probationary_date = fields.Date(string="Ngày lên nhân viên thử việc")
    th_probation_end_date = fields.Date(string="Ngày kết thúc thử việc")
    th_employee_official_promotion_date = fields.Date(string="Ngày lên nhân viên chính thức")

    th_employee_category_id = fields.Many2one('hr.employee.category',
                                              string="Chức danh bổ nhiệm")
    department_id = fields.Many2one(string="Bộ phận")
    th_appointment_or_transfer_decision_ids = fields.Many2many(
        related="employee_id.th_appointment_or_transfer_decision_ids",
        string="Quyết định bổ nhiệm/điều chuyển")
    th_decision_date = fields.Date(string="Ngày ra quyết định")

    th_maternity_leave_type = fields.Selection(string="Phân loại nghỉ thai sản",
                                               related="employee_id.th_maternity_leave_type")
    th_pregnancy_notice_date = fields.Date(string="Ngày thông báo mang thai")
    th_expected_date_of_birth = fields.Date(string="Dự kiến sinh")
    th_gestational_age_weeks = fields.Integer(string="Tuổi thai (tuần)")

    th_number_of_months_off = fields.Integer(string="Số tháng được nghỉ")
    th_maternity_leave_start_date = fields.Date(string="Ngày bắt đầu nghỉ thai sản")
    th_maternity_leave_end_date = fields.Date(string="Ngày kết thúc nghỉ thai sản")
    th_insurance_reduce_from = fields.Date(string="Giảm bảo hiểm từ tháng")
    th_insurance_reduce_to = fields.Date(string="Giảm bảo hiểm đến tháng")

    th_number_of_postpartum_leave_days = fields.Integer(string="Số ngày nghỉ dưỡng sinh")
    th_postpartum_leave_from_date = fields.Date(string="Dưỡng sinh từ ngày")
    th_postpartum_leave_end_date = fields.Date(string="Dưỡng sinh đến ngày")

    th_return_work_date = fields.Date(string="Ngày đi làm lại")
    th_child_policy_until_date = fields.Date(string="Chế độ con nhỏ đến ngày")

    th_social_insurance_payment_start_date = fields.Date(string="Ngày bắt đầu đóng BHXH")
    th_social_insurance_number = fields.Char(string='Mã số BHXH')
    th_social_insurance_condition = fields.Char(string="Điều kiện hưởng BHXH")
    th_social_insurance_from_date = fields.Date(string="Hưởng BHXH từ ngày")
    th_social_insurance_to_date = fields.Date(string="Hưởng BHXH đến ngày")
    th_social_insurance_total_days = fields.Integer(string="Tổng ngày hưởng BHXH")


    th_curriculum_vitae_ids = fields.Many2many(related="employee_id.th_curriculum_vitae_ids",
                                               string="Sơ yếu lý lịch")
    th_citizen_identification_card_ids = fields.Many2many(related="employee_id.th_citizen_identification_card_ids",
                                                          string="CCCD/CMND/Hộ chiếu")
    th_diploma_ids = fields.Many2many(related="employee_id.th_diploma_ids",
                                      string="Bằng tốt nghiệp")
    th_health_certificate_ids = fields.Many2many(related="employee_id.th_health_certificate_ids",
                                                 string="Giấy khám sức khỏe")
    th_profile_status = fields.Selection(related="employee_id.th_profile_status",
                                         string="Tình trạng hồ sơ")
    th_is_allowed_employee = fields.Boolean(string='Nhân viên được phép xem',
                                            compute='th_compute_is_allowed_employee')
    th_is_allowed_manager = fields.Boolean(string='Quản lý được phép xem',
                                           compute='th_compute_is_allowed_manager')

    @api.depends('employee_id')
    def th_compute_is_allowed_employee(self):
        current_user = self.env.user
        for record in self:
            if record.employee_id and record.employee_id.user_id == current_user:
                record.th_is_allowed_employee = True
            else:
                record.th_is_allowed_employee = False

    @api.depends('employee_id')
    def th_compute_is_allowed_manager(self):
        current_user_employee = self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)
        for record in self:
            allow = False
            if current_user_employee and record.employee_id:
                is_subordinate = self.env['hr.employee'].search_count([
                    ('id', '=', record.employee_id.id),
                    ('id', 'child_of', current_user_employee.id)
                ])
                if is_subordinate > 0:
                    allow = True
            record.th_is_allowed_manager = allow
