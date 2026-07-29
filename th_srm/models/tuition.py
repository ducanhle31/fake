from odoo import models, fields, _, api, exceptions
from odoo.exceptions import ValidationError
import json
from datetime import date
from odoo.exceptions import UserError
import openpyxl
from io import BytesIO
import base64
from datetime import datetime
import pytz
from uuid import uuid4


class TuitionPeriod(models.Model):
    _name = "th.tuition.period"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Đợt Thu Học Phí"
    _mailing_enabled = True

    name = fields.Char('Tên', required=1)
    th_status = fields.Selection([('draft', 'Nháp'), ('posted', 'Đã tạo phiếu học phí'), ('complete', 'Hoàn thành')],
                                 string='Trạng thái', default='draft', copy=False)
    th_user_id = fields.Many2one('res.users', string="Người Tạo Đợt", required=1,
                                 default=lambda self: self.env.user.id)
    th_start_date = fields.Date('Ngày Bắt Đầu', required=True)
    th_end_date = fields.Date('Ngày Kết Thúc')
    th_product_id = fields.Many2one('product.product', string='Sản Phẩm')
    th_student_ids = fields.Many2many('th.student', 'th_tuition_period_id', string='Danh Sách Sinh Viên')
    invoice_ids = fields.One2many('account.move', 'tuition_period_id', string='Hóa Đơn')
    th_ballot_type = fields.Many2one('th.ballot.type', string='Loại phiếu')
    th_team_user = fields.Selection(string="Chia cơ hội", selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')],
                                    default="team")
    th_individual_id = fields.Many2one(comodel_name="res.users", string="Cá nhân")
    th_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm")
    th_user_team_id = fields.Many2one(comodel_name="th.srm.team", string="Đội nhóm người thực hiện",store=True)
    th_tuition_ticket_ids = fields.One2many(comodel_name='th.tuition.ticket', inverse_name='th_tuition_period_id',
                                            string='Phiếu học phí')
    tuition_ticket_count = fields.Integer(compute='_compute_tuition_ticket_count')
    th_list_student_in_tuition_period_ids = fields.One2many('th.list.student.in.tuition.period','th_tuition_period_id',string='Danh sách sinh viên trong đợt học phí')
    file = fields.Binary(string='Upload File')
    file_name = fields.Char()
    is_outside_working_hours = fields.Boolean(
        compute="_compute_is_outside_working_hours", store=False
    )
    th_fee_period_type = fields.Selection(
        selection=[
            ('hp', 'SRM.HP'),
            ('hpbsqt', 'SRM.HPBSQT'),
            ('hptt', 'SRM.HPTT'),
            ('hphl', 'SRM.HPHL'),
            ('lpmm', 'SRM.LPMM'),
            ('lptl', 'SRM.LPTL'),
            ('hpqp', 'SRM.HPQP'),
        ],
        string='Loại đợt thu',
    )

    def _compute_is_outside_working_hours(self):
        vn_tz = pytz.timezone("Asia/Ho_Chi_Minh")
        for record in self:
            current_hour = datetime.now(pytz.utc).astimezone(vn_tz).hour
            record.is_outside_working_hours = not (6 <= current_hour < 18)
    @api.onchange('th_team_user')
    def _onchange_team_or_user(self):
        if self.th_team_user == 'team':
            self.th_individual_id = False
        if self.th_team_user == 'individual':
            self.th_team_id = False

    # @api.depends('th_user_id')
    # def _compute_th_user_team_id(self):
    #     for rec in self:
    #         if rec.th_user_id:
    #             team_user = self.env['th.srm.team'].search([('member_ids','in',rec.th_user_id.ids)])
    #             if team_user:
    #                 rec.th_user_team_id = team_user
    #             else:
    #                 rec.th_user_team_id = False

    def action_open_tuition_period(self):
        return {
            'name': ('Import Học Phí'),
            'view_mode': 'form',
            'res_model': 'th.tuition.period.wizard',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'context': {'tuition_period_id': self.id},
            'target': 'new',
        }

    def action_create_sale_order(self, tuition_ids):
        tuition_ids = tuition_ids.filtered(lambda t: not t.sale_order_ids and t.th_product_id)

        if not tuition_ids:
            raise ValidationError('Không có sản phẩm để tạo đơn hàng!')

        val_list = [{
            'partner_id': t.th_partner_id.th_partner_id.id,
            'date_order': self.th_start_date,
            'th_semester': t.th_semester,
            'order_line': [(0, 0, {
                'product_id': t.th_product_id.id,
                'product_uom_qty': t.th_quantity,
                'price_unit': t.th_amount,
            })],
            'state': 'sale',
            'tuition_ticket_id': t.id,
            'th_srm_lead_id': t.th_partner_id.id,
            'user_id': t.th_user_id.id,
            'th_sale_order': 'srm',
        } for t in tuition_ids]

        res = self.env['sale.order'].sudo().with_context(sale_order_from_srm=True).create(val_list)

        for rec in res:
            rec.name = f'SRM-{rec.name}'

        return res

    def action_view_tuition_ticket(self):
        self.ensure_one()
        return {
            'name': 'Phiếu Chăm Sóc Học Phí',
            'view_mode': 'tree,form',
            'res_model': 'th.tuition.ticket',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('th_tuition_period_id', '=', self.id)],
        }

    def _compute_tuition_ticket_count(self):
        for rec in self:
            rec.tuition_ticket_count = self.env['th.tuition.ticket'].search_count([('th_tuition_period_id', '=', rec.id)])

    # def action_create_invoice(self, student_id):
    #     self.ensure_one()
    #     val_list = []
    #     line_ids = [(5, 0, 0), (0, 0, {
    #         'product_id': self.th_product_id.id,
    #         'price_unit': student_id.th_amount,
    #     })]
    #     val_list.append({'move_type': 'out_invoice',
    #                      'partner_id': student_id.th_partner_id.id,
    #                      'invoice_line_ids': line_ids,
    #                      'tuition_period_id': self.id,
    #                      'invoice_date': self.th_start_date,
    #                      'th_srm_lead_id': student_id.id})
    #     res = self.env['account.move'].sudo().create(val_list)
    #     res.th_account_move = 'srm'
    #     res.action_post()
    #     self.sudo().write({'th_status': 'posted'})

    def action_create_tuition_ticket(self):
        if self.th_list_student_in_tuition_period_ids:
            tuition_ids = self.env['th.tuition.ticket']
            for rec in self.th_list_student_in_tuition_period_ids:
                val_list = {'th_tuition_period_id': self.id,
                            'name': self.name,
                            'th_partner_id': rec.sudo().th_student_id.id,
                            'th_partner_email': rec.sudo().th_student_id.th_partner_email,
                            'th_partner_phone': rec.sudo().th_student_id.th_partner_phone,
                            'th_code': rec.sudo().th_student_id.th_code,
                            'th_student_code': rec.sudo().th_student_id.th_student_code,
                            'th_identifier_code': rec.th_identifier_code,
                            'th_class': rec.th_class,
                            'th_semester': rec.th_semester,
                            'th_quantity': rec.th_quantity,
                            'th_amount': rec.th_amount,
                            'th_fee_status': rec.sudo().th_student_id.th_fee_status or 'undone',
                            # 'th_fee_status_particular': rec.th_student_id.th_fee_status_particular,
                            'th_ballot_type': self.th_ballot_type.id,
                            'th_care_schedule_date_from': self.th_start_date,
                            'th_care_schedule_date_to': self.th_end_date,
                            'th_product_id': rec.th_product_id.id,
                            'th_user_id': rec.th_caregiver.id,
                            'th_list_student_in_tuition_period_id': rec.id,
                            'th_subject_ids': [(6, 0, rec.th_subject_ids.ids)],
                            'th_credit_unit_price': rec.th_credit_unit_price
                            }
                tuition_ids |= self.env['th.tuition.ticket'].sudo().with_context(create_tuition_ticket_from_period=True).create(val_list)
            chunk_list = [tuition_ids[i:i + 100] for i in range(0, len(tuition_ids), 100)]
            for chunk in chunk_list:
                self.with_delay(channel='root.transaction').action_create_sale_order(chunk)
            self.sudo().write({'th_status': 'posted'})
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _(
                        'Phiếu học phí và đơn hàng đang được hệ thống xử lý, vui lòng chờ và quay lại kiểm tra sau. Trong thời gian chờ bạn hoàn toàn có thể xử lý các tác vụ khác'),
                    'message': '',
                    'type': 'info',
                    'sticky': False,
                    'next': {'type': 'ir.actions.act_window_close'}
                }
            }
        else:
            raise ValidationError(_("Bạn chưa có sinh viên nào để tạo phiếu, vui lòng Import sinh viên!!!"))

    # def _on_tuition_done(self, tuition_ticket, student):
    #     # Sau khi tạo ticket thành công, tạo sale order
    #     self.with_delay().action_create_sale_order(student, tuition_ticket)

    # hàm kiểm tra ngày hết hạn của đợt chăm sóc học phí
    def action_check_expiration_date_of_tuition_period(self):
        for rec in self:
            if rec.th_end_date < date.today() and rec.th_tuition_ticket_ids:
                rec.th_status = 'complete'

    # tạo phiếu học phí thủ công
    def action_create_manual_tuition_ticket(self):
        return {
            'name': _('Tạo phiếu học phí thủ công'),
            'view_mode': 'form',
            'res_model': 'th.tuition.ticket',
            'view_id': False,
            'context': {'default_th_tuition_period_id': self.id,
                        'is_manual_tuition_ticket': True,
                        'default_th_care_schedule_date_from':self.th_start_date,
                        'default_th_care_schedule_date_to': self.th_end_date},
            'type': 'ir.actions.act_window',
            'target': 'new',
        }

    def action_import_student_list(self):
        if not self.file:
            raise UserError("Vui lòng tải lên tập tin của bạn !!!")
        try:
            decoded_data = base64.decodebytes(self.file)
            workbook = openpyxl.load_workbook(BytesIO(decoded_data), data_only=True)
        except Exception:
            raise UserError('Tính năng chỉ hỗ trợ các tập tin dạng excel !!!')

        sheet = workbook.active
        cr = self.env.cr
        line_vals = []
        students_data = {}

        # --- Gom dữ liệu nhiều dòng của cùng 1 sinh viên ---
        for row_idx in range(2, sheet.max_row + 1):
            row_values = [cell.value for cell in sheet[row_idx]]
            if len(row_values) != 14:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Import không thành công :<',
                        'message': 'File không chuẩn mẫu, vui lòng kiểm tra lại',
                        'type': 'warning',
                        'sticky': False,
                        'next': {'type': 'ir.actions.act_window_close'}
                    }
                }

            student_code = str(row_values[2]) if row_values[2] else None
            subject_code = row_values[12]

            # Nếu dòng này là dòng tiếp theo (trống mã SV nhưng có môn học)
            if not student_code and subject_code:
                last_student = next(reversed(students_data), None)
                if last_student:
                    students_data[last_student]['subject_codes'].append(subject_code)
                continue

            # Nếu là dòng mới có mã sinh viên
            if student_code:
                students_data[student_code] = {
                    'row': row_values,
                    'subject_codes': [subject_code] if subject_code else [],
                }

        # --- Xử lý từng sinh viên ---
        for student_code, data in students_data.items():
            row_values = data['row']
            subject_codes = data['subject_codes']

            # Check product
            cr.execute("SELECT id FROM product_product WHERE default_code = %s LIMIT 1", (row_values[6],))
            product = cr.fetchone()
            if not product:
                raise UserError("Không tìm thấy mã sản phẩm %r." % row_values[6])

            if not isinstance(row_values[7], (int, float)):
                raise UserError('Vui lòng nhập kiểu số cho cột Số lượng!')
            if not isinstance(row_values[9], (int, float)) or row_values[9] <= 0:
                raise UserError('Giá vốn phải là số và > 0!')

            # Check caregiver
            cr.execute("""
                SELECT u.id 
                FROM res_users u
                JOIN res_partner p ON u.partner_id = p.id
                WHERE p.name = %s
            """, (row_values[11],))
            caregivers = cr.fetchall()
            if len(caregivers) > 1:
                raise UserError('Đang có nhiều hơn 1 tài khoản có tên %r trên hệ thống, vui lòng kiểm tra lại' % row_values[11])
            caregiver_id = caregivers[0][0] if caregivers else False

            # Check sinh viên
            cr.execute("SELECT id FROM th_student WHERE th_student_code = %s", (student_code,))
            students = cr.fetchall()
            if not students:
                raise UserError('Không tìm thấy sinh viên mã %r.' % student_code)
            if len(students) > 1:
                raise UserError('Mã sinh viên %r bị trùng.' % student_code)
            student_id = students[0][0]

            self.env.cr.execute("SELECT is_vstep FROM th_student WHERE th_student_code = %s LIMIT 1", (student_code,))
            result = self.env.cr.fetchone()
            if result and result[0]:
                raise UserError(
                    "Sinh viên có mã %r đang là sinh viên thuộc VSTEP, vui lòng không import cùng đợt tạo phiếu học phí." % student_code
                )

            # Check môn học
            subject_ids = []
            for code in subject_codes:
                cr.execute("SELECT id FROM th_subject WHERE subject_code = %s LIMIT 1", (code,))
                subject = cr.fetchone()
                if not subject:
                    raise UserError("Không tìm thấy môn học %r." % code)
                subject_ids.append(subject[0])

            tuition = self.th_list_student_in_tuition_period_ids.sudo().create({
                'th_student_id': student_id,
                'th_code': row_values[0],
                'th_identifier_code': row_values[3],
                'th_class': row_values[4],
                'th_product_id': product[0],
                'th_quantity': row_values[7],
                'th_uom': row_values[8],
                'th_amount': row_values[9],
                'th_semester': row_values[10],
                'th_caregiver': caregiver_id,
                'th_tuition_period_id': self.id,
                'th_subject_ids': [(6, 0, subject_ids)],
                'th_credit_unit_price': row_values[13],
            })

            self.env['th.student'].browse(student_id).sudo().write({'th_fee_status': False})
            line_vals.append(tuition.id)

        self.sudo().write({'th_list_student_in_tuition_period_ids': [(6, 0, line_vals)]})

        if line_vals:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Import thành công !!!',
                    'message': 'Tập tin đã được import thành công.',
                    'type': 'success',
                    'sticky': False,
                    'next': {'type': 'ir.actions.act_window_close'}
                }
            }
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Import không thành công :(',
                'message': 'Đã có lỗi khi import, vui lòng kiểm tra lại file',
                'type': 'warning',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}
            }
        }

    def get_tuition_fee_template(self):
        return {
            'type': 'ir.actions.act_url',
            'name': _('Student List'),
            'url': 'th_srm/static/src/excel/import HP 1710.xlsx',
            'target': 'new',
        }


class TuitionCare(models.Model):
    _name = "th.tuition.ticket"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Phiếu Chăm Sóc Học Phí"
    _order = "th_last_check desc"

    name = fields.Char()
    th_partner_id = fields.Many2one('th.student', string='Sinh Viên')
    th_student_name = fields.Char(string='Sinh viên', related="th_partner_id.th_student_name")
    th_partner_email = fields.Char(string="Email", related="th_partner_id.th_partner_email", tracking=True, store=True)
    th_partner_phone = fields.Char(string="Điện thoại", related="th_partner_id.th_partner_phone", store=True)
    th_partner_phone2 = fields.Char(string="Điện thoại2", related="th_partner_id.th_partner_phone2", store=True)
    th_code = fields.Char(string='Mã khách hàng', related="th_partner_id.th_code", store=True)
    th_student_code = fields.Char(string='Mã sinh viên (Trường)', related="th_partner_id.th_student_code", store=True)
    th_identifier_code = fields.Char('Mã định danh', tracking=True)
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
    th_tuition_period_id = fields.Many2one(comodel_name='th.tuition.period', string='Đợt học phí', required=True, ondelete='restrict')
    th_create_period = fields.Many2one(related='th_tuition_period_id.th_user_id', store=True)
    th_status_status_id = fields.Many2one(string="Tình trạng gọi", comodel_name="th.status.category", domain="[('th_type', '=?', 'srm')]")
    th_status_status_detail_id = fields.Many2one(comodel_name="th.status.detail", string="Trạng thái chi tiết",domain="[('th_status_category_id', '=?', th_status_status_id)]")
    th_learning_status_id = fields.Many2one('th.student.status', string='Tình trạng học tập', tracking=True, related='th_partner_id.th_learning_status_id')
    th_status_detail_id = fields.Many2one('th.student.status.detail', string='Tình Trạng học tập chi tiết', tracking=True, related='th_partner_id.th_status_detail_id')
    th_manager_of_user_id = fields.Many2one(comodel_name='res.users', string='Đội trưởng của người chăm sóc',
                                             store=True)
    th_manager_of_create_period = fields.Many2one(comodel_name='res.users', string='Đội trưởng của người tạo phiếu',
                                                   store=True)
    th_product_id = fields.Many2one('product.product', string='Sản Phẩm')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    th_quantity = fields.Float('Số lượng', readonly=False, tracking=True)
    th_amount = fields.Monetary('Học Phí', readonly=False, tracking=True)
    th_status_payment = fields.Boolean(string="Tình trạng thanh toán", compute="_compute_th_status_payment")
    sale_order_count = fields.Integer('Số Đơn Hàng', compute='_compute_sale_order_count')
    sale_order_ids = fields.One2many(comodel_name='sale.order', inverse_name='tuition_ticket_id', string='Đơn hàng')
    name_id_sequence = fields.Char(copy=False)
    th_semester = fields.Char('Kỳ học', tracking=True)
    th_fee_status = fields.Selection([('undone', 'Chưa hoàn thành'), ('done', 'Hoàn thành')],
                                     string='Trạng Thái Học Phí', readonly=False, tracking=True, store=True,
                                     default='undone')
    th_fee_status_particular_id = fields.Many2one('th.fee.status.particular', string="Trạng thái học phí chi tiết", tracking=True, readonly=False)
    th_domain_fee_status_particular_tuition = fields.Char(compute="fee_status_detail_particular_domain")
    th_team_of_user_id = fields.Many2one('th.srm.team', string='Đội của người chăm sóc',
                                          store=True)
    th_team_of_create_period_id = fields.Many2one('th.srm.team', string='Đội của người tạo phiếu',
                                                   store=True)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(), tracking=True)
    th_birthday = fields.Date(string="Ngày sinh", related="th_partner_id.th_partner_birthday", store=True)
    th_specialization_class = fields.Char('Lớp chuyên ngành', related="th_partner_id.th_specialization_class", store=True)
    th_list_student_in_tuition_period_id = fields.Many2one('th.list.student.in.tuition.period', string='Từng bản ghi trong danh sách sinh viên import ở đợt', store=True)
    th_customer_code_aum = fields.Char(string='Mã khách hàng', related="th_partner_id.th_customer_code_aum", store=True)
    th_opportunity_code_crm = fields.Char(string='Mã cơ hội',related="th_partner_id.th_opportunity_code_crm", store=True)
    th_subject_ids = fields.Many2many('th.subject', string="Môn học")
    th_subject_code = fields.Char('Mã môn', compute="_compute_subject_info", store=True)
    th_number_of_credits = fields.Char('Số tín chỉ', compute="_compute_subject_info", store=True)
    th_credit_unit_price = fields.Monetary('Số tiền của 1 tín chỉ', tracking=True)
    readonly_domain = fields.Char(compute="_compute_readonly_domain")
    th_caregiver_SRM = fields.Many2one('res.users', string='Người Chăm Sóc bên th.student', store=True, related="th_partner_id.th_user_id")
    # Hiện tại logic SRM chỉ có 1 đơn hàng duy nhất, nếu sau có thay đổi số lượng đơn hàng của SRM cần chỉnh sửa lại các trường này
    th_total_received = fields.Monetary(string='Số tiền thừa', related="sale_order_ids.th_total_received")
    th_total_received_excessive = fields.Monetary(string='Số tiền thực thu', related="sale_order_ids.th_total_received_excessive")
    th_total_missing = fields.Monetary(string='Số tiền thiếu', related="sale_order_ids.th_total_missing")
    th_fee_period_type = fields.Selection(
        selection=[
            ('hp', 'SRM.HP'),
            ('hpbsqt', 'SRM.HPBSQT'),
            ('hptt', 'SRM.HPTT'),
            ('hphl', 'SRM.HPHL'),
            ('lpmm', 'SRM.LPMM'),
            ('lptl', 'SRM.LPTL'),
            ('hpqp', 'SRM.HPQP'),
        ],
        related='th_tuition_period_id.th_fee_period_type',
        string='Loại đợt thu', store=True,
    )

    th_uuid = fields.Char(string='UUID', copy=False, index=True, readonly=True)
    
    @api.constrains('th_quantity', 'th_amount')
    def _check_quantity_amount_positive(self):
        for rec in self:
            if rec.th_quantity <= 0:
                raise ValidationError("Số lượng phải lớn hơn 0!")
            if rec.th_amount <= 0:
                raise ValidationError("Học phí phải lớn hơn 0!")

    def _compute_readonly_domain(self):
        for rec in self:
            is_srm_user = rec.env.user.has_group('th_srm.group_srm_user')
            is_manager_or_admin = (
                rec.env.user.has_group('th_srm.group_srm_manager')
                or rec.env.user.has_group('th_srm.group_srm_admin')
            )
            if (
                is_srm_user
                and not is_manager_or_admin
                and rec.sudo().th_partner_id.th_user_id == rec.env.user
                and rec.sudo().th_user_id != rec.env.user
            ):
                rec.readonly_domain = json.dumps([])
            else:
                rec.readonly_domain = False

    def _compute_sale_order_count(self):
        for rec in self:
            rec.sale_order_count = len(rec.sale_order_ids)

    @api.depends('th_fee_status')
    def fee_status_detail_particular_domain(self):
        for rec in self:
            domain = []
            if rec.th_fee_status:
                fee_status_particular = self.env['th.fee.status.particular'].search(
                    [('th_fee_status', '=', rec.th_fee_status)]).ids
                domain.append(('id', 'in', fee_status_particular))
            rec.th_domain_fee_status_particular_tuition = json.dumps(domain)
    @api.onchange('th_status_status_id')
    def onchange_th_call_status(self):
        if self.th_status_status_detail_id and self.th_status_status_detail_id.id not in self.th_status_status_id.th_status_detail_ids.ids:
            self.th_status_status_detail_id = False

    # @api.depends('th_user_id', 'th_create_period')
    # def _compute_th_team_leader_ids(self):
    #     for rec in self:
    #         rec.th_manager_of_user_id = False
    #         rec.th_manager_of_create_period = False
    #         if rec.th_user_id:
    #             rec.th_team_of_user_id = self.env['th.srm.team'].search([('member_ids', 'in', rec.th_user_id.ids)])
    #             rec.th_team_of_create_period_id = self.env['th.srm.team'].search([('member_ids', 'in', rec.th_create_period.ids)])
                # rec.th_manager_of_user_id = parent_team_user_id.user_id.id
                # rec.th_manager_of_create_period = parent_team_create_period.user_id.id

    @api.depends('sale_order_ids')
    def _compute_th_status_payment(self):
        for rec in self:
            invoices = rec.sale_order_ids.invoice_ids
            if not invoices:
                rec.th_status_payment = False
                continue

            payment_statuses = invoices.mapped('th_payment_status')
            payment_statuses = [s for s in payment_statuses if s]

            rec.th_status_payment = bool(payment_statuses) and 'not_paid' not in payment_statuses

    def action_view_sale_order(self):
        return {
            'name': _('Đơn Hàng'),
            'view_mode': 'tree,form',
            'res_model': 'sale.order',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'current',
            'context': {'sale_order_srm': True, 'refund_order_srm':True},
            'domain': [('tuition_ticket_id', '=', self.id)],
        }

    # @api.model
    # def create(self, vals_list):
    #     if vals_list.get('name'):
    #         vals_list['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.tuition.ticket')
    #         vals_list['name'] = "[SRM.HP" + vals_list['name_id_sequence'] + "]" + "-" + vals_list['name']
    #     elif not vals_list.get('name') and self._context['default_th_tuition_period_id']:
    #         vals_list['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.tuition.ticket')
    #         name_period = self.env['th.tuition.period'].search([('id', '=', self._context['default_th_tuition_period_id'])])
    #         vals_list['name'] = "[SRM.HP" + vals_list['name_id_sequence'] + "]" + "-" + name_period.name
    #     res = super(TuitionCare, self).create(vals_list)
    #     if res._context.get('is_manual_tuition_ticket'):
    #         res.th_partner_id.th_fee_status = False
    #         res.action_create_sale_order_in_manual_tuition_ticket()
    #     return res

    # Mapping theo mã xuất xứ (th.origin.th_code) -> Trạng thái học phí chi tiết
    _DONE_FEE_STATUS_PARTICULAR_BY_ORIGIN = {
        'TNU': 'Nộp đủ tại AUM',
        'TNUT': 'Nộp đủ tại AUM',
        'AOF': 'Nộp đủ tại đối tác',
        'TUAF': 'Nộp đủ tại AUM',
        'HCCT': 'Nộp đủ tại AUM',
        'ULSA': 'Nộp đủ tại AUM',
    }

    def _get_fee_status_particular_map(self, names, fee_status='done'):
        """
        Trả về dict: {tên_trạng_thái_chi_tiết: record th.fee.status.particular}
        """
        if not names:
            return {}
        records = self.env['th.fee.status.particular'].search([
            ('th_fee_status', '=', fee_status),
            ('th_fee_status_particular', 'in', list(names)),
        ])
        return {r.th_fee_status_particular: r for r in records}

    def _auto_set_fee_status_particular_done(self):
        """
        Auto set th_fee_status_particular_id khi th_fee_status = done,
        dựa theo mã xuất xứ
        """
        target_recs = self.filtered(lambda r: r.th_fee_status == 'done' and r.th_origin_id)
        if not target_recs:
            return

        # Lấy toàn bộ label cần tìm theo batch
        code_by_rec = {}
        labels_needed = set()

        for rec in target_recs:
            origin_code = (rec.th_origin_id.th_code or '').strip().upper()
            code_by_rec[rec.id] = origin_code
            label = self._DONE_FEE_STATUS_PARTICULAR_BY_ORIGIN.get(origin_code)
            if label:
                labels_needed.add(label)
        if not labels_needed:
            return

        # Query 1 lần cho tất cả label
        particular_map = self._get_fee_status_particular_map(labels_needed, fee_status='done')

        # Update từng record nếu cần
        for rec in target_recs:
            origin_code = code_by_rec.get(rec.id)
            label = self._DONE_FEE_STATUS_PARTICULAR_BY_ORIGIN.get(origin_code)
            if not label:
                continue

            particular_rec = particular_map.get(label)
            if not particular_rec:
                # Chưa cấu hình dữ liệu "Trạng thái học phí chi thiết" tương ứng -> bỏ qua
                continue

            if rec.th_fee_status_particular_id.id != particular_rec.id:
                rec.with_context(skip_auto_fee_status_particular=True).write({
                    'th_fee_status_particular_id': particular_rec.id
                })

    @api.onchange('th_fee_status')
    def _onchange_auto_fee_status_particular_done(self):
        """
        Đổi ngay trên giao diện khi user chọn trạng thái học phí.
        """
        if self.th_fee_status_particular_id:
            self.th_fee_status_particular_id = False

        target_recs = self.filtered(lambda r: r.th_fee_status == 'done' and r.th_origin_id)
        if not target_recs:
            return

        labels_needed = set()
        rec_label_map = {}

        for rec in target_recs:
            origin_code = (rec.th_origin_id.th_code or '').strip().upper()
            label = self._DONE_FEE_STATUS_PARTICULAR_BY_ORIGIN.get(origin_code)
            if label:
                rec_label_map[rec.id] = label
                labels_needed.add(label)

        particular_map = self._get_fee_status_particular_map(labels_needed, fee_status='done')

        for rec in target_recs:
            label = rec_label_map.get(rec.id)
            if not label:
                continue
            particular_rec = particular_map.get(label)
            if particular_rec:
                rec.th_fee_status_particular_id = particular_rec
                
    def copy(self, default=None):
        default = dict(default or {})

        default.update({
            'th_fee_status': 'undone',
            'th_fee_status_particular_id': False,
        })

        return super(TuitionCare, self).copy(default)
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
            if vals.get('name'):
                vals['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.tuition.ticket')
                vals['name'] = "[SRM.HP" + vals['name_id_sequence'] + "]" + "-" + vals['name']
            elif not vals.get('name') and self._context.get('default_th_tuition_period_id'):
                vals['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.tuition.ticket')
                name_period = self.env['th.tuition.period'].browse(self._context['default_th_tuition_period_id'])
                vals['name'] = "[SRM.HP" + vals['name_id_sequence'] + "]" + "-" + name_period.name
            elif not vals.get('name') and vals.get('th_tuition_period_id'):
                vals['name_id_sequence'] = self.env['ir.sequence'].next_by_code('th.tuition.ticket') or ''
                period = self.env['th.tuition.period'].browse(vals['th_tuition_period_id'])
                period_name = period.name if period else ''
                vals['name'] = "[SRM.HP" + str(vals['name_id_sequence']) + "]" + "-" + period_name

        res = super(TuitionCare, self.sudo()).create(vals_list)

        if self._context.get('is_manual_tuition_ticket'):
            for rec in res:
                rec.th_partner_id.th_fee_status = False
                rec.action_create_sale_order_in_manual_tuition_ticket()
        elif not self._context.get('create_tuition_ticket_from_period'):
            for rec in res:
                if rec.th_product_id and rec.th_partner_id:
                    rec.th_partner_id.th_fee_status = False
                    rec.action_create_sale_order_in_manual_tuition_ticket()

        # create xong chạy auto set (cover cả API/import)
        res._auto_set_fee_status_particular_done()
        return res

    def action_create_sale_order_in_manual_tuition_ticket(self):
        self.ensure_one()
        if not self.th_product_id:
            raise ValidationError('Không có sản phẩm để tạo đơn hàng!')
        val_list = []
        order_line = [(5, 0, 0), (0, 0, {
            'product_id': self.th_product_id.id,
            'product_uom_qty': self.th_quantity,
            'price_unit': self.th_amount,
        })]
        val_list.append({'partner_id': self.th_partner_id.th_partner_id.id,
                         'date_order': self.th_care_schedule_date_from,
                         'th_semester': self.th_semester,
                         'order_line': order_line,
                         'state': 'sale',
                         'tuition_ticket_id': self.id,
                         'th_srm_lead_id': self.th_partner_id.id,
                         'user_id': self.th_user_id.id,
                         'th_sale_order': 'srm',
                         })
        res = self.env['sale.order'].sudo().create(val_list)
        # res.th_sale_order = 'srm'
        res.name = 'SRM-' + res.name
        # self.sudo().write({'th_status': 'posted'})

    @api.depends('th_subject_ids')
    def _compute_subject_info(self):
        for rec in self:
            if rec.th_subject_ids:
                # danh sách code thuần
                rec.th_subject_code = ", ".join(rec.th_subject_ids.mapped('subject_code'))
                # ghép cặp code + tín chỉ
                pairs = ["%s (%s)" % (sub.subject_code, sub.number_of_credits) for sub in rec.th_subject_ids]
                rec.th_number_of_credits = ", ".join(pairs)
            else:
                rec.th_subject_code = False
                rec.th_number_of_credits = False

    def write(self, vals):
        if self.env.context.get('skip_state_set'):
            return super(TuitionCare, self).write(vals)
        # Lưu lại value subject nếu sửa
        old_subjects_map = {}
        if 'th_subject_ids' in vals:
            for rec in self:
                old_subjects_map[rec.id] = rec.th_subject_ids.mapped('name')

        res = super(TuitionCare, self).write(vals)

        # Gọi hàm cập nhật trạng thái học phí chi tiết
        if (not self.env.context.get('skip_auto_fee_status_particular')
                and ({'th_fee_status', 'th_origin_id'} & set(vals.keys()))):
            self._auto_set_fee_status_particular_done()

        qty_in = 'th_quantity' in vals
        amt_in = 'th_amount' in vals
        qty = vals.get('th_quantity')
        amount = vals.get('th_amount') if amt_in else None

        for rec in self:
            SaleOrder = self.env['sale.order'].sudo()
            AccountMove = self.env['account.move'].sudo()

            so = SaleOrder.browse(rec.sale_order_ids.ids)
            inv = AccountMove.browse(so.invoice_ids.ids)
            price = amount if amt_in else rec.th_amount

            line_vals = {}
            if qty_in:
                line_vals['product_uom_qty'] = qty
            if qty_in or amt_in:
                line_vals['price_unit'] = price
            if line_vals:
                so.sudo().order_line.write(line_vals)

            inv_line_vals = {}
            if qty_in:
                inv_line_vals['quantity'] = qty
            if qty_in or amt_in:
                inv_line_vals['price_unit'] = price
            if inv and inv_line_vals:
                inv.sudo().invoice_line_ids.write(inv_line_vals)

            if 'th_semester' in vals:
                so.write({'th_semester': vals['th_semester']})
                if inv:
                    inv.write({'th_semester': vals['th_semester']})

            if 'th_fee_status' in vals:
                rec.sudo().th_partner_id.write({'th_fee_status': vals['th_fee_status']})
            if 'th_fee_status_particular_id' in vals:
                rec.sudo().th_partner_id.write({'th_fee_status_particular': vals['th_fee_status_particular_id']})

            if 'th_subject_ids' in vals:
                old_subjects = old_subjects_map.get(rec.id, [])
                new_subjects = rec.th_subject_ids.mapped('name')  # sau khi đã ghi
                if set(old_subjects) != set(new_subjects):
                    rec.message_post(
                        body=_("<b>Môn học thay đổi từ:</b> %s → %s") % (
                            ", ".join(old_subjects) or "Không có",
                            ", ".join(new_subjects) or "Không có"
                        ),
                        subtype_xmlid="mail.mt_note"
                    )

            if rec.th_status_payment and rec.state != 'completed':
                rec.with_context(skip_state_set=True).write({'state': 'completed'})

        return res

    # @api.depends('th_partner_id')
    # def compute_in_tuition_ticket_from_student(self):
    #     for rec in self:
    #         rec.th_status_status_id = rec.th_partner_id.th_status_category_id
    #         rec.th_status_status_detail_id = rec.th_partner_id.th_status_status_detail_id
    #         rec.th_learning_status_id = rec.th_partner_id.th_learning_status_id
    #         rec.th_status_detail_id = rec.th_partner_id.th_status_detail_id

    def action_change_fee_status(self):
        return {
            'name': _('Cập Nhật Trạng Thái Học Phí'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.change.fee.status.wizard',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_ids': self.ids},
        }

    def action_change_quantity(self):
        return {
            'name': _('Cập Nhật Số Lượng'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.change.quantity.wizard',
            'view_type': 'form',
            'view_mode': 'form',
            'target': 'new',
            'context': {'active_ids': self.ids},
        }

class ListStudentInTuitionPeriod(models.Model):
    _name = "th.list.student.in.tuition.period"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Danh Sách Sinh Viên Trong Đợt Học Phí"

    th_student_id = fields.Many2one('th.student', string='Sinh Viên', required=1)
    th_code = fields.Char('Mã khách hàng', required=1, related="th_student_id.th_code", store=True)
    th_student_code = fields.Char('Mã sinh viên (Trường)', related="th_student_id.th_student_code", store=True)
    th_product_id = fields.Many2one('product.product', string='Sản Phẩm')
    th_quantity = fields.Float('Số lượng')
    th_uom = fields.Char('Đơn vị tính')
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.user.company_id.currency_id)
    th_amount = fields.Monetary('Học Phí')
    th_identifier_code = fields.Char('Mã định danh')
    th_class = fields.Char('Khóa')
    th_semester = fields.Char('Kỳ/Slot')
    th_caregiver = fields.Many2one('res.users', string='Người Chăm Sóc Phiếu Học Phí')
    th_tuition_period_id = fields.Many2one('th.tuition.period', string='Đợt học phí')
    th_fee_status = fields.Selection([('undone', 'Chưa hoàn thành'), ('done', 'Hoàn thành')],
                                     string='Trạng Thái Học Phí', default='undone')
    th_customer_code_aum = fields.Char(string='Mã khách hàng', related="th_student_id.th_customer_code_aum", store=True)
    th_subject_ids = fields.Many2many('th.subject', string="Môn học")
    th_subject_code = fields.Char('Mã môn', store=True)
    th_number_of_credits = fields.Char('Số tín chỉ', store=True)
    th_credit_unit_price = fields.Monetary('Số tiền của 1 tín chỉ')

    @api.model
    def create(self, vals):
        if vals.get('th_subject_ids'):
            subject_ids = vals['th_subject_ids'][0][2]
            subjects = self.env['th.subject'].browse(subject_ids)
            vals['th_subject_code'] = ", ".join(subjects.mapped('subject_code'))
            vals['th_number_of_credits'] = ", ".join(
                str(credit) for credit in subjects.mapped('number_of_credits')
            )
        return super().create(vals)
