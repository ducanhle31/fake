from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import date, timedelta
from odoo.http import request


class ThContract(models.Model):
    _inherit = 'hr.contract'

    # Thông tin cá nhân 
    th_birthday = fields.Date(string='Ngày sinh', related='employee_id.birthday')
    th_place_of_birth = fields.Char(string='Nơi sinh', related='employee_id.place_of_birth')
    th_job_title = fields.Char(string='Nghề nghiệp', related='employee_id.job_title')
    th_permanent_residence = fields.Char(string='Địa chỉ thường trú', related='employee_id.th_place_of_permanent_residence')

    # Thông tin CCCD 
    th_identification_id = fields.Char(string='Căn cước công dân', related='employee_id.identification_id')
    th_issued_date = fields.Date(string='Ngày cấp', related='employee_id.th_issued_date')
    th_place_of_issued = fields.Char(string='Nơi cấp', related='employee_id.th_place_of_issued')

    # Thông tin lao động 
    th_labor_number = fields.Char(string='Số lao động (nếu có)')

    # Thông tin công việc 
    th_work_location_id = fields.Many2one('hr.work.location', string='Địa điểm làm việc', related='employee_id.work_location_id')
    th_job_id = fields.Many2one('hr.job', string='Chức danh chuyên môn', related='job_id')
    th_work_description = fields.Text(string='Công việc phải làm')

    # Thông tin hợp đồng 
    th_decision_date = fields.Date(string='Ngày/tháng/năm quyết định')
    th_contract_code = fields.Char(string='Mã hợp đồng')
    th_contract_number = fields.Char(string='Số hợp đồng/quyết định')
    th_contract_sign_date = fields.Date(string='Ngày ký hợp đồng')
    th_probation_wage = fields.Monetary(string='Mức lương thử việc', currency_field='currency_id')

    # Chấm dứt hợp đồng 
    th_termination_reason = fields.Text(string='Lý do chấm dứt hợp đồng')
    th_termination_date = fields.Date(string='Ngày kết thúc')

    # Phụ cấp
    th_responsibility_allowance = fields.Monetary(string='Phụ cấp trách nhiệm',currency_field='currency_id',help='Phụ cấp trách nhiệm theo hợp đồng lao động')
    th_probation_coefficient = fields.Float(string='Hệ số thử việc', help='Hệ số thử việc theo hợp đồng lao động' )

    # Các trường để hỗ trợ filter trong search view
    th_is_probation = fields.Boolean(string='Là hợp đồng thử việc', compute='_compute_th_contract_types', search='_search_th_is_probation', store=False)
    th_is_first = fields.Boolean(string='Là hợp đồng lần 1', compute='_compute_th_contract_types', search='_search_th_is_first', store=False)
    th_is_second = fields.Boolean(string='Là hợp đồng lần 2', compute='_compute_th_contract_types', search='_search_th_is_second', store=False)
    th_is_third = fields.Boolean(string='Là hợp đồng lần 3', compute='_compute_th_contract_types', search='_search_th_is_third', store=False)
    th_is_termination = fields.Boolean(string='Là quyết định chấm dứt', compute='_compute_th_contract_types', search='_search_th_is_termination', store=False)
    th_is_appointment = fields.Boolean(string='Là quyết định bổ nhiệm', compute='_compute_th_contract_types', search='_search_th_is_appointment', store=False)
    th_is_others = fields.Boolean(string='Là hợp đồng khác', compute='_compute_th_contract_types', search='_search_th_is_others', store=False)

    # Thông tin bảo hiểm xã hội
    th_social_insurance_total_amount = fields.Monetary(string="Tổng tiền hưởng BHXH",tracking=True)
    th_social_insurance_salary = fields.Monetary(string="Mức lương đóng BHXH",tracking=True)

    @api.depends('contract_type_id')
    def _compute_th_contract_types(self):
        """Tính toán các trường boolean cho từng loại hợp đồng"""
        probation_type = self.env.ref('th_contract.th_contract_type_probation', raise_if_not_found=False)
        first_type = self.env.ref('th_contract.th_contract_type_first', raise_if_not_found=False)
        second_type = self.env.ref('th_contract.th_contract_type_second', raise_if_not_found=False)
        third_type = self.env.ref('th_contract.th_contract_type_third', raise_if_not_found=False)
        termination_type = self.env.ref('th_contract.th_contract_type_termination', raise_if_not_found=False)
        appointment_type = self.env.ref('th_contract.th_contract_type_appointment', raise_if_not_found=False)

        defined_types = [probation_type, first_type, second_type, third_type, termination_type, appointment_type]
        defined_type_ids = [t.id for t in defined_types if t]

        for rec in self:
            rec.th_is_probation = bool(probation_type and rec.contract_type_id == probation_type)
            rec.th_is_first = bool(first_type and rec.contract_type_id == first_type)
            rec.th_is_second = bool(second_type and rec.contract_type_id == second_type)
            rec.th_is_third = bool(third_type and rec.contract_type_id == third_type)
            rec.th_is_appointment = bool(appointment_type and rec.contract_type_id == appointment_type)
            rec.th_is_termination = bool(termination_type and rec.contract_type_id == termination_type)
            rec.th_is_others = bool(rec.contract_type_id and rec.contract_type_id.id not in defined_type_ids)
            if not rec.th_is_probation:
                rec.th_probation_coefficient = 0.0

    @api.onchange('th_probation_coefficient','wage')
    def _onchange_th_probation_coefficient(self):
        """ Tự động tính lương thử việc khi thay đổi hệ số thử việc
        """
        for rec in self:
            if rec.th_is_probation and rec.th_probation_coefficient and rec.wage:
                rec.th_probation_wage = rec.wage * rec.th_probation_coefficient / 100.0
            else:
                rec.th_probation_wage = 0.0

    def _search_th_is_probation(self, operator, value):
        """Hỗ trợ tìm kiếm cho hợp đồng thử việc"""
        probation_type = self.env.ref('th_contract.th_contract_type_probation', raise_if_not_found=False)
        if not probation_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', probation_type.id)]
        return [('contract_type_id', '!=', probation_type.id)]

    def _search_th_is_first(self, operator, value):
        """Hỗ trợ tìm kiếm cho hợp đồng lần 1"""
        first_type = self.env.ref('th_contract.th_contract_type_first', raise_if_not_found=False)
        if not first_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', first_type.id)]
        return [('contract_type_id', '!=', first_type.id)]

    def _search_th_is_second(self, operator, value):
        """Hỗ trợ tìm kiếm cho hợp đồng lần 2"""
        second_type = self.env.ref('th_contract.th_contract_type_second', raise_if_not_found=False)
        if not second_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', second_type.id)]
        return [('contract_type_id', '!=', second_type.id)]

    def _search_th_is_third(self, operator, value):
        """Hỗ trợ tìm kiếm cho hợp đồng lần 3"""
        third_type = self.env.ref('th_contract.th_contract_type_third', raise_if_not_found=False)
        if not third_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', third_type.id)]
        return [('contract_type_id', '!=', third_type.id)]

    def _search_th_is_termination(self, operator, value):
        """Hỗ trợ tìm kiếm cho quyết định chấm dứt hợp đồng"""
        termination_type = self.env.ref('th_contract.th_contract_type_termination', raise_if_not_found=False)
        if not termination_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', termination_type.id)]
        return [('contract_type_id', '!=', termination_type.id)]

    def _search_th_is_appointment(self, operator, value):
        """Hỗ trợ tìm kiếm cho quyết định bổ nhiệm"""
        appointment_type = self.env.ref('th_contract.th_contract_type_appointment', raise_if_not_found=False)
        if not appointment_type:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', '=', appointment_type.id)]
        return [('contract_type_id', '!=', appointment_type.id)]

    def _search_th_is_others(self, operator, value):
        """Hỗ trợ tìm kiếm cho hợp đồng khác"""
        type_refs = [
            'th_contract.th_contract_type_probation',
            'th_contract.th_contract_type_first',
            'th_contract.th_contract_type_second',
            'th_contract.th_contract_type_third',
            'th_contract.th_contract_type_termination',
            'th_contract.th_contract_type_appointment',
        ]

        excluded_types = []
        for ref_id in type_refs:
            contract_type = self.env.ref(ref_id, raise_if_not_found=False)
            if contract_type:
                excluded_types.append(contract_type.id)

        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('contract_type_id', 'not in', excluded_types)] if excluded_types else []
        return [('contract_type_id', 'in', excluded_types)] if excluded_types else [('id', '=', False)]

    @api.onchange('contract_type_id', 'employee_id')
    def _onchange_th_contract_name(self):
        """ Tự động sinh tên khi tạo mới cho hợp đồng theo quy tắc {Loại hợp đồng - Tên nhân viên}
        """
        for rec in self:
            if rec.contract_type_id or rec.employee_id:
                rec.name = f"{rec.contract_type_id.name if rec.contract_type_id else ''} - {rec.employee_id.name if rec.employee_id else ''}"
            else:
                rec.name = ''

    # Tác vụ theo lịch trình để gửi email nhắc nhở hợp đồng sắp hết hạn
    def th_cron_remind_manager_expired_contract(self):
        try:
            th_contract_reminder_delay = int(
                self.env['ir.config_parameter'].sudo().get_param('th_contract_reminder_delay', default=False))
            expired_date = date.today() + timedelta(days=th_contract_reminder_delay)
            contracts = self.sudo().search([('state', '=', 'open'), ('date_end', '!=', False)])
            expired_contracts = contracts.filtered(lambda l: l.date_end == expired_date)
            for contract in expired_contracts:
                contract.with_context().th_send_remind_email_contract_expired_to_manager()
        except Exception as e:
            raise ValidationError('Lỗi không xác định khi chạy tác vụ theo lịch trình này, hãy thử lại!')

    # Gửi email nhắc nhở hợp đồng sắp hết hạn
    def th_send_remind_email_contract_expired_to_manager(self):
        template_id = self.env.ref('th_contract.th_contract_expired_remind_template').id
        template = self.env['mail.template'].browse(template_id)
        ctx = {
            'url': self.get_contract_url()
        }
        template.with_context(ctx).send_mail(self.id, force_send=True)

    # Hàm để lấy URL của hợp đồng để hiển thị trong email
    def get_contract_url(self):
        url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
        url += '/web?db=%s#id=%s&view_type=form&model=hr.contract' % (request.env.cr.dbname, self.id)
        return url
