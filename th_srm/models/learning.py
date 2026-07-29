import base64

import openpyxl
from io import BytesIO

from odoo import models, fields, api, exceptions, _
import json
from datetime import date
from uuid import uuid4
from odoo.exceptions import UserError


class LearningPeriod(models.Model):
    _name = "th.learning.period"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Đợt Chăm Sóc Học Tập"

    name = fields.Char('Tên', required=1)
    th_status = fields.Selection([('draft', 'Nháp'), ('created_ticket', 'Đã tạo phiếu học tập'), ('complete', 'Hoàn thành')],
                                 string='Trạng thái', default='draft', copy=False)
    th_user_id = fields.Many2one('res.users', string="Người Thực Hiện", required=1, default=lambda self: self.env.user.id)
    th_user_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm người thực hiện",store=True)
    th_start_date = fields.Date('Ngày Bắt Đầu', required=True)
    th_end_date = fields.Date('Ngày Kết Thúc')
    th_origin_id = fields.Many2one('th.origin', string='Trường')
    th_major_id = fields.Many2many('th.major', string='Ngành')
    th_number_contact = fields.Integer('Số sinh viên tìm được', compute="_compute_th_number_contact", default=0)
    th_domain_major = fields.Char(compute="_compute_major_id_domain")
    th_team_user = fields.Selection(string="Chia cơ hội", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')],
                                    default="team")
    th_individual_id = fields.Many2one(comodel_name="res.users", string="Cá nhân")
    th_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm")
    th_ballot_type = fields.Many2one('th.ballot.type', string='Loại phiếu', required=1)
    th_learning_ticket_ids = fields.One2many(comodel_name='th.learning.ticket',inverse_name='th_learning_period_id', string='Phiếu học tập')
    learning_ticket_count = fields.Integer(compute='_compute_learning_ticket_count')
    th_list_student_selected = fields.Many2many('th.student')
    th_list_student_in_learning_period_ids = fields.One2many(
        'th.list.student.in.learning.period',
        'th_learning_period_id',
        string='Danh sách sinh viên trong đợt học tập'
    )
    file = fields.Binary(string='Upload File')
    file_name = fields.Char()

    @api.depends('th_list_student_selected')
    def _compute_th_number_contact(self):
        for rec in self:
            if rec.th_list_student_selected:
                rec.th_number_contact = len(rec.th_list_student_selected)
            else:
                rec.th_number_contact = 0

    # @api.depends('th_user_id')
    # def _compute_th_user_team_id(self):
    #     for rec in self:
    #         if rec.th_user_id:
    #             team_user = self.env['th.srm.team'].search([('member_ids','in',rec.th_user_id.ids)])
    #             if team_user:
    #                 rec.th_user_team_id = team_user
    #             else:
    #                 rec.th_user_team_id = False

    # @api.depends('th_origin_id')
    # def _compute_major_id_domain(self):
    #     for rec in self:
    #         domain = []
    #         if rec.th_origin_id:
    #             th_origin = self.env['th.university.major'].search([('th_origin_id', '=', rec.th_origin_id.id)]).mapped(
    #                 'th_major_id').ids
    #             domain.append(('id', 'in', th_origin))
    #         rec.th_domain_major = json.dumps(domain)

    @api.onchange('th_team_user')
    def _onchange_team_or_user(self):
        if self.th_team_user == 'team':
            self.th_individual_id = False
        if self.th_team_user == 'individual':
            self.th_team_id = False

    def action_create_learning_ticket(self):
        if self.th_list_student_in_learning_period_ids:
            for rec in self.th_list_student_in_learning_period_ids.th_student_id:
                val_list = {'th_learning_period_id': self.id,
                            'name': self.name,
                            'th_partner_id': rec.id,
                            'th_partner_email': rec.th_partner_email,
                            'th_partner_phone': rec.th_partner_phone,
                            'th_code': rec.th_code,
                            'th_student_code': rec.th_student_code,
                            'th_class': rec.th_class,
                            'th_ballot_type': self.th_ballot_type.id,
                            'th_care_schedule_date_from': self.th_start_date,
                            'th_care_schedule_date_to': self.th_end_date,
                            'th_status': rec.th_status,
                            'th_student_status_particular': rec.th_student_status_particular.id,
                            'th_status_category_id': rec.th_status_category_id.id,
                            'th_internship_detail_id': rec.th_internship_detail_id.id,
                            'th_exempted_sub': rec.th_exempted_sub,
                            'th_exempted_sub_detail_id': rec.th_exempted_sub_detail_id.id,
                            'th_study_result_ids': [[6, 0, rec.th_study_result_ids.ids]],
                            'th_care_schedule_of_defer': rec.th_care_schedule_of_defer.id,
                            'th_reason_stop_learning': rec.th_reason_stop_learning,
                            'th_stop_learning_date': rec.th_stop_learning_date,
                            'is_vstep': rec.is_vstep,
                            'th_status_vstep': rec.th_status_vstep,
                            'th_on_learning_vstep': rec.th_on_learning_vstep,
                            'th_stop_learning_vstep': rec.th_stop_learning_vstep,
                            'th_completed_learning_vstep': rec.th_completed_learning_vstep
                            }
                if self.th_team_user == 'individual':
                    val_list['th_user_id'] = self.th_individual_id.id
                elif self.th_team_user == 'team':
                    th_team_id = self._context.get('th_team_id') or self.th_team_id
                    member_ids = self.th_team_id.member_ids.ids
                    member_ids.sort()
                    if len(member_ids) == 0:
                        raise exceptions.UserError(
                            _("Đội/Nhóm '%s' chưa có thành viên. Vui lòng thêm thành viên vào nhóm để thực hiện chức năng này",
                              self.th_team_id.name))
                    th_flag = json.loads(self.th_team_id.th_flag)
                    flag = th_flag[0]
                    val_list['th_user_id'] = member_ids[flag]
                    flag = (flag + 1) % len(member_ids)
                    th_team_id.th_flag = json.dumps([flag, member_ids[flag]])
                rec = self.env['th.learning.ticket'].sudo().create(val_list)
                if rec:
                    self.sudo().write({'th_status': 'created_ticket'})
        # return rec

    def action_check_expiration_date_of_learning_period(self):
        for rec in self:
            if rec.th_end_date < date.today():
                rec.th_status = 'complete'

    # def action_view_details_students_find(self):
    #     exist_partner = []
    #     if self.th_origin_id:
    #         exist_partner = self.env['th.student'].search(
    #             [('th_origin_id', '=', self.th_origin_id.id), ('th_semester', '!=', False)])
    #         if self.th_major_id:
    #             exist_partner = self.env['th.student'].search(
    #                 [('th_origin_id', '=', self.th_origin_id.id), ('th_major_id', 'in', self.th_major_id.ids),
    #                  ('th_semester', '!=', 0)])
    #         # domain = exist_partner
    #     return {
    #         'name': _('View details students find'),
    #         'view_mode': 'tree',
    #         'res_model': 'th.student',
    #         'view_id': self.env.ref('th_srm.th_student_view_tree').id,
    #         'type': 'ir.actions.act_window',
    #         'context': {'from_learning_period': True,'create': False,},
    #         'target': 'new',
    #         'domain': [('id', 'in', exist_partner.ids)],
    #     }

    def action_view_learning_ticket(self):
        self.ensure_one()
        return {
            'name': 'Phiếu Chăm Sóc Học Tập',
            'view_mode': 'tree,form',
            'res_model': 'th.learning.ticket',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('th_learning_period_id', '=', self.id)],
        }

    def _compute_learning_ticket_count(self):
        for rec in self:
            rec.learning_ticket_count = self.env['th.learning.ticket'].search_count([('th_learning_period_id', '=', rec.id)])

    # @api.onchange('th_origin_id')
    # def onchange_major_by_school(self):
    #     if self.th_major_id:
    #         self.th_major_id = False

    def action_import_student_learning_list(self):
        if not self.file:
            raise UserError("Vui lòng tải lên tập tin !!!")

        try:
            decoded_data = base64.decodebytes(self.file)
            workbook = openpyxl.load_workbook(BytesIO(decoded_data), data_only=True)
        except Exception:
            raise UserError('Chỉ hỗ trợ tập tin Excel !!!')

        sheet = workbook.active
        cr = self.env.cr
        created_ids = []

        for row_idx in range(2, sheet.max_row + 1):
            row_values = [cell.value for cell in sheet[row_idx]]

            # Lấy dữ liệu từ file (A-E)
            code = row_values[0]  # Mã KH
            full_name = row_values[1]  # Họ tên (Không dùng để xử lý)
            student_code = row_values[2]
            course = row_values[3]  # Khóa
            class_name = row_values[4]  # Lớp

            # Bỏ qua dòng trống
            if not student_code:
                continue

            # Tìm sinh viên
            cr.execute("SELECT id FROM th_student WHERE th_student_code = %s", (student_code,))
            students = cr.fetchall()

            if not students:
                raise UserError("Không tìm thấy sinh viên mã %r." % student_code)

            if len(students) > 1:
                raise UserError("Mã sinh viên %r bị trùng." % student_code)

            student_id = students[0][0]

            # Tạo bản ghi
            line = self.th_list_student_in_learning_period_ids.sudo().create({
                'th_student_id': student_id,
                'th_course': course,
                'th_class': class_name,
                'th_learning_period_id': self.id,
            })

            created_ids.append(line.id)

        # Gán toàn bộ One2many
        if created_ids:
            self.sudo().write({
                'th_list_student_in_learning_period_ids': [(6, 0, created_ids)]
            })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': 'Import danh sách sinh viên thành công!',
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

    def get_learning_period_template(self):
        return {
            'type': 'ir.actions.act_url',
            'name': _('Student List In Learning Period'),
            'url': 'th_srm/static/src/excel/Template_Đợt_học_tập_ver1.xlsx',
            'target': 'new',
        }


class LearningCare(models.Model):
    _name = "th.learning.ticket"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Phiếu chăm sóc học tập"
    _order = "th_last_check desc"

    name = fields.Char('Tên phiếu')
    th_partner_id = fields.Many2one('th.student', string='Sinh Viên', required=1)
    th_partner_email = fields.Char(string="Email", related="th_partner_id.th_partner_email", tracking=True, store=True)
    th_partner_phone = fields.Char(string="Điện thoại", related="th_partner_id.th_partner_phone", store=True)
    th_partner_phone2 = fields.Char(string="Điện thoại 2", related="th_partner_id.th_partner_phone2", store=True)
    th_code = fields.Char(string='Mã Sinh Viên (AUM)', related="th_partner_id.th_code", store=True)
    th_student_code = fields.Char(string='Mã sinh viên (Trường)', related="th_partner_id.th_student_code", store=True)
    th_origin_id = fields.Many2one(string='Trường', related="th_partner_id.th_origin_id", store=True)
    th_major_id = fields.Many2one(string='Ngành', related="th_partner_id.th_major_id", store=True)
    th_class = fields.Char(string='Khóa', related="th_partner_id.th_class", store=True)
    th_user_id = fields.Many2one('res.users', string='Người Chăm Sóc SRM', tracking=True)
    state = fields.Selection(
        selection=[('receive', 'Tiếp nhận'),
                   ('handle', 'Xử lý'),
                   ('cancel', 'Hủy bỏ'),
                   ('completed', 'Hoàn thành')],
        string="Trạng thái",
        default='receive', tracking=True
    )
    th_care_schedule_date_from = fields.Date('Lịch Chăm Sóc Từ Ngày')
    th_care_schedule_date_to = fields.Date('Lịch Chăm Sóc Đến Ngày')
    th_ballot_type = fields.Many2one('th.ballot.type', string='Loại phiếu')
    th_ballot_status_id = fields.Many2one('th.ballot.status', string='Trạng thái phiếu học tập', domain="[('th_ballot_type_id', '=', th_ballot_type)]")
    th_learning_period_id = fields.Many2one(comodel_name='th.learning.period', string='Đợt học tập', ondelete='restrict')
    th_create_period = fields.Many2one(related='th_learning_period_id.th_user_id', store=True)
    th_status_status_id = fields.Many2one(string="Tình trạng gọi", related='th_partner_id.th_status_category_id', store=True)
    th_status_status_detail_id = fields.Many2one(related='th_partner_id.th_status_status_detail_id',
                                                 string="Tình trạng chi tiết", store=True)
    th_learning_status_id = fields.Many2one('th.student.status', string='Tình trạng học tập', tracking=True,
                                            related='th_partner_id.th_learning_status_id', store=True)
    th_status_detail_id = fields.Many2one('th.student.status.detail', string='Tình Trạng học tập chi tiết',
                                          tracking=True, related='th_partner_id.th_status_detail_id', store=True)
    th_manager_of_user_id_learning = fields.Many2one(comodel_name='res.users', string='Đội trưởng của người chăm sóc',
                                             store=True)
    th_manager_of_create_period_learning = fields.Many2one(comodel_name='res.users', string='Đội trưởng của người tạo phiếu',
                                                   store=True)
    name_id_sequence = fields.Char(copy=False)
    th_team_of_user_id = fields.Many2one('th.srm.team', string='Đội của người chăm sóc', store=True)
    th_team_of_create_period_id = fields.Many2one('th.srm.team', string='Đội của người tạo phiếu', store=True)
    th_is_current_care_user = fields.Boolean(
        string='Là người chăm phiếu hiện tại',
        compute='_compute_th_is_current_care_user'
    )
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(), tracking=True)
    th_birthday = fields.Date(string="Ngày sinh", related="th_partner_id.th_birthday", store=True)
    th_specialization_class = fields.Char('Lớp chuyên ngành', related="th_partner_id.th_specialization_class", store=True)
    th_status = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'),
         ('graduated', 'Tốt Nghiệp'), ('defer', 'Bảo Lưu'),
         ('close_station', 'Đóng trạm'), ('finish_course', 'Kết Thúc Khóa Học')], 
        string='Tình Trạng Sinh Viên', 
        related="th_partner_id.th_status",
        tracking=True,
        )
    th_stop_learning_particular = fields.Selection([('stop_learning_decided', 'Ngưng Học Đã Có Quyết Định'),
                                                    ('stop_learning_undecided', 'Ngưng Học Chưa Có Quyết Định')],
                                                   related="th_partner_id.th_stop_learning_particular",
                                                   string='Tình Trạng Ngưng Học Chi Tiết')
    is_vstep = fields.Boolean(string="VSTEP", store=True, related="th_partner_id.is_vstep")
    th_status_vstep = fields.Selection(
        [('on_learning', 'Đang Học'), ('stop_learning', 'Ngưng Học'), ('completed', 'Kết thúc khóa học')],
        related="th_partner_id.th_status_vstep",
        string='Tình Trạng Sinh Viên Vstep', tracking=True)
    th_on_learning_vstep = fields.Selection([('learning_normal', 'Bình thường'),
                                             ('learning_risk', 'Nguy cơ')],
                                            related="th_partner_id.th_on_learning_vstep",
                                            string='Tình Trạng Đang Học Chi Tiết')
    th_stop_learning_vstep = fields.Selection([('stop_learning_by_student', 'Ngưng Học Do Vấn Đề Học Viên'),
                                               ('stop_learning_by_system', 'Ngưng Học Do Hệ Thống, Học Liệu'),
                                               ('stop_learning_by_other', 'Ngưng Học Do Các Vấn Đề Hỗ Trợ')],
                                              related="th_partner_id.th_stop_learning_vstep",
                                              string='Tình Trạng Ngưng Học Chi Tiết')
    th_completed_learning_vstep = fields.Selection([('completed_learning', 'Hoàn thành khóa học'),
                                                    ('uncompleted_learning', 'Chưa hoàn thành khóa học')],
                                                   related="th_partner_id.th_completed_learning_vstep",
                                                   string='Tình Trạng Kết Thúc Khóa Học Chi Tiết')
    th_cc_vstep_status = fields.Selection(
        [
            ('has_cc', 'Đã có CC'),
            ('interested_vstep', 'Quan tâm Vstep'),
            ('no_cc', 'Chưa có CC')
        ],
        string='Tình trạng CC Vstep',
        tracking=True
    )
    th_student_status_particular = fields.Many2one('th.status.student.particular',
                                                   string='Tình trạng chi tiết sinh viên', 
                                                   related="th_partner_id.th_student_status_particular",
                                                   tracking=True)
    th_status_category_id = fields.Many2one(string="Tình trạng gọi", comodel_name="th.status.category",
                                            domain="[('th_type', '=?', 'srm')]", 
                                            related="th_partner_id.th_status_category_id", tracking=True)
    th_internship_detail_id = fields.Many2one('th.internship.conditions', string='Điều kiện thực tập chi tiết',
                                              related="th_partner_id.th_internship_detail_id",
                                              tracking=True)
    th_exempted_sub = fields.Char('Tình trạng miễn môn', related="th_partner_id.th_exempted_sub", tracking=True)
    th_exempted_sub_detail_id = fields.Many2one('th.exempted.subject', string='Tình trạng miễn môn chi tiết',
                                                related="th_partner_id.th_exempted_sub_detail_id",
                                                tracking=True)
    th_study_result_ids = fields.One2many('th.study.result', 'th_learning_ticket_id', string='Kết Quả Học Tập', tracking=True)
    th_care_schedule_of_defer = fields.Many2one('th.care.schedule.of.defer', string='Lịch chăm sóc bảo lưu/ngừng học',
                                                related="th_partner_id.th_care_schedule_of_defer")
    th_reason_stop_learning = fields.Char('Lý do ngưng học', related="th_partner_id.th_reason_stop_learning")
    th_stop_learning_date = fields.Date('Ngày Ngưng Học', tracking=True, related="th_partner_id.th_stop_learning_date")
    th_domain_student_status_particular = fields.Char(compute="student_status_particular_domain")
    th_opportunity_code_crm = fields.Char(string='Mã cơ hội', related="th_partner_id.th_opportunity_code_crm",
                                          store=True)
    th_customer_code_aum = fields.Char(string='Mã khách hàng', related="th_partner_id.th_customer_code_aum", store=True)
    th_semester = fields.Selection([('0', 'L0'),
                                    ('1', 'L1'),
                                    ('2', 'L2'),
                                    ('3', 'L3'),
                                    ('4', 'L4'),
                                    ('5', 'L5'),
                                    ('6', 'L6'),
                                    ('7', 'L7'),
                                    ('8', 'L8'),
                                    ('9', 'L9')], related="th_partner_id.th_semester", store=True)
    
    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)

    @api.onchange('th_ballot_type')
    def _onchange_th_ballot_type(self):
        self.th_ballot_status_id = False

    @api.onchange('th_status_status_id')
    def onchange_th_call_status(self):
        if self.th_status_status_detail_id and self.th_status_status_detail_id.id not in self.th_status_status_id.th_status_detail_ids.ids:
            self.th_status_status_detail_id = False

    @api.depends('th_user_id')
    def _compute_th_is_current_care_user(self):
        current_user = self.env.user
        for rec in self:
            rec.th_is_current_care_user = bool(rec.th_user_id and rec.th_user_id == current_user)

    # @api.depends('th_user_id', 'th_create_period')
    # def _compute_th_team_leader_ids_learning(self):
    #     for rec in self:
    #         rec.th_manager_of_user_id_learning = False
    #         rec.th_manager_of_create_period_learning = False
    #         if rec.th_user_id:
    #             rec.th_team_of_user_id = self.env['th.srm.team'].search([('member_ids', 'in', rec.th_user_id.ids)])
    #             rec.th_team_of_create_period_id = self.env['th.srm.team'].search([('member_ids', 'in', rec.th_create_period.ids)])

                # rec.th_manager_of_user_id_learning = parent_team_user_id.user_id.id
                # rec.th_manager_of_create_period_learning = parent_team_create_period.user_id.id

    # @api.model
    # def create(self, vals_list):
    #     vals_list['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.learning.ticket')
    #     vals_list['name'] = "[SRM.HT" + vals_list['name_id_sequence'] + "]" + "-" + vals_list['name']
    #     res = super(LearningCare, self).create(vals_list)
    #     return res

    @api.model_create_multi
    def create(self, values_list):
        for values in values_list:
            if not values.get('th_uuid'):
                values['th_uuid'] = str(uuid4())
            values['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.learning.ticket')
            values['name'] = "[SRM.HT" + values['name_id_sequence'] + "]" + "-" + values['name']
        res = super().create(values_list)
        return res

    def write(self, values):
        for rec in self:
            if values.get('th_status'):
                rec.sudo().th_partner_id.th_status = values.get('th_status')
                if values['th_status'] == 'stop_learning':
                    values['th_stop_learning_date'] = fields.Date.today()
                elif values['th_status'] != 'stop_learning':
                    values['th_stop_learning_date'] = False
            if values.get('th_student_status_particular'):
                rec.sudo().th_partner_id.th_student_status_particular = values.get('th_student_status_particular')
            if values.get('th_status_category_id'):
                rec.sudo().th_partner_id.th_status_category_id = values.get('th_status_category_id')
            if values.get('th_internship_detail_id'):
                rec.sudo().th_partner_id.th_internship_detail_id = values.get('th_internship_detail_id')
            if values.get('th_exempted_sub'):
                rec.sudo().th_partner_id.th_exempted_sub = values.get('th_exempted_sub')
            if values.get('th_exempted_sub_detail_id'):
                rec.sudo().th_partner_id.th_exempted_sub_detail_id = values.get('th_exempted_sub_detail_id')
            if values.get('th_care_schedule_of_defer'):
                rec.sudo().th_partner_id.th_care_schedule_of_defer = values.get('th_care_schedule_of_defer')
            if values.get('th_reason_stop_learning'):
                rec.sudo().th_partner_id.th_reason_stop_learning = values.get('th_reason_stop_learning')
            if values.get('th_stop_learning_date'):
                rec.sudo().th_partner_id.th_stop_learning_date = values.get('th_stop_learning_date')
        return super(LearningCare, self).write(values)

    @api.depends('th_status','th_stop_learning_particular')
    def student_status_particular_domain(self):
        for rec in self:
            domain = []
            if rec.th_status:
                student_status_particular = self.env['th.status.student.particular'].search(
                    [('th_status', '=', rec.th_status)]).ids
                if rec.th_stop_learning_particular:
                    student_status_particular = self.env['th.status.student.particular'].search(
                    [('th_stop_learning_particular', '=', rec.th_stop_learning_particular)]).ids
                domain.append(('id', 'in', student_status_particular))
            rec.th_domain_student_status_particular = json.dumps(domain)

class ListStudentInLearningPeriod(models.Model):
    _name = "th.list.student.in.learning.period"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Danh sách SV trong đợt học tập"

    th_student_id = fields.Many2one('th.student', string='Sinh viên', required=True)
    th_code = fields.Char('Mã KH', related="th_student_id.th_code", store=True)
    th_student_code = fields.Char('Mã sinh viên', related="th_student_id.th_student_code", store=True)
    th_class = fields.Char('Lớp')
    th_course = fields.Char('Khóa')

    th_learning_period_id = fields.Many2one('th.learning.period', string='Đợt học tập', required=True)
