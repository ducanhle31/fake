import json

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from uuid import uuid4


PARTNER_ADDRESS_FIELDS_TO_SYNC = [
    'street',
    'street2',
    'city',
    'zip',
    'state_id',
    'country_id',
]

PARTNER_ADDRESS_FIELDS_TO_SYNC_NONE_STORE = [
    'th_street',
    'th_ward_permanent_id',
    'th_district_permanent_id',
    'th_state_id',
    'th_country_id',
    'th_gender',
    'th_place_of_birth_id',
    'th_ethnicity_id',
    'th_birthday',
    'th_religion_id',
    'th_ward_id',
    'th_district_id',
]

class StudentCare(models.Model):
    _name = "th.student"
    _description = "Students"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    # _sql_constraints = [
    #     ("th_code_uniq", "unique(th_code)", "Mã sinh viên không được trùng lặp!"),
    # ]

    name = fields.Char('Tên')
    sequence = fields.Integer()
    th_partner_id = fields.Many2one('res.partner', string='Sinh Viên', required=1, index=True)
    th_partner_phone = fields.Char(string="Điện thoại", related="th_partner_id.phone", tracking=True, store=True)
    th_partner_phone2 = fields.Char(string="Điện thoại 2", related="th_partner_id.th_phone2", tracking=True, store=True)
    th_partner_birthday = fields.Date(string="Ngày sinh", related="th_partner_id.th_birthday", tracking=True, store=True)
    th_partner_email = fields.Char(string="Email", related="th_partner_id.email", tracking=True, store=True)
    th_student_name = fields.Char(related='th_partner_id.name')
    th_code = fields.Char('Mã khách hàng', required=1, related="th_partner_id.th_customer_code")
    th_semester = fields.Selection([('0', 'L0'),
                                    ('1', 'L1'),
                                    ('2', 'L2'),
                                    ('3', 'L3'),
                                    ('4', 'L4'),
                                    ('5', 'L5'),
                                    ('6', 'L6'),
                                    ('7', 'L7'),
                                    ('8', 'L8'),
                                    ('9', 'L9')], string='Kỳ học')
    th_group = fields.Char('Nhóm khách hàng',tracking=True)
    th_class = fields.Char('Khóa',tracking=True)
    th_specialization_class = fields.Char('Lớp chuyên ngành', tracking=True)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(),
                                    tracking=True)
    th_learning_status_id = fields.Many2one('th.student.status', string='Tình trạng học tập', tracking=True)
    # th_learning_status_id = fields.Many2one('th.learning.status', string='Trạng Thái Học Tập')
    th_status_detail_id = fields.Many2one('th.student.status.detail', string='Tình Trạng học tập chi tiết', tracking=True)
    th_fee_status = fields.Selection([('undone', 'Chưa hoàn thành'), ('done', 'Hoàn thành')],
                                     string='Trạng Thái Học Phí', default='undone', tracking=True)
    th_internship = fields.Char('Điều kiện thực tập', tracking=True)
    th_internship_detail_id = fields.Many2one('th.internship.conditions', string='Điều kiện thực tập chi tiết', tracking=True)
    th_fee_status_particular = fields.Many2one('th.fee.status.particular', string='Trạng thái học phí chi tiết', tracking=True)
    th_domain_fee_status_particular = fields.Char(compute="fee_status_particular_domain")
    th_exempted_sub = fields.Char('Tình trạng miễn môn', tracking=True)
    th_exempted_sub_detail_id = fields.Many2one('th.exempted.subject', string='Tình trạng miễn môn chi tiết' ,tracking=True)
    th_next_check = fields.Date('Lịch Chăm Sóc',tracking=True)
    th_user_id = fields.Many2one('res.users', string='Người Phụ Trách SRM', tracking=True)
    th_temp_user_id = fields.Many2one("res.users", string="Người phụ trách tạm thời", tracking=True,
                                      domain=lambda self: [('groups_id', 'in', self.env.ref('th_srm.group_srm_user').id)])
    th_start_date = fields.Date(string="Ngày bắt đầu chăm sóc tạm thời")
    th_end_date = fields.Date(string="Ngày kết thúc chăm sóc tạm thời")
    th_is_temp_active = fields.Boolean(string="Đang giao chăm sóc tạm thời", compute="_compute_temp_state", store=True)
    th_student_code = fields.Char('Mã sinh viên (Trường)', required=True, tracking=True)
    th_acceptance = fields.Char('Quyết định trúng tuyển', tracking=True)
    th_admission_num = fields.Char('Số QĐ Công Nhận SV', tracking=True)
    th_stop_learning_date = fields.Date('Ngày Ngưng Học', tracking=True)
    th_paid_address = fields.Char('Nộp Học Phí Tại', tracking=True)
    th_origin_id = fields.Many2one('th.origin', string='Trường',tracking=True)
    th_major_id = fields.Many2one('th.major', string='Ngành', tracking=True)
    th_description = fields.Text('Mô Tả')
    th_study_result_ids = fields.One2many('th.study.result', 'th_student_id', string='Kết Quả Học Tập', tracking=True)
    th_tuition_period_id = fields.Many2one('th.tuition.period', string='Đợt Thu Gần Nhất')
    # invoice_ids = fields.One2many('account.move', 'tuition_period_id', string='Hóa Đơn')
    # invoice_count = fields.Integer('Số Hóa Đơn', compute='_compute_invoice_count')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    th_amount = fields.Monetary('Học Phí',tracking=True)
    th_need_paid = fields.Boolean('Cần đóng học phí')
    th_domain_major = fields.Char(compute="_compute_major_id_domain")
    th_owner_id = fields.Many2one('th.ownership.unit', string='Đơn vị sở hữu', tracking=True)
    th_learning_care_ids = fields.One2many('th.learning.ticket', 'th_partner_id')
    learning_ticket_count = fields.Integer(compute='_compute_learning_ticket_count')
    th_tuition_care_ids = fields.One2many('th.tuition.ticket', 'th_partner_id')
    tuition_ticket_count = fields.Integer(compute='_compute_tuition_ticket_count')
    th_status = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'), ('graduated', 'Tốt Nghiệp'), ('defer', 'Bảo Lưu'),
         ('close_station', 'Đóng trạm'), ('finish_course', 'Kết Thúc Khóa Học')], string='Tình Trạng Sinh Viên', tracking=True)
    th_stop_learning_particular = fields.Selection([('stop_learning_decided', 'Ngưng Học Đã Có Quyết Định'),
                                                    ('stop_learning_undecided', 'Ngưng Học Chưa Có Quyết Định')],
                                                   string='Tình Trạng Ngưng Học Chi Tiết')
    th_student_status_particular = fields.Many2one('th.status.student.particular', string='Tình trạng chi tiết sinh viên', tracking=True)
    th_domain_student_status_particular = fields.Char(compute="_compute_domain_student_status_particular", store=True)

    # trường vstep
    th_status_vstep = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'), ('completed', 'Kết thúc khóa học')],
        string='Tình Trạng Sinh Viên Vstep', tracking=True)
    th_on_learning_vstep = fields.Selection([('learning_normal', 'Bình thường'),
                                             ('learning_risk', 'Nguy cơ')],
                                            string='Tình Trạng Đang Học Chi Tiết')
    th_stop_learning_vstep = fields.Selection([('stop_learning_by_student', 'Ngưng Học Do Vấn Đề Học Viên'),
                                               ('stop_learning_by_system', 'Ngưng Học Do Hệ Thống, Học Liệu'),
                                               ('stop_learning_by_other', 'Ngưng Học Do Các Vấn Đề Hỗ Trợ')],
                                              string='Tình Trạng Ngưng Học Chi Tiết')
    th_completed_learning_vstep = fields.Selection([('completed_learning', 'Hoàn thành khóa học'),
                                                    ('uncompleted_learning', 'Chưa hoàn thành khóa học')],
                                                   string='Tình Trạng Kết Thúc Khóa Học Chi Tiết')
    th_domain_student_status_vstep = fields.Char(compute="_compute_domain_student_status_vstep")

    th_care_schedule_of_defer = fields.Many2one('th.care.schedule.of.defer', string='Lịch chăm sóc bảo lưu/ngừng học')
    th_reason_stop_learning = fields.Char('Lý do ngưng học')
    th_student_profile_id = fields.Many2one(comodel_name="th.student.profile", string="Hồ sơ")
    th_status_category_id = fields.Many2one(string="Tình trạng gọi", comodel_name="th.status.category",
                                          domain="[('th_type', '=?', 'srm')]", tracking=True)
    th_status_status_detail_id = fields.Many2one(comodel_name="th.status.detail", string="Tình trạng chi tiết",
                                                 domain="[('th_status_category_id', '=?', th_status_category_id)]",tracking=True)
    th_domain_origin = fields.Char(compute="action_domain_th_origin")
    th_domain_person_in_charge = fields.Char(compute="action_domain_th_user_id")
    th_manager_of_user_ids = fields.Many2one(comodel_name='res.users', string='Đội của người phụ trách',
                                              store=True, tracking=True)
    sale_order_count = fields.Integer('Số Đơn Hàng', compute='_compute_sale_order_count_in_student')
    th_identifier_code = fields.Char('Mã định danh')
    # trường hiển thị khóa bên đợt học phí
    th_course = fields.Char('Khóa', tracking=True)
    th_quantity = fields.Float('Số lượng')
    th_uom = fields.Char('Đơn vị tính')
    th_product_id = fields.Many2one('product.product', string='Sản Phẩm')
    th_number_of_credits = fields.Float(string="Tổng số tín chỉ", compute='compute_number_of_credits', store=True, tracking=True)
    th_data_getfly = fields.Text(string="Data Getfly", copy=False)
    srm_team_id = fields.Many2one('th.srm.team', string='Đội chăm sóc', store=True)
    th_subject_registration_status = fields.Many2one('th.subject.registration.status', string='Tình trạng đăng ký môn',tracking=True)
    # trường hiển thị kỳ và người chăm sóc bên phiếu học phí(không dùng nữa)
    th_semester_in_tuition = fields.Char('Kỳ/Slot')
    th_caregiver_in_tuition = fields.Many2one('res.users', string='Người Chăm Sóc Phiếu Học Phí')
    th_gender = fields.Selection(string="Giới tính", selection=[('male', 'Nam'), ('female', 'Nữ'), ('other', 'Khác')], related='th_partner_id.th_gender')
    th_place_of_birth_id = fields.Many2one(string="Nơi sinh", related='th_partner_id.th_place_of_birth_id')
    street = fields.Char('Street', compute='_compute_partner_address_values', store=True, compute_sudo=True)
    street2 = fields.Char('Street2', compute='_compute_partner_address_values', store=True, compute_sudo=True)
    zip = fields.Char('Zip', change_default=True, compute='_compute_partner_address_values', store=True, compute_sudo=True)
    city = fields.Char('City', compute='_compute_partner_address_values', store=True, compute_sudo=True)
    state_id = fields.Many2one(
        "res.country.state", string='State',
        compute='_compute_partner_address_values', store=True,
        domain="[('country_id', '=?', country_id)]", compute_sudo=True)
    country_id = fields.Many2one(
        'res.country', string='Country',
        compute='_compute_partner_address_values', store=True, compute_sudo=True)
    th_street = fields.Char(string="Địa chỉ (Hộ khẩu)", compute="_compute_partner_address_non_store", tracking=True,
                            readonly=True, compute_sudo=True)
    th_ward_permanent_id = fields.Many2one(comodel_name='th.country.ward', string='Phường/ Xã (Hộ khẩu)',
                                           domain="[('th_district_id', '=?', th_district_permanent_id), ('th_district_id.th_state_id', '=?', th_state_id)]",
                                           compute="_compute_partner_address_non_store",
                                           readonly=True, tracking=True, compute_sudo=True)
    th_district_permanent_id = fields.Many2one(comodel_name='th.country.district', string='Quận/ Huyện (Hộ khẩu)',
                                               compute="_compute_partner_address_non_store",
                                               domain="[('th_state_id', '=?', th_state_id)]", readonly=True,
                                               tracking=True, compute_sudo=True)
    th_state_id = fields.Many2one("res.country.state", string='Tỉnh/ TP (Hộ khẩu)', ondelete='restrict',
                                  compute="_compute_partner_address_non_store", readonly=True,
                                  domain="[('country_id', '=?', th_country_id)]", tracking=True, compute_sudo=True)
    th_country_id = fields.Many2one('res.country', string='Quốc gia (Hộ khẩu)', ondelete='restrict',
                                    compute="_compute_partner_address_non_store",
                                    readonly=True, tracking=True, compute_sudo=True)
    th_gender = fields.Selection(string="Giới tính", selection=[('male', 'Nam'), ('female', 'Nữ'), ('other', 'Khác'), ],
                                 compute="_compute_partner_address_non_store", store=False,
                                 compute_sudo=True, tracking=True, readonly=True)
    th_place_of_birth_id = fields.Many2one(comodel_name="res.country.state", string="Nơi sinh",
                                           compute="_compute_partner_address_non_store",
                                           store=False, compute_sudo=True,
                                           tracking=True, readonly=True)
    th_ethnicity_id = fields.Many2one(comodel_name="th.ethnicity", string="Dân tộc",
                                      compute="_compute_partner_address_non_store",
                                      store=False, compute_sudo=True, tracking=True, readonly=True)
    th_birthday = fields.Date(string="Ngày sinh", compute="_compute_partner_address_non_store",
                              store=False, compute_sudo=True, tracking=True, readonly=True)
    th_religion_id = fields.Many2one(comodel_name="th.religion", string="Tôn giáo",
                                     compute="_compute_partner_address_non_store",
                                     store=False, compute_sudo=True, tracking=True, readonly=True)
    th_ward_id = fields.Many2one(comodel_name='th.country.ward', string='Phường/ Xã',
                                 compute="_compute_partner_address_non_store", readonly=True,
                                 domain="[('th_district_id', '=?', th_district_id), ('th_district_id.th_state_id', '=?', state_id)]",
                                 store=False, compute_sudo=True, tracking=True)
    th_district_id = fields.Many2one(comodel_name='th.country.district', string='Quận/ Huyện',
                                     domain="[('th_state_id', '=?', state_id)]",
                                     compute="_compute_partner_address_non_store",
                                     readonly=True, store=False, compute_sudo=True, tracking=True)
    th_graduation_system_id = fields.Many2one(comodel_name="th.graduation.system", string="Hệ tốt nghiệp",
                                              tracking=True, copy=False)
    th_caregiver_in_CRM_id = fields.Many2one('res.users', string='Người Phụ Trách Cơ Hội')
    # th_crm_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội CRM")
    th_CRM_refund_has_been_created = fields.Boolean('Đã tạo đơn rút học phí bên CRM', default=False)
    th_source_group_id = fields.Many2one(comodel_name="th.source.group", string="Nhóm nguồn")
    th_customer_code_gf = fields.Char(string="Mã Khách Hàng",)
    th_old_partner_id = fields.Many2one('res.partner')
    # name_id_sequence = fields.Char(copy=False)
    th_opportunity_code_crm = fields.Char(string='Mã cơ hội', store=True)
    th_customer_code_aum = fields.Char(string='Mã khách hàng')
    is_vstep = fields.Boolean(string="VSTEP", store=True)
    is_visible_student_status = fields.Boolean(compute="_compute_visibility_fields")
    # th_admissions_station_id = fields.Many2one(string="Trạm tuyển sinh", related='th_crm_lead_id.th_admissions_station_id', store=True)
    th_local = fields.Selection(string="Đối tượng", related="th_partner_id.th_local", store=True)
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.depends("th_temp_user_id", "th_start_date", "th_end_date")
    def _compute_temp_state(self):
        today = fields.Date.today()
        for rec in self:
            rec.th_is_temp_active = (
                    rec.th_temp_user_id
                    and rec.th_start_date
                    and rec.th_end_date
                    and rec.th_start_date <= today <= rec.th_end_date
            )
    # Cron trả về người phụ trách ban đầu khi hết hạn phân công tạm thời
    @api.model
    def _cron_revert_temp_assignments(self):
        today = fields.Date.today()

        # Tìm sinh viên có người phụ trách tạm thời và đã hết hạn
        expired_students = self.search([
            ('th_temp_user_id', '!=', False),
            ('th_end_date', '<', today),
        ])

        for student in expired_students:
            # Hết hạn thì xóa người phụ trách tạm thời
            student.write({
                'th_temp_user_id': False,
                'th_start_date': False,
                'th_end_date': False,
            })
        return True

    @api.depends('th_status', 'th_status_vstep', 'is_vstep')
    def _compute_visibility_fields(self):
        for rec in self:
            rec.is_visible_student_status = bool(rec.th_status or rec.th_status_vstep)

    @api.onchange('is_vstep')
    def _onchange_is_vstep(self):
        if self.is_vstep:
            self.th_status = False
        else:
            self.th_status_vstep = False

    @api.depends('th_partner_id')
    def _compute_title(self):
        """ compute the new values when partner_id has changed """
        for lead in self:
            if not lead.title or lead.th_partner_id.title:
                lead.title = lead.th_partner_id.title

    @api.depends('th_partner_id')
    def _compute_function(self):
        """ compute the new values when partner_id has changed """
        for lead in self:
            if not lead.function or lead.th_partner_id.function:
                lead.function = lead.th_partner_id.function

    def _prepare_address_values_from_partner(self, partner):
        # Sync all address fields from partner, or none, to avoid mixing them.
        if partner and any(partner[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC):
            values = {f: partner[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC}
        else:
            values = {f: self[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC + PARTNER_ADDRESS_FIELDS_TO_SYNC_NONE_STORE}
        return values

    def _prepare_address_values_from_partner_none_store(self, partner):
        # Sync all address fields from partner, or none, to avoid mixing them.
        if partner and any(partner[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC_NONE_STORE):
            values = {f: partner[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC_NONE_STORE}
        else:
            values = {f: self[f] for f in PARTNER_ADDRESS_FIELDS_TO_SYNC + PARTNER_ADDRESS_FIELDS_TO_SYNC_NONE_STORE}
        return values

    @api.depends('th_partner_id')
    def _compute_partner_address_values(self):
        """ Sync all or none of address fields """
        for lead in self:
            lead.update(lead._prepare_address_values_from_partner(lead.th_partner_id))

    @api.depends('th_partner_id')
    def _compute_partner_address_non_store(self):
        """ Sync all or none of address fields """
        for lead in self:
            lead.update(lead._prepare_address_values_from_partner_none_store(lead.th_partner_id))

    def update_th_last_check(self):
        self.update({'th_last_check': fields.Datetime.now()})

    def _compute_sale_order_count_in_student(self):
        self.sale_order_count = len(
            self.env['sale.order'].search([('partner_id', '=', self.th_partner_id.id), ('th_sale_order', '=', 'srm')]))

    def _compute_learning_ticket_count(self):
        for rec in self:
            rec.learning_ticket_count = self.env['th.learning.ticket'].search_count([('th_partner_id', '=', rec.id)])

    def _compute_tuition_ticket_count(self):
        for rec in self:
            rec.tuition_ticket_count = self.env['th.tuition.ticket'].search_count([('th_partner_id', '=', rec.id)])

    # def _compute_invoice_count(self):
    #     for rec in self:
    #         rec.invoice_count = len(self.env['account.move'].search([('partner_id', '=', rec.th_student_id.id)]))

    def action_view_student_profile(self):
        self.ensure_one()
        return {
            'name': 'Hồ sơ',
            'view_mode': 'form',
            'res_model': 'th.student.profile',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_th_student_id': self.id, 'no_create': False},
            'res_id': self.th_student_profile_id.id,
            'domain': [('id', '=', self.th_student_profile_id.id)],
        }

    def action_view_learning_ticket(self):
        self.ensure_one()
        # if len(self.th_learning_care_ids) == 1:
        #     return {
        #         'name': 'Phiếu Chăm Sóc Học Tập',
        #         'view_mode': 'form',
        #         'res_model': 'th.learning.ticket',
        #         'type': 'ir.actions.act_window',
        #         'target': 'current',
        #         'res_id': self.th_learning_care_ids.id,
        #     }
        # else:
        return {
            'name': 'Phiếu Chăm Sóc Học Tập',
            'view_mode': 'tree,form',
            'res_model': 'th.learning.ticket',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('th_partner_id', '=', self.id)],
        }

    def action_view_tuition_ticket(self):
        self.ensure_one()
        # if len(self.th_tuition_care_ids) == 1:
        #     return {
        #         'name': 'Phiếu Chăm Sóc Học Phí',
        #         'view_mode': 'form',
        #         'res_model': 'th.tuition.ticket',
        #         'type': 'ir.actions.act_window',
        #         'target': 'current',
        #         'res_id': self.th_tuition_care_ids.id,
        #     }
        # else:
        return {
            'name': 'Phiếu Chăm Sóc Học Phí',
            'view_mode': 'tree,form',
            'res_model': 'th.tuition.ticket',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('th_partner_id', '=', self.id)],
        }

    def action_view_sale_order(self):
        return {
            'name': 'Đơn hàng',
            'view_mode': 'tree,form',
            'res_model': 'sale.order',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'context': {'sale_order_srm': True,'refund_order_srm': True},
            'domain': [('partner_id', '=', self.th_partner_id.id), ('th_sale_order', '=', 'srm')],
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
            if not vals.get('th_customer_code_aum'):
                vals['th_customer_code_aum'] = self.env['res.partner'].search([('id', '=', vals.get('th_partner_id'))]).th_customer_code
        res = super().create(vals_list)
        for rec in res:
            rec.th_partner_id.th_check_module = True
        duplicate_students = self.env['th.student'].search(
            [('th_student_code', '=', res.th_student_code), ('id', '!=', res.id), ('th_student_code', '!=', False)])
        if duplicate_students:
            raise ValidationError(
                "Mã sinh viên đã trùng với sinh viên %r" % duplicate_students.mapped('th_partner_id.name'))
        for vals in res:
            if not vals.name:
                # vals['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.student')
                # vals.name = '[' + vals['name_id_sequence'] + '] ' + vals.th_partner_id.name
                if vals.th_code:
                    vals.name = '[' + vals.th_code + '] ' + vals.th_partner_id.name
                if vals.th_customer_code_gf:
                    vals.name = '[' + vals.th_customer_code_gf + '] ' + vals.th_partner_id.name
        return res

    # def action_increase_semester(self):
    #     self.ensure_one()
    #     self.th_semester += 1

    def action_last_check(self):
        self.ensure_one()
        self.th_last_check = fields.Datetime.now()

    # def action_view_invoice(self):
    #     return {
    #         'name': _('Hóa Đơn'),
    #         'view_mode': 'tree,form',
    #         'res_model': 'account.move',
    #         'view_id': False,
    #         'type': 'ir.actions.act_window',
    #         'target': 'current',
    #         'context': {'create': False},
    #         'domain': [('partner_id', '=', self.th_student_id.id)],
    #     }

    def action_open_import_study_result(self):
        return {
            'name': _('Import Study Result'),
            'view_mode': 'form',
            'res_model': 'th.import.study.result',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    @api.depends('th_origin_id')
    def _compute_major_id_domain(self):
        for rec in self:
            domain = []
            if rec.th_origin_id:
                th_origin = self.env['th.university.major'].search([('th_origin_id', '=', rec.th_origin_id.id)]).mapped(
                    'th_major_id').ids
                domain.append(('id', 'in', th_origin))
            rec.th_domain_major = json.dumps(domain)

    def action_change_semester(self):
        return {
            'name': _('Cập Nhật Kỳ Học'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.change.semester.wizard',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_ids': self.ids},
        }

    def write(self, vals):
        if 'th_partner_id' in vals:
            for rec in self:
                rec.th_old_partner_id = rec.th_partner_id
        if 'th_status_category_id' in vals and vals.get('th_status_category_id'):
            for rec in self:
                vals['th_last_check'] = fields.Date.today()
        if 'th_status' in vals and vals['th_status'] == 'stop_learning':
            vals['th_stop_learning_date'] = fields.Date.today()
        if 'th_status' in vals and vals['th_status'] != 'stop_learning':
            vals['th_stop_learning_date'] = False
        res = super().write(vals)
        if 'th_partner_id' in vals:
            vals['th_check_module'] = True
        return res

    @api.depends('th_origin_id')
    def action_domain_th_origin(self):
        for rec in self:
            domain = []
            origin = self.env['th.origin'].search([('th_module_ids.name', '=', 'SRM')]).ids
            domain.append(('id', 'in', origin))
            rec.th_domain_origin = json.dumps(domain)

    @api.depends('th_user_id')
    def action_domain_th_user_id(self):
        for rec in self:
            domain = []
            all_members = self.env['th.srm.team'].search([]).mapped('member_ids').ids
            all_leader = self.env['th.srm.team'].search([]).mapped('user_id').ids
            domain.append(('id', 'in', all_members+all_leader))
            rec.th_domain_person_in_charge = json.dumps(domain)

    @api.onchange('th_semester')
    def _depends_for_semester(self):
        for rec in self:
            if not rec.is_vstep:
                rec.th_status_category_id = False
                rec.th_fee_status = False
                rec.th_paid_address = False

    # @api.depends('th_user_id')
    # def _compute_th_manager_of_user_ids(self):
    #     for rec in self:
    #         rec.th_manager_of_user_ids = False
    #         if rec.th_user_id:
    #             parent_team = self.env['th.srm.team'].sudo().search([('member_ids', 'in', rec.th_user_id.ids)])
    #             rec.srm_team_id = parent_team.id if parent_team else False
    #             rec.th_manager_of_user_ids = parent_team.mapped('user_id').id

    @api.depends('th_study_result_ids')
    def compute_number_of_credits(self):
        self.th_number_of_credits = sum(self.th_study_result_ids.mapped('th_number_of_credits'))

    @api.depends('th_status_vstep')
    def _compute_domain_student_status_vstep(self):
        for rec in self:
            if rec.th_status_vstep:
                rec.th_domain_student_status_vstep = json.dumps(
                    [('th_status_vstep', '=', rec.th_status_vstep)]
                )
            else:
                rec.th_domain_student_status_vstep = json.dumps([])

    @api.depends('is_vstep', 'th_status', 'th_status_vstep', 'th_on_learning_vstep', 'th_stop_learning_vstep',
                 'th_completed_learning_vstep')
    def _compute_domain_student_status_particular(self):
        for rec in self:
            domain = []
            if rec.is_vstep:
                # Trường hợp là VSTEP
                if rec.th_status_vstep:
                    domain.append(('th_status_vstep', '=', rec.th_status_vstep))
            else:
                # Trường hợp không phải VSTEP
                if rec.th_status:
                    student_status_particular = self.env['th.status.student.particular'].search(
                        [('th_status', '=', rec.th_status)]).ids
                    domain.append(('id', 'in', student_status_particular))

            rec.th_domain_student_status_particular = json.dumps(domain) if domain else json.dumps([])

    @api.onchange('is_vstep', 'th_status', 'th_status_vstep')
    def _onchange_student_status_fields(self):
        if self.is_vstep:
            if not self.th_status_vstep:
                self.th_student_status_particular = False
        else:
            if not self.th_status:
                self.th_student_status_particular = False

    @api.onchange('th_status_vstep', 'th_on_learning_vstep', 'th_stop_learning_vstep', 'th_completed_learning_vstep')
    def _onchange_th_status_vstep(self):
        if self.th_status_vstep:
            domain = [('th_status_vstep', '=', self.th_status_vstep)]
            if self.th_status_vstep == 'on_learning' and self.th_on_learning_vstep:
                domain.append(('th_on_learning_vstep', '=', self.th_on_learning_vstep))
            elif self.th_status_vstep == 'stop_learning' and self.th_stop_learning_vstep:
                domain.append(('th_stop_learning_vstep', '=', self.th_stop_learning_vstep))
            elif self.th_status_vstep == 'completed' and self.th_completed_learning_vstep:
                domain.append(('th_completed_learning_vstep', '=', self.th_completed_learning_vstep))

            return {'domain': {'th_student_status_particular': domain}}
        else:
            return {'domain': {'th_student_status_particular': []}}

    @api.onchange('th_status_vstep', 'th_on_learning_vstep', 'th_stop_learning_vstep', 'th_completed_learning_vstep')
    def _onchange_detail_fields(self):
        self.th_student_status_particular = ""

    @api.depends('th_fee_status')
    def fee_status_particular_domain(self):
        for rec in self:
            domain = []
            if rec.th_fee_status:
                fee_status_particular = self.env['th.fee.status.particular'].search(
                    [('th_fee_status', '=', rec.th_fee_status)]).ids
                domain.append(('id', 'in', fee_status_particular))
            rec.th_domain_fee_status_particular = json.dumps(domain)

    @api.onchange('th_status')
    def onchange_th_status(self):
        if self.th_student_status_particular:
            self.th_student_status_particular = False
            self.th_care_schedule_of_defer = False
            self.th_stop_learning_particular = False

    @api.onchange('th_fee_status')
    def onchange_th_fee_status(self):
        if self.th_fee_status_particular:
            self.th_fee_status_particular = False

    def action_create_sale_order_from_student(self):
        return {
            'name': _('Đơn hàng'),
            'view_mode': 'form',
            'res_model': 'sale.order',
            'target': 'new',
            'type': 'ir.actions.act_window',
            'context': {'default_partner_id': self.th_partner_id.id,
                        'default_th_srm_school': self.th_origin_id.id,
                        'default_th_srm_major': self.th_major_id.id,
                        'default_th_srm_class': self.th_class,
                        'default_th_srm_specialization_class': self.th_specialization_class,
                        'default_th_srm_lead_id': self.id,
                        'default_th_srm_phone': self.th_partner_phone,
                        'default_th_srm_email': self.th_partner_email,
                        'default_th_sale_order': 'srm',
                        }
        }

    def action_select_student_create_learning_period(self):
        active_student_ids = self.env['th.student'].browse(self.env.context.get('active_ids'))
        self.env['th.learning.period'].search([('id', '=', self._context['active_id'])]).th_list_student_selected = active_student_ids

    def unlink(self):
        for rec in self:
            if len(rec.th_partner_id.th_srm_lead_ids) <= 1:
                rec.th_partner_id.th_check_module = True
        return super(StudentCare, self).unlink()


class StudentProfile(models.Model):
    _inherit = "th.student.profile"

    th_student_id = fields.Many2one(comodel_name="th.student", string="Sinh viên")


class StudentStatus(models.Model):
    _name = "th.student.status"
    _description = "Tình Trạng Học Tập"

    name = fields.Char('Tình trạng Học Tập', required=True)
    th_status_detail_ids = fields.One2many('th.student.status.detail', 'th_student_status_id',
                                           string='Tình trạng học tập chi tiết')
    note = fields.Char('Ghi chú')

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên Tình trạng Học Tập không được trùng, kiểm tra lại!")


class StudyResult(models.Model):
    _name = "th.study.result"
    _description = "Kết Quả Học Tập"

    th_subject_id = fields.Many2one(comodel_name='th.subject', string='Môn Học')
    th_student_code = fields.Char('Mã sinh viên')
    th_semester = fields.Char('Học kỳ')
    th_attendance_score = fields.Float('Điểm chuyên cần')
    th_test_score_1 = fields.Float('Điểm kiểm tra 1')
    th_test_score_2 = fields.Float('Điểm kiểm tra 2')
    th_student_id = fields.Many2one('th.student', string='Sinh viên')
    th_learning_ticket_id = fields.Many2one('th.learning.ticket', string='Phiếu học tập')
    th_exam_conditions = fields.Selection([('eligible', 'Đạt'), ('ineligible', 'Chưa đạt')], string='Điều kiện thi')
    th_number_of_credits = fields.Float(related='th_subject_id.number_of_credits', string="Số tín chỉ")
