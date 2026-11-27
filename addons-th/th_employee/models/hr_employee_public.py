from odoo import models, fields, api
from odoo.osv import expression

# Nhóm trường nhạy cảm cấp Quản lý: chỉ chính nhân viên đó, quản lý cấp trên (child_of)
# hoặc nhân sự HR (hr.group_hr_user) mới được xem/tìm kiếm.
_TH_MANAGER_FIELDS = (
    'work_phone', 'work_email', 'th_email', 'th_email_personal',
    'th_state', 'registration_number',
    # Nhận dạng
    'country_id', 'th_type_of_id', 'identification_id', 'th_issued_date',
    'th_place_of_issued', 'birthday', 'place_of_birth', 'gender', 'th_occupation',
    # Liên hệ khẩn cấp
    'emergency_contact', 'th_emergency_rela', 'emergency_phone', 'th_emergency_address',
    # Quá trình công tác
    'th_joined_date', 'th_employee_official_probationary_date', 'th_probation_end_date',
    'th_employee_official_promotion_date', 'th_employee_category_id',
    'th_decision_date',
)

# Nhóm trường nhạy cảm cấp Cá nhân: chỉ chính nhân viên đó hoặc nhân sự HR mới được xem/tìm kiếm.
_TH_SELF_FIELDS = (
    # Thuế
    'th_tax_no', 'th_tax_code_issuance_date', 'th_tax_code_management_agency',
    # Địa chỉ
    'th_household_code', 'th_place_of_origin', 'th_place_of_permanent_residence',
    'th_current_address',
    # Trình độ
    'certificate', 'study_field', 'study_school',
    # Gia đình / người phụ thuộc
    'marital', 'spouse_complete_name', 'spouse_birthdate', 'children', 'child_information',
    # Bằng cấp, ngân hàng
    'th_qualifications', 'th_bank_ids',
    # Thai sản
    'th_maternity_leave_type', 'th_pregnancy_notice_date', 'th_expected_date_of_birth',
    'th_gestational_age_weeks', 'th_number_of_months_off', 'th_maternity_leave_start_date',
    'th_maternity_leave_end_date', 'th_insurance_reduce_from', 'th_insurance_reduce_to',
    'th_number_of_postpartum_leave_days', 'th_postpartum_leave_from_date',
    'th_postpartum_leave_end_date', 'th_return_work_date', 'th_child_policy_until_date',
    # BHXH
    'th_social_insurance_payment_start_date', 'th_social_insurance_number',
    'th_social_insurance_condition', 'th_social_insurance_from_date',
    'th_social_insurance_to_date', 'th_social_insurance_total_days',
    # Hồ sơ nhân sự
    'th_profile_status',
)

# Nhóm trường đính kèm ir.attachment: chỉ trả dữ liệu cho HR / sudo()
_TH_HR_ONLY_FIELDS = (
    'th_appointment_or_transfer_decision_ids',
    'th_curriculum_vitae_ids',
    'th_citizen_identification_card_ids',
    'th_diploma_ids',
    'th_health_certificate_ids',
)

def _th_search(fname):
    """Tạo hàm search động cho từng trường nhạy cảm trên hr.employee.public,
    giới hạn phạm vi tìm kiếm đúng theo tập bản ghi mà user hiện tại được phép xem."""
    def _search(self, operator, value):
        return self._th_search_sensitive_field(fname, operator, value)
    return _search


def _th_employee_selection(fname):
    """Lấy danh sách selection động từ trường tương ứng trên hr.employee
    (thay thế cho related=... để tránh related mặc định chạy với compute_sudo=True)."""
    def _selection(self):
        return self.env['hr.employee']._fields[fname]._description_selection(self.env)
    return _selection


class HrEmployeePublic(models.Model):
    _inherit = ["hr.employee.public"]

    currency_id = fields.Many2one("res.currency",
                                  related="company_id.currency_id")
    work_phone = fields.Char(compute='_th_compute_sensitive_fields', search=_th_search('work_phone'),
                             store=False, compute_sudo=False, readonly=True)
    work_email = fields.Char(compute='_th_compute_sensitive_fields', search=_th_search('work_email'),
                             store=False, compute_sudo=False, inverse=False, readonly=True)
    th_email = fields.Char(string='Email AUM',
                           compute='_th_compute_sensitive_fields', search=_th_search('th_email'))
    th_email_personal = fields.Char(string='Email Cá nhân',
                                    compute='_th_compute_sensitive_fields', search=_th_search('th_email_personal'))
    parent_id = fields.Many2one(string="Quản lý trực tiếp")
    th_state = fields.Selection(selection=_th_employee_selection('th_state'),
                                string="Trạng thái của nhân viên",
                                compute='_th_compute_sensitive_fields', search=_th_search('th_state'))
    registration_number = fields.Char(string='Mã nhân viên',
                                      compute='_th_compute_sensitive_fields', search=_th_search('registration_number'))

    country_id = fields.Many2one('res.country',
                                 string='Quốc tịch',
                                 compute='_th_compute_sensitive_fields', search=_th_search('country_id'))
    th_type_of_id = fields.Selection(selection=_th_employee_selection('th_type_of_id'),
                                     string='Loại ID',
                                     compute='_th_compute_sensitive_fields', search=_th_search('th_type_of_id'))
    identification_id = fields.Char(string='Số ID',
                                    compute='_th_compute_sensitive_fields', search=_th_search('identification_id'))
    th_issued_date = fields.Date(string='Ngày cấp',
                                 compute='_th_compute_sensitive_fields', search=_th_search('th_issued_date'))
    th_place_of_issued = fields.Char(string='Nơi cấp',
                                     compute='_th_compute_sensitive_fields', search=_th_search('th_place_of_issued'))
    birthday = fields.Date(string='Ngày sinh',
                           compute='_th_compute_sensitive_fields', search=_th_search('birthday'))
    place_of_birth = fields.Char(string='Nơi sinh',
                                 compute='_th_compute_sensitive_fields', search=_th_search('place_of_birth'))
    gender = fields.Selection([('male', 'Nam'),
                               ('female', 'Nữ'),
                               ('other', 'Khác')],
                              string='Giới tính',
                              compute='_th_compute_sensitive_fields', search=_th_search('gender'))
    th_occupation = fields.Char(string='Nghề nghiệp',
                                compute='_th_compute_sensitive_fields', search=_th_search('th_occupation'))
    th_employee_position_id = fields.Many2one('th.employee.position',
                                              string='Chức vụ nhân viên',
                                              related='employee_id.th_employee_position_id')

    th_tax_no = fields.Char('Mã số thuế',
                            compute='_th_compute_sensitive_fields', search=_th_search('th_tax_no'))
    th_tax_code_issuance_date = fields.Date(string='Ngày cấp mã số thuế',
                                            compute='_th_compute_sensitive_fields',
                                            search=_th_search('th_tax_code_issuance_date'))
    th_tax_code_management_agency = fields.Char(string='Cơ quan quản lý mã số thuế',
                                                compute='_th_compute_sensitive_fields',
                                                search=_th_search('th_tax_code_management_agency'))

    th_household_code = fields.Char(string='Mã hộ gia đình',
                                    compute='_th_compute_sensitive_fields', search=_th_search('th_household_code'))
    th_place_of_origin = fields.Char(string='Nguyên quán',
                                     compute='_th_compute_sensitive_fields', search=_th_search('th_place_of_origin'))
    th_place_of_permanent_residence = fields.Char(string='Nơi đăng ký thường trú',
                                                  compute='_th_compute_sensitive_fields',
                                                  search=_th_search('th_place_of_permanent_residence'))
    th_current_address = fields.Char(string='Địa chỉ hiện tại',
                                     compute='_th_compute_sensitive_fields', search=_th_search('th_current_address'))

    certificate = fields.Selection([('graduate', 'Tốt nghiệp'),
                                    ('bachelor', 'Cử nhân'),
                                    ('master', 'Thạc sĩ'),
                                    ('doctor', 'Tiến sĩ'),
                                    ('other', 'Khác')],
                                   string="Trình độ học vấn",
                                   compute='_th_compute_sensitive_fields', search=_th_search('certificate'))
    study_field = fields.Char(string="Chuyên ngành",
                              compute='_th_compute_sensitive_fields', search=_th_search('study_field'))
    study_school = fields.Char(string="Trường học",
                               compute='_th_compute_sensitive_fields', search=_th_search('study_school'))

    emergency_contact = fields.Char(string="Tên liên hệ",
                                    compute='_th_compute_sensitive_fields', search=_th_search('emergency_contact'))
    th_emergency_rela = fields.Char('Mối quan hệ',
                                    compute='_th_compute_sensitive_fields', search=_th_search('th_emergency_rela'))
    emergency_phone = fields.Char(string="SĐT liên hệ",
                                  compute='_th_compute_sensitive_fields', search=_th_search('emergency_phone'))
    th_emergency_address = fields.Char('Địa chỉ',
                                       compute='_th_compute_sensitive_fields', search=_th_search('th_emergency_address'))

    marital = fields.Selection([('single', 'Chưa kết hôn'),
                                ('married', 'Đã kết hôn'),
                                ('cohabitant', 'Đồng giới'),
                                ('widower', 'Góa'),
                                ('divorced', 'Ly hôn')],
                               string='Tình trạng hôn nhân',
                               compute='_th_compute_sensitive_fields', search=_th_search('marital'))
    spouse_complete_name = fields.Char(string='Tên đầy đủ vợ/ chồng',
                                       compute='_th_compute_sensitive_fields', search=_th_search('spouse_complete_name'))
    spouse_birthdate = fields.Date(string='Ngày sinh vợ/ chồng',
                                   compute='_th_compute_sensitive_fields', search=_th_search('spouse_birthdate'))
    children = fields.Integer(string='Số người phụ thuộc',
                              compute='_th_compute_sensitive_fields')
    child_information = fields.One2many("children.employee",
                                        "th_child_information",
                                        string='Thông tin người phụ thuộc',
                                        compute='_th_compute_sensitive_fields', search=_th_search('child_information'))

    th_qualifications = fields.One2many('th.qualifications',
                                        'th_employee_id',
                                        string='Thông tin bằng cấp',
                                        compute='_th_compute_sensitive_fields', search=_th_search('th_qualifications'))

    th_bank_ids = fields.One2many('res.partner.bank',
                                  'th_employee_id',
                                  string='Ngân hàng',
                                  compute='_th_compute_sensitive_fields', search=_th_search('th_bank_ids'))

    th_joined_date = fields.Date(string="Ngày bắt đầu làm việc",
                                 compute='_th_compute_sensitive_fields', search=_th_search('th_joined_date'))
    th_employee_official_probationary_date = fields.Date(string="Ngày lên nhân viên thử việc",
                                                         compute='_th_compute_sensitive_fields',
                                                         search=_th_search('th_employee_official_probationary_date'))
    th_probation_end_date = fields.Date(string="Ngày kết thúc thử việc",
                                        compute='_th_compute_sensitive_fields', search=_th_search('th_probation_end_date'))
    th_employee_official_promotion_date = fields.Date(string="Ngày lên nhân viên chính thức",
                                                      compute='_th_compute_sensitive_fields',
                                                      search=_th_search('th_employee_official_promotion_date'))

    th_employee_category_id = fields.Many2one('hr.employee.category',
                                              string="Chức danh bổ nhiệm",
                                              compute='_th_compute_sensitive_fields',
                                              search=_th_search('th_employee_category_id'))
    department_id = fields.Many2one(string="Bộ phận")
    th_appointment_or_transfer_decision_ids = fields.Many2many(
        'ir.attachment',
        string="Quyết định bổ nhiệm/điều chuyển",
        compute='_th_compute_sensitive_fields', search=_th_search('th_appointment_or_transfer_decision_ids'))
    th_decision_date = fields.Date(string="Ngày ra quyết định",
                                   compute='_th_compute_sensitive_fields', search=_th_search('th_decision_date'))

    th_maternity_leave_type = fields.Selection(selection=_th_employee_selection('th_maternity_leave_type'),
                                               string="Phân loại nghỉ thai sản",
                                               compute='_th_compute_sensitive_fields',
                                               search=_th_search('th_maternity_leave_type'))
    th_pregnancy_notice_date = fields.Date(string="Ngày thông báo mang thai",
                                           compute='_th_compute_sensitive_fields', search=_th_search('th_pregnancy_notice_date'))
    th_expected_date_of_birth = fields.Date(string="Dự kiến sinh",
                                            compute='_th_compute_sensitive_fields', search=_th_search('th_expected_date_of_birth'))
    th_gestational_age_weeks = fields.Integer(string="Tuổi thai (tuần)",
                                              compute='_th_compute_sensitive_fields', search=_th_search('th_gestational_age_weeks'))

    th_number_of_months_off = fields.Integer(string="Số tháng được nghỉ",
                                             compute='_th_compute_sensitive_fields', search=_th_search('th_number_of_months_off'))
    th_maternity_leave_start_date = fields.Date(string="Ngày bắt đầu nghỉ thai sản",
                                                compute='_th_compute_sensitive_fields',
                                                search=_th_search('th_maternity_leave_start_date'))
    th_maternity_leave_end_date = fields.Date(string="Ngày kết thúc nghỉ thai sản",
                                              compute='_th_compute_sensitive_fields',
                                              search=_th_search('th_maternity_leave_end_date'))
    th_insurance_reduce_from = fields.Date(string="Giảm bảo hiểm từ tháng",
                                           compute='_th_compute_sensitive_fields', search=_th_search('th_insurance_reduce_from'))
    th_insurance_reduce_to = fields.Date(string="Giảm bảo hiểm đến tháng",
                                         compute='_th_compute_sensitive_fields', search=_th_search('th_insurance_reduce_to'))

    th_number_of_postpartum_leave_days = fields.Integer(string="Số ngày nghỉ dưỡng sinh",
                                                        compute='_th_compute_sensitive_fields',
                                                        search=_th_search('th_number_of_postpartum_leave_days'))
    th_postpartum_leave_from_date = fields.Date(string="Dưỡng sinh từ ngày",
                                                compute='_th_compute_sensitive_fields',
                                                search=_th_search('th_postpartum_leave_from_date'))
    th_postpartum_leave_end_date = fields.Date(string="Dưỡng sinh đến ngày",
                                               compute='_th_compute_sensitive_fields',
                                               search=_th_search('th_postpartum_leave_end_date'))

    th_return_work_date = fields.Date(string="Ngày đi làm lại",
                                      compute='_th_compute_sensitive_fields', search=_th_search('th_return_work_date'))
    th_child_policy_until_date = fields.Date(string="Chế độ con nhỏ đến ngày",
                                             compute='_th_compute_sensitive_fields', search=_th_search('th_child_policy_until_date'))

    th_social_insurance_payment_start_date = fields.Date(string="Ngày bắt đầu đóng BHXH",
                                                         compute='_th_compute_sensitive_fields',
                                                         search=_th_search('th_social_insurance_payment_start_date'))
    th_social_insurance_number = fields.Char(string='Mã số BHXH',
                                             compute='_th_compute_sensitive_fields',
                                             search=_th_search('th_social_insurance_number'))
    th_social_insurance_condition = fields.Char(string="Điều kiện hưởng BHXH",
                                                compute='_th_compute_sensitive_fields',
                                                search=_th_search('th_social_insurance_condition'))
    th_social_insurance_from_date = fields.Date(string="Hưởng BHXH từ ngày",
                                                compute='_th_compute_sensitive_fields',
                                                search=_th_search('th_social_insurance_from_date'))
    th_social_insurance_to_date = fields.Date(string="Hưởng BHXH đến ngày",
                                              compute='_th_compute_sensitive_fields',
                                              search=_th_search('th_social_insurance_to_date'))
    th_social_insurance_total_days = fields.Integer(string="Tổng ngày hưởng BHXH",
                                                    compute='_th_compute_sensitive_fields',
                                                    search=_th_search('th_social_insurance_total_days'))

    th_curriculum_vitae_ids = fields.Many2many('ir.attachment',
                                               string="Sơ yếu lý lịch",
                                               compute='_th_compute_sensitive_fields',
                                               search=_th_search('th_curriculum_vitae_ids'))
    th_citizen_identification_card_ids = fields.Many2many('ir.attachment',
                                                          string="CCCD/CMND/Hộ chiếu",
                                                          compute='_th_compute_sensitive_fields',
                                                          search=_th_search('th_citizen_identification_card_ids'))
    th_diploma_ids = fields.Many2many('ir.attachment',
                                      string="Bằng tốt nghiệp",
                                      compute='_th_compute_sensitive_fields',
                                      search=_th_search('th_diploma_ids'))
    th_health_certificate_ids = fields.Many2many('ir.attachment',
                                                 string="Giấy khám sức khỏe",
                                                 compute='_th_compute_sensitive_fields',
                                                 search=_th_search('th_health_certificate_ids'))
    th_profile_status = fields.Selection(selection=_th_employee_selection('th_profile_status'),
                                         string="Tình trạng hồ sơ",
                                         compute='_th_compute_sensitive_fields',
                                         search=_th_search('th_profile_status'))
    th_is_allowed_employee = fields.Boolean(string='Nhân viên được phép xem',
                                            compute='th_compute_is_allowed_employee')
    th_is_allowed_manager = fields.Boolean(string='Quản lý được phép xem',
                                           compute='th_compute_is_allowed_employee')

    # ------------------------------------------------------------------
    # Kiểm tra quyền xem & tính toán dữ liệu nhạy cảm
    # ------------------------------------------------------------------
    def _th_has_full_sensitive_access(self):
        """Kiểm tra quyền xem toàn bộ thông tin nhạy cảm"""
        return self.env.su or self.env.user.has_group('hr.group_hr_user')

    def _th_get_current_user_employee(self):
        """Lấy bản ghi nhân viên gắn với user đang đăng nhập (đi qua phân quyền chuẩn của Odoo)."""
        return self.env['hr.employee'].search([('user_id', '=', self.env.user.id)], limit=1)

    def _th_get_sensitive_access(self, employees=None):
        """Xác định quyền truy cập của user hiện tại trên tập bản ghi self"""
        if employees is None:
            ids = [rid for rid in self.ids if isinstance(rid, int)]
            if not ids:
                return set(), set()
            # Dùng sudo() vì nhân viên thường (base.group_user) không có quyền ACL read trên model
            # hr.employee để đọc trực tiếp trường user_id; an toàn vì kết quả chỉ dùng nội bộ
            # để đối chiếu danh sách ID thuộc chính user đang đăng nhập.
            employees = self.env['hr.employee'].sudo().with_context(active_test=False).browse(ids).exists()
        elif not employees:
            return set(), set()

        self_ids = set(employees.filtered(lambda e: e.user_id == self.env.user).ids)
        manager_ids = set()
        current_user_employee = self._th_get_current_user_employee()
        if current_user_employee:
            manager_ids = set(self.env['hr.employee'].search([
                ('id', 'in', employees.ids),
                ('id', 'child_of', current_user_employee.id),
            ]).ids)
        return self_ids, manager_ids

    @api.depends('employee_id')
    @api.depends_context('uid')
    def th_compute_is_allowed_employee(self):
        """Tính đồng thời 2 cờ hiển thị giao diện (th_is_allowed_employee, th_is_allowed_manager)
        trong một lần gọi để tránh truy vấn lặp kiểm tra phân quyền."""
        self_ids, manager_ids = self._th_get_sensitive_access()
        for record in self:
            record.th_is_allowed_employee = record.id in self_ids
            record.th_is_allowed_manager = record.id in manager_ids

    def th_compute_is_allowed_manager(self):
        """Hàm giữ lại để tương thích ngược, ủy quyền sang th_compute_is_allowed_employee."""
        self.th_compute_is_allowed_employee()

    @api.depends_context('uid')
    def _th_compute_sensitive_fields(self):
        """Tính giá trị cho các trường nhạy cảm trên hr.employee.public theo 3 tầng quyền:
        - HR / sudo (_TH_HR_ONLY_FIELDS, _TH_MANAGER_FIELDS, _TH_SELF_FIELDS): xem toàn bộ.
        - Chính chủ (_TH_MANAGER_FIELDS, _TH_SELF_FIELDS): xem thông tin cá nhân & công tác của mình.
        - Quản lý cấp trên (_TH_MANAGER_FIELDS): chỉ xem nhóm thông tin nhận dạng, khẩn cấp, công tác.
        - Các trường hợp không đủ quyền: luôn gán False (rỗng) ở tầng ORM để chống lộ qua RPC/API.
        """
        ids = [rid for rid in self.ids if isinstance(rid, int)]
        # Dùng sudo() để đọc dữ liệu gốc từ hr.employee (vì các trường nhạy cảm chỉ lưu trên hr.employee,
        # không nằm trên SQL View hr_employee_public và user thường không có quyền đọc hr.employee);
        # mọi bản ghi không đủ quyền đều bị gán về False.
        employees = self.env['hr.employee'].sudo().with_context(active_test=False).browse(ids).exists()
        employee_by_id = {emp.id: emp for emp in employees}
        full_access = self._th_has_full_sensitive_access()
        self_ids, manager_ids = (
            (set(), set()) if full_access else self._th_get_sensitive_access(employees=employees)
        )

        allowed_hr = self.filtered(lambda r: full_access and r.id in employee_by_id)
        allowed_self = self.filtered(
            lambda r: r.id in employee_by_id and (full_access or r.id in self_ids)
        )
        allowed_mgr = self.filtered(
            lambda r: r.id in employee_by_id and (full_access or r.id in self_ids or r.id in manager_ids)
        )

        # Gán False theo lô cho các bản ghi không đủ quyền xem
        denied_hr = self - allowed_hr
        if denied_hr:
            for fname in _TH_HR_ONLY_FIELDS:
                denied_hr[fname] = False
        denied_mgr = self - allowed_mgr
        if denied_mgr:
            for fname in _TH_MANAGER_FIELDS:
                denied_mgr[fname] = False
        denied_self = self - allowed_self
        if denied_self:
            for fname in _TH_SELF_FIELDS:
                denied_self[fname] = False

        # Chỉ gán dữ liệu thực từ hr.employee cho đúng các bản ghi đã vượt qua kiểm tra quyền
        for record in allowed_hr:
            emp = employee_by_id[record.id]
            for fname in _TH_HR_ONLY_FIELDS:
                record[fname] = emp[fname]
        for record in allowed_mgr:
            emp = employee_by_id[record.id]
            for fname in _TH_MANAGER_FIELDS:
                record[fname] = emp[fname]
        for record in allowed_self:
            emp = employee_by_id[record.id]
            for fname in _TH_SELF_FIELDS:
                record[fname] = emp[fname]

    def _th_search_sensitive_field(self, fname, operator, value):
        """Xử lý tìm kiếm/lọc domain trên các trường nhạy cảm của hr.employee.public:
        chặn dò dữ liệu (blind search) bằng cách giới hạn cứng tập ID nhân viên mà user
        được phép xem trước khi thực thi điều kiện lọc."""
        full_access = self._th_has_full_sensitive_access()
        if fname in _TH_HR_ONLY_FIELDS and not full_access:
            return [expression.FALSE_LEAF]

        # Dùng sudo() để thực thi truy vấn lọc trên các cột thực tế của bảng hr_employee
        # (do SQL View hr_employee_public không chứa các cột nhạy cảm này);
        Employee = self.env['hr.employee'].sudo().with_context(active_test=False)
        domain = [(fname, operator, value)]
        if not full_access:
            allowed_ids = set(Employee.search([('user_id', '=', self.env.user.id)]).ids)
            if fname in _TH_MANAGER_FIELDS:
                current_user_employee = self._th_get_current_user_employee()
                if current_user_employee:
                    allowed_ids |= set(self.env['hr.employee'].search([
                        ('id', 'child_of', current_user_employee.id),
                    ]).ids)
            domain = expression.AND([[('id', 'in', list(allowed_ids))], domain])
        return [('id', 'in', Employee._search(domain))]
