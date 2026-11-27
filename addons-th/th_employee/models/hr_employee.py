from email.policy import default
from odoo import models, fields, api, _
from pytz import HOUR, timezone, UTC
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta, date
import datetime
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # documents_share_id = fields.Many2one(groups="base.group_user")
    address_home_id = fields.Many2one(groups="hr.group_hr_user")
    first_contract_date = fields.Date(groups="hr.group_hr_user")
    contract_warning = fields.Boolean(groups="hr.group_hr_user")
    barcode = fields.Char(groups="hr.group_hr_user")
    parent_id = fields.Many2one(string="Quản lý trực tiếp",
                                domain="['|', ('company_id', '=', False), ('company_id', '=', company_id), ('id', '!=', id)]",
                                tracking=True)
    th_left_date = fields.Date('Left date')
    th_activeness = fields.Selection([('working', 'Working'),
                                      ('quit', 'Quit'),
                                      ('maternity', 'Maternity leave'),
                                      ('unpaid', 'Unpaid leave')], string='Activeness')
    th_company_name = fields.Selection([('aum', 'AUM'),
                                      ('th', 'TH'),
                                      ('hcm', 'HCM')], string='Tên công ty')
    th_issued_date = fields.Date(string='Ngày cấp')
    th_place_of_issued = fields.Char(string='Nơi cấp')
    th_email = fields.Char('Email AUM')
    th_email_personal = fields.Char('Email Cá nhân')
    th_emergency_rela = fields.Char('Mối quan hệ')
    th_emergency_address = fields.Char('Địa chỉ')
    th_qualifications = fields.One2many('th.qualifications', 'th_employee_id', string='Thông tin bằng cấp')
    th_branch = fields.Char(string='Chi nhánh',
                            related='bank_account_id.th_branch_name')
    th_partner_id = fields.Many2one(related='user_id.partner_id',
                                    string='Partner')
    th_state = fields.Selection(string='Trạng thái của nhân viên',
                                selection=[('collaborators', 'Collaborators'),
                                           ('intern', 'Intern'),
                                           ('probationary', 'Probationary'),
                                           ('official_staff', 'Official Staff'),
                                           ('on_maternity', 'Nhân viên nghỉ thai sản'),
                                           ('employee_quit', 'Employee Quit')],
                                tracking=True)
    th_time_of_service = fields.Float(string="Time of service (year)")
    th_type_of_id = fields.Selection([('01', 'Identity card'),
                                      ('02', 'Citizen identification'),
                                      ('03', 'Passport'),
                                      ('04', 'Birth certificate'),
                                      ('05', 'Others')],
                                     string='Loại ID',
                                     tracking=True)
    th_type_of_id_name = fields.Char(compute='_compute_th_type_of_id_string')
    th_occupation = fields.Char(string='Nghề nghiệp', tracking=True)
    th_employee_position_id = fields.Many2one('th.employee.position', string='Chức vụ nhân viên', tracking=True)
    child_information = fields.One2many("children.employee", "th_child_information", string='Child information')
    th_document = fields.Binary(string="Hồ sơ nhân viên")
    th_document_name = fields.Char()
    pin = fields.Char(tracking=True)
    th_intern_number = fields.Char('Mã nhân viên cấp tạm', groups="hr.group_hr_user", copy=False)
    children = fields.Integer(string='Số người phụ thuộc', groups="hr.group_hr_user", tracking=True, compute="_compute_children")
    th_today = fields.Date(string=" ", compute="_compute_th_today")
    th_currency_id = fields.Many2one(comodel_name='res.currency', string='Đơn vị tiền tệ', default=lambda self: self.env.company.currency_id)
    # th_compensated = fields.Boolean(string="Được bù công")
    th_bank_ids = fields.One2many('res.partner.bank', 'th_employee_id', string='Ngân hàng')
    departure_date = fields.Date(string="Departure Date", inverse='_inverse_departure_date')
    # Thêm trường từ hr_payroll
    registration_number = fields.Char('Mã nhân viên', groups="hr.group_hr_user", copy=False)

    th_tax_no = fields.Char('Mã số thuế',
                            tracking=True)
    th_tax_code_issuance_date = fields.Date(string='Ngày cấp mã số thuế',
                                            tracking=True)
    th_tax_code_management_agency = fields.Char(string='Cơ quan quản lý mã số thuế',
                                                tracking=True)

    th_household_code = fields.Char(string='Mã hộ gia đình',
                                    tracking=True)
    th_place_of_origin = fields.Char(string='Nguyên quán',
                                     tracking=True)
    th_place_of_permanent_residence = fields.Char(string='Nơi đăng ký thường trú',
                                                  tracking=True)
    th_current_address = fields.Char(string='Địa chỉ hiện tại',
                                     tracking=True)

    certificate = fields.Selection(string="Trình độ học vấn",
                                   tracking=True)
    study_field = fields.Char(string="Chuyên ngành",
                              tracking=True)

    th_joined_date = fields.Date(string='Ngày bắt đầu làm việc',
                                 tracking=True)
    th_employee_official_probationary_date = fields.Date(string="Ngày lên nhân viên thử việc",
                                                         tracking=True)
    th_probation_end_date = fields.Date(string="Ngày kết thúc thử việc",
                                        tracking=True)
    th_employee_official_promotion_date = fields.Date(string="Ngày lên nhân viên chính thức",
                                                      tracking=True)
    th_employee_quit_date = fields.Date(string='Ngày làm việc cuối cùng',
                                        inverse='_inverse_th_employee_quit_date',
                                        tracking=True)

    th_employee_category_id = fields.Many2one('hr.employee.category',
                                              string="Chức danh bổ nhiệm",
                                              tracking=True)
    department_id = fields.Many2one(string="Bộ phận", tracking=True)
    th_appointment_or_transfer_decision_ids = fields.Many2many("ir.attachment",
                                                               relation="hr_appointment_or_transfer_decision_rel",
                                                               string="Quyết định bổ nhiệm/điều chuyển")
    th_decision_date = fields.Date(string="Ngày ra quyết định",
                                   tracking=True)

    th_maternity_leave_type = fields.Selection([('pregnant', 'Có thai'),
                                                ('on_leave', 'Nghỉ thai sản'),
                                                ('raise_children', 'Nuôi con'),
                                                ('postpartum_rest', 'Dưỡng sinh')],
                                               string="Phân loại nghỉ thai sản",
                                               tracking=True)
    th_pregnancy_notice_date = fields.Date(string="Ngày thông báo mang thai",
                                           tracking=True)
    th_expected_date_of_birth = fields.Date(string="Dự kiến sinh",
                                            tracking=True)
    th_gestational_age_weeks = fields.Integer(string="Tuổi thai (tuần)",
                                              tracking=True)

    th_number_of_months_off = fields.Integer(string="Số tháng được nghỉ",
                                             tracking=True)
    th_maternity_leave_start_date = fields.Date(string="Ngày bắt đầu nghỉ thai sản",
                                                tracking=True)
    th_maternity_leave_end_date = fields.Date(string="Ngày kết thúc nghỉ thai sản",
                                              tracking=True)
    th_insurance_reduce_from = fields.Date(string="Giảm bảo hiểm từ tháng",
                                           tracking=True)
    th_insurance_reduce_to = fields.Date(string="Giảm bảo hiểm đến tháng",
                                         tracking=True)

    th_number_of_postpartum_leave_days = fields.Integer(string="Số ngày nghỉ dưỡng sinh",
                                                        tracking=True)
    th_postpartum_leave_from_date = fields.Date(string="Dưỡng sinh từ ngày",
                                                tracking=True)
    th_postpartum_leave_end_date = fields.Date(string="Dưỡng sinh đến ngày",
                                               tracking=True)

    th_return_work_date = fields.Date(string="Ngày đi làm lại",
                                      tracking=True)
    th_child_policy_until_date = fields.Date(string="Chế độ con nhỏ đến ngày",
                                             tracking=True)

    th_social_insurance_payment_start_date = fields.Date(string="Ngày bắt đầu đóng BHXH",
                                                         tracking=True)
    th_social_insurance_number = fields.Char(string='Mã số BHXH',
                                             tracking=True)
    th_social_insurance_condition = fields.Char(string="Điều kiện hưởng BHXH",
                                                tracking=True)
    th_social_insurance_from_date = fields.Date(string="Hưởng BHXH từ ngày",
                                                tracking=True)
    th_social_insurance_to_date = fields.Date(string="Hưởng BHXH đến ngày",
                                              tracking=True)
    th_social_insurance_total_days = fields.Integer(string="Tổng ngày hưởng BHXH",
                                                    tracking=True)

    th_curriculum_vitae_ids = fields.Many2many("ir.attachment",
                                               relation="hr_curriculum_vitae_rel",
                                               string="Sơ yếu lý lịch")
    th_citizen_identification_card_ids = fields.Many2many("ir.attachment",
                                                          relation="hr_citizen_identification_card_rel",
                                                          string="CCCD/CMND/Hộ chiếu")
    th_diploma_ids = fields.Many2many("ir.attachment",
                                      relation="hr_diploma_rel",
                                      string="Bằng tốt nghiệp")
    th_health_certificate_ids = fields.Many2many("ir.attachment",
                                                 relation="hr_health_certificate_rel",
                                                 string="Giấy khám sức khỏe")
    th_profile_status = fields.Selection([('missing', 'Thiếu hồ sơ'),
                                          ('complete', 'Đủ hồ sơ'),
                                          ('partial', 'Đủ một phần')],
                                         string="Tình trạng hồ sơ",
                                         tracking=True)

    def action_archive_custom(self):
        selected_records = self._context.get('active_ids')
        if self.env['hr.employee'].browse(selected_records).filtered(lambda s: s.th_state == False)  or self.env['hr.employee'].browse(selected_records).filtered(lambda s: s.th_employee_quit_date == False):
            raise ValidationError(_('Bạn đang không chọn "Ngày nghỉ việc" hoặc "Trạng thái của nhân viên" là "Nhân viên đã nghỉ việc".'))

        for rec in self.env['hr.employee'].browse(selected_records):

            rec.departure_date = rec.th_employee_quit_date
            rec.departure_reason_id = self.env.ref('hr.departure_fired').id
            new_archive_records = self.env['hr.departure.wizard'].create({'departure_reason_id':self.env.ref('hr.departure_fired').id, 'departure_date':rec.th_employee_quit_date, 'employee_id':rec.id})
            new_archive_records.action_register_departure()
            rec.active = False

    def action_unarchive_custom(self):
        selected_records = self._context.get('active_ids')
        for rec in self.env['hr.employee'].browse(selected_records):
            rec.active = True

    @api.constrains('th_joined_date', 'th_employee_official_probationary_date','th_employee_official_promotion_date')
    def th_check_start_date_of_work(self):
        for record in self:
            if record.th_employee_official_probationary_date and record.th_joined_date > record.th_employee_official_probationary_date:
                raise ValidationError("Ngày bắt đầu công việc không được lớn hơn ngày bắt đầu thử việc")
            elif record.th_employee_official_promotion_date and record.th_joined_date > record.th_employee_official_promotion_date:
                raise ValidationError("Ngày bắt đầu công việc không thể lớn hơn ngày làm việc chính thức")
            elif record.th_employee_official_promotion_date and record.th_employee_official_probationary_date \
                and record.th_employee_official_probationary_date > record.th_employee_official_promotion_date:
                raise ValidationError("Ngày bắt đầu thử việc không thể lớn hơn ngày làm việc chính thức")
            else:
                pass

    @api.constrains('th_maternity_leave_start_date', 'th_maternity_leave_end_date')
    def th_check_maternity_leave_dates(self):
        for record in self:
            if record.th_maternity_leave_start_date and record.th_maternity_leave_end_date:
                if record.th_maternity_leave_start_date > record.th_maternity_leave_end_date:
                    raise ValidationError("Ngày bắt đầu nghỉ thai sản không được lớn hơn ngày kết thúc nghỉ thai sản!")

    def _default_employee_quit_date(self):
        if self.th_state == 'employee_quit':
            return fields.Date.today()
        else:
            return False

    @api.onchange('th_state')
    def _onchange_th_state(self):
        for rec in self:
            if rec.th_state == 'employee_quit':
                rec.th_employee_quit_date = fields.Date.today()
            else:
                rec.th_employee_quit_date = False

    def _inverse_departure_date(self):
        for rec in self:
            rec.th_employee_quit_date = rec.departure_date

    def _inverse_th_employee_quit_date(self):
        for rec in self:
            rec.departure_date = rec.th_employee_quit_date

    @api.depends('name')
    def _compute_th_today(self):
        for rec in self:
            rec.th_today = fields.Date.today()

    def _compute_children(self):
        for rec in self:
            rec.children = len(rec.child_information) if rec.child_information else 0
            
    @api.depends('th_type_of_id')
    def _compute_th_type_of_id_string(self):
        for rec in self:
            rec.th_type_of_id_name = dict(rec._fields['th_type_of_id'].selection).get(rec.th_type_of_id)

    def th_TimeofService(self):
        if self._fields.get('contract_id'):
            employee_ids = self.search([('th_employee_official_promotion_date', '!=', False)])
            if employee_ids:
                for record in employee_ids:
                    td = fields.Datetime.now().astimezone(timezone(record.tz)).replace(tzinfo=None, hour=0, minute=0)
                    if record.th_joined_date:
                        th_date_start = record.th_joined_date + \
                                        relativedelta(hour=0, minute=0)
                        time_between = td - th_date_start
                        record.th_time_of_service = time_between.days // 365

    def _read(self, fields):
        if self.check_access_rights('read', raise_exception=False):
            return super(HrEmployee, self)._read(fields)

        # HACK: retrieve publicly available values from hr.employee.public and
        # copy them to the cache of self; non-public data will be missing from
        # cache, and interpreted as an access error
        self.flush_recordset(fields)
        public = self.env['hr.employee.public'].browse(self._ids)
        # Chỉ đọc đúng danh sách trường đang cần (load=None để bỏ qua name_get dư thừa),
        # tránh kích hoạt compute toàn bộ trường nhạy cảm trên hr.employee.public.
        public_fields = [fname for fname in fields if fname in public._fields and fname != 'id']
        if public_fields:
            public.read(public_fields, load=None)
        for fname in public_fields:
            values = self.env.cache.get_values(public, public._fields[fname])
            if self._fields[fname].translate:
                values = [(value.copy() if value else None) for value in values]
            self.env.cache.update_raw(self, self._fields[fname], values)

    @api.model_create_multi
    def create(self, vals_list):
        # Add code here
        res = super(HrEmployee, self).create(vals_list)
        return res

    def write(self, values):
        # Add code here
        res = super(HrEmployee, self).write(values)
        return res

    @api.constrains("th_curriculum_vitae_ids", "th_citizen_identification_card_ids",
                    "th_diploma_ids", "th_health_certificate_ids")
    def th_check_attachments(self):
        for record in self:
            if record.th_appointment_or_transfer_decision_ids:
                for attachment in record.th_appointment_or_transfer_decision_ids:
                    if attachment.file_size > 15 * 1024 * 1024:  # 15MB
                        raise ValidationError("Kích thước file không được vượt quá 15MB!")
                    allowed_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".heic"]
                    if not any(attachment.name.lower().endswith(ext) for ext in allowed_extensions):
                        raise ValidationError("Định dạng file không được hỗ trợ!")
            elif record.th_curriculum_vitae_ids:
                for attachment in record.th_curriculum_vitae_ids:
                    if attachment.file_size > 15 * 1024 * 1024:  # 15MB
                        raise ValidationError("Kích thước file không được vượt quá 15MB!")
                    allowed_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".heic"]
                    if not any(attachment.name.lower().endswith(ext) for ext in allowed_extensions):
                        raise ValidationError("Định dạng file không được hỗ trợ!")
            elif record.th_citizen_identification_card_ids:
                for attachment in record.th_citizen_identification_card_ids:
                    if attachment.file_size > 15 * 1024 * 1024:  # 15MB
                        raise ValidationError("Kích thước file không được vượt quá 15MB!")
                    allowed_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".heic"]
                    if not any(attachment.name.lower().endswith(ext) for ext in allowed_extensions):
                        raise ValidationError("Định dạng file không được hỗ trợ!")
            elif record.th_diploma_ids:
                for attachment in record.th_diploma_ids:
                    if attachment.file_size > 15 * 1024 * 1024:  # 15MB
                        raise ValidationError("Kích thước file không được vượt quá 15MB!")
                    allowed_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".heic"]
                    if not any(attachment.name.lower().endswith(ext) for ext in allowed_extensions):
                        raise ValidationError("Định dạng file không được hỗ trợ!")
            elif record.th_health_certificate_ids:
                for attachment in record.th_health_certificate_ids:
                    if attachment.file_size > 15 * 1024 * 1024:  # 15MB
                        raise ValidationError("Kích thước file không được vượt quá 15MB!")
                    allowed_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".heic"]
                    if not any(attachment.name.lower().endswith(ext) for ext in allowed_extensions):
                        raise ValidationError("Định dạng file không được hỗ trợ!")
