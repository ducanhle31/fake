from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ThLpm3Assessment(models.Model):
    _name = 'th.lpm3.assessment'
    _description = 'Phiếu thẩm định Giảng viên'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'display_name'
    _order = 'create_date desc, id desc'

    # Relational fields
    th_long_opportunity_id = fields.Many2one('th.lpm3.long.opportunity', string='Cơ hội dài hạn', ondelete='cascade', index=True)
    th_short_opportunity_id = fields.Many2one('th.lpm3.short.opportunity', string='Cơ hội ngắn hạn', ondelete='cascade', index=True)

    th_creator_id = fields.Many2one('res.users', string='Người tạo phiếu', default=lambda self: self.env.user, required=True, readonly=True)
    create_date = fields.Datetime(string='Ngày tạo phiếu', default=fields.Datetime.now, required=True, readonly=True)

    # Long opportunity related fields
    th_aum_code = fields.Char(related='th_long_opportunity_id.th_course_id.th_aum_code', string='Mã HL AUM', readonly=True)
    th_origin_id = fields.Many2one(related='th_long_opportunity_id.th_course_id.th_origin_id', string='Trường', readonly=True)
    th_major_ids = fields.Many2many(related='th_long_opportunity_id.th_course_id.th_major_ids', string='Ngành học', readonly=True)
    th_subject_name = fields.Char(compute='_compute_th_subject_name', string='Học phần / Khóa học', store=True)
    th_credit = fields.Integer(related='th_long_opportunity_id.th_course_id.th_credit', string='Số tín chỉ', readonly=True)

    # Short opportunity related fields
    th_solution_line_id = fields.Many2one(related='th_short_opportunity_id.th_solution_line_id', string='Chương trình / Dòng giải pháp', readonly=True)
    th_subject_id = fields.Many2one(related='th_short_opportunity_id.th_subject_id', string='Bộ môn', readonly=True)

    # Lecturer info (Related from Kho GV via opportunity)
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên chính', readonly=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã KH', readonly=True)
    name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', readonly=True)
    th_email = fields.Char(related='th_lecturer_id.th_email', string='Email', readonly=True)
    th_phone_1 = fields.Char(related='th_lecturer_id.th_phone_1', string='SĐT 1', readonly=True)
    th_phone_2 = fields.Char(related='th_lecturer_id.th_phone_2', string='SĐT 2', readonly=True)
    th_birthday = fields.Date(related='th_lecturer_id.th_birthday', string='Ngày sinh', readonly=True)
    th_gender = fields.Selection(related='th_lecturer_id.th_gender', string='Giới tính', readonly=True)
    th_province_id = fields.Many2one(related='th_lecturer_id.th_province_id', string='Tỉnh/ Thành phố (Sinh sống)', readonly=True)
    
    th_country_id = fields.Many2one(related='th_lecturer_id.th_country_id', string='Quốc Gia', readonly=True)
    th_state_id = fields.Many2one(related='th_lecturer_id.th_state_id', string='Tỉnh/ Thành phố', readonly=True)
    th_district_id = fields.Many2one(related='th_lecturer_id.th_district_id', string='Quận/ Huyện', readonly=True)
    th_ward_id = fields.Many2one(related='th_lecturer_id.th_ward_id', string='Phường/ Xã', readonly=True)
    th_street = fields.Char(related='th_lecturer_id.th_street', string='Đường phố', readonly=True)
    
    th_work_unit = fields.Char(related='th_lecturer_id.th_work_unit', string='Đơn vị công tác', readonly=True)
    th_teaching_field_id = fields.Many2one(related='th_lecturer_id.th_teaching_field_id', string='Lĩnh vực giảng dạy', readonly=True)
    th_teaching_subject = fields.Char(related='th_lecturer_id.th_teaching_subject', string='Môn học giảng dạy', readonly=True)
    th_experience = fields.Text(related='th_lecturer_id.th_experience', string='Kinh nghiệm làm việc', readonly=True)
    th_title = fields.Char(related='th_lecturer_id.th_title', string='Chức danh', readonly=True)
    th_profile_link = fields.Char(related='th_lecturer_id.th_profile_link', string='Link hồ sơ', readonly=True)
    th_academic_rank_1 = fields.Char(related='th_lecturer_id.th_academic_rank_1', string='Học hàm 1', readonly=True)
    th_academic_rank_2 = fields.Char(related='th_lecturer_id.th_academic_rank_2', string='Học hàm 2', readonly=True)
    th_degree_1 = fields.Char(related='th_lecturer_id.th_degree_1', string='Bằng cấp 1', readonly=True)
    th_degree_2 = fields.Char(related='th_lecturer_id.th_degree_2', string='Bằng cấp 2', readonly=True)
    th_degree_3 = fields.Char(related='th_lecturer_id.th_degree_3', string='Bằng cấp 3', readonly=True)
    th_degree_image = fields.Many2many('ir.attachment', related='th_lecturer_id.th_degree_image', string='Ảnh bằng cấp', readonly=True)
    th_degree_image_name = fields.Char(related='th_lecturer_id.th_degree_image_name', readonly=True)
    th_certificate_1 = fields.Char(related='th_lecturer_id.th_certificate_1', string='Chứng chỉ 1', readonly=True)
    th_certificate_2 = fields.Char(related='th_lecturer_id.th_certificate_2', string='Chứng chỉ 2', readonly=True)
    th_certificate_3 = fields.Char(related='th_lecturer_id.th_certificate_3', string='Chứng chỉ 3', readonly=True)
    th_certificate_image = fields.Many2many('ir.attachment', related='th_lecturer_id.th_certificate_image', string='Ảnh chứng chỉ', readonly=True)
    th_certificate_image_name = fields.Char(related='th_lecturer_id.th_certificate_image_name', readonly=True)
    th_grade_code_id = fields.Many2one('th.lpm3.grade.code', related='th_lecturer_id.th_grade_code_id', string='Mã ngạch', readonly=True)
    th_bank_ids = fields.One2many(related='th_lecturer_id.th_bank_ids', string='Ngân hàng', readonly=True)
    th_number = fields.Char(related='th_lecturer_id.th_number', string='Số CCCD', readonly=True)
    th_issue_date = fields.Date(related='th_lecturer_id.th_issue_date', string='Ngày cấp', readonly=True)
    th_issue_place = fields.Char(related='th_lecturer_id.th_issue_place', string='Nơi cấp', readonly=True)
    th_image = fields.Many2many('ir.attachment', related='th_lecturer_id.th_image', string='Ảnh CCCD', readonly=True)
    th_image_name = fields.Char(related='th_lecturer_id.th_image_name', readonly=True)
    th_tax_code = fields.Char(related='th_lecturer_id.th_tax_code', string='Mã số thuế', readonly=True)
    th_country_tax_id = fields.Many2one(related='th_lecturer_id.th_country_tax_id', string='Quốc Gia (Xuất chứng từ thuế)', readonly=True)
    th_state_tax_id = fields.Many2one(related='th_lecturer_id.th_state_tax_id', string='Tỉnh/ Thành phố (Xuất chứng từ thuế)', readonly=True)
    th_district_tax_id = fields.Many2one(related='th_lecturer_id.th_district_tax_id', string='Quận/ Huyện (Xuất chứng từ thuế)', readonly=True)
    th_ward_tax_id = fields.Many2one(related='th_lecturer_id.th_ward_tax_id', string='Phường/ Xã (Xuất chứng từ thuế)', readonly=True)
    th_tax_address = fields.Char(related='th_lecturer_id.th_tax_address', string='Địa chỉ xuất chứng từ thuế', readonly=True)
    th_profile_status = fields.Selection(related='th_lecturer_id.th_profile_status', string='Tình trạng hồ sơ', readonly=True)
    th_handover_status = fields.Selection(related='th_lecturer_id.th_handover_status', string='Tình trạng bàn giao KT', readonly=True)
    th_handover_date = fields.Date(related='th_lecturer_id.th_handover_date', string='Ngày bàn giao', readonly=True)
    th_attachment = fields.Many2many('ir.attachment', related='th_lecturer_id.th_attachment', string='Tệp đính kèm', readonly=True)
    th_attachment_name = fields.Char(related='th_lecturer_id.th_attachment_name', readonly=True)
    th_note = fields.Text(related='th_lecturer_id.th_note', string='Ghi chú', readonly=True)
    th_new_country_id = fields.Many2one(related='th_lecturer_id.th_new_country_id', string='Quốc gia (Mới)', readonly=True)
    th_new_state_id = fields.Many2one(related='th_lecturer_id.th_new_state_id', string='Tỉnh/TP (Mới)', readonly=True)
    th_new_ward_id = fields.Many2one(related='th_lecturer_id.th_new_ward_id', string='Phường/Xã (Mới)', readonly=True)
    th_merge_address = fields.Char(related='th_lecturer_id.th_merge_address', string='Địa chỉ sau sáp nhập', readonly=True)

    # Tiêu chí đánh giá GV
    th_ethics = fields.Selection(related='th_lecturer_id.th_ethics', string='Phẩm chất đạo đức', readonly=True)
    th_work_attitude = fields.Char(related='th_lecturer_id.th_work_attitude', string='Thái độ làm việc', readonly=True)
    th_collaboration_level = fields.Selection(related='th_lecturer_id.th_collaboration_level', string='Mức độ phối hợp', readonly=True)
    th_reputation = fields.Selection(related='th_lecturer_id.th_reputation', string='Mức độ uy tín', readonly=True)
    th_long_term_coop = fields.Selection(related='th_lecturer_id.th_long_term_coop', string='Hợp tác lâu dài', readonly=True)
    th_teaching_skill = fields.Selection(related='th_lecturer_id.th_teaching_skill', string='Khả năng sư phạm', readonly=True)
    th_performance_skill = fields.Char(related='th_lecturer_id.th_performance_skill', string='Khả năng diễn xuất', readonly=True)
    th_voice = fields.Selection(related='th_lecturer_id.th_voice', string='Giọng nói', readonly=True)
    th_word_skill = fields.Selection(related='th_lecturer_id.th_word_skill', string='Kỹ năng Word', readonly=True)
    th_powerpoint_skill = fields.Selection(related='th_lecturer_id.th_powerpoint_skill', string='Kỹ năng PowerPoint', readonly=True)
    th_excel_skill = fields.Selection(related='th_lecturer_id.th_excel_skill', string='Kỹ năng Excel', readonly=True)
    th_comment = fields.Text(related='th_lecturer_id.th_comment', string='Nhận xét khác', readonly=True)

    # Assessment Info fields
    th_profile_evaluation = fields.Selection([
        ('passed', 'Đạt'), ('not_passed_yet', 'Chưa đạt'), ('failed', 'Không đạt'), ('unknown', 'CXĐ')
    ], string='Hồ sơ GV', required=True, default='unknown')
    th_contract_understanding = fields.Selection([
        ('agreed', 'Đã hiểu và đồng ý'), ('not_understood', 'Chưa nắm được thông tin')
    ], string='Hợp đồng')
    th_unit_price = fields.Selection([
        ('agreed', 'Đồng ý'), ('disagreed', 'Chưa đồng ý'), ('not_discussed', 'Chưa trao đổi'), ('not_understood', 'Chưa nắm được thông tin')
    ], string='Đơn giá')
    th_order_content = fields.Char(string='Nội dung đặt hàng sản xuất')
    th_template = fields.Selection([('received', 'Đã nhận'), ('not_received', 'Chưa nhận được')], string='Template')
    th_order_specification = fields.Selection([('received', 'Đã nhận'), ('not_received', 'Chưa nhận được')], string='ĐCCT đặt hàng')
    th_production_volume = fields.Selection([('agreed', 'Đã hiểu, đồng ý'), ('not_understood', 'Chưa nắm được thông tin')], string='Khối lượng SX')
    th_production_time_from = fields.Date(string='Thời gian SX (Từ ngày)')
    th_production_time_to = fields.Date(string='Thời gian SX (Đến ngày)')
    th_coordination_process = fields.Selection([('agreed', 'Đã hiểu, đồng ý'), ('not_understood', 'Chưa nắm được thông tin')], string='Quy trình phối hợp')

    th_sub_lecturer_ids = fields.One2many('th.lpm3.assessment.sub.lecturer', 'th_assessment_id', string='Thông tin Giảng viên phụ')

    def _domain_approver(self):
        return [('groups_id', 'in', self.env.ref('th_lpm3.group_lpm3_employee_01').ids)]

    # Approvers
    th_approver_l1_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approver_l1_rel', 'th_assessment_id', 'user_id', string='Người phê duyệt cấp 1', domain=_domain_approver)
    th_approver_l2_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approver_l2_rel', 'th_assessment_id', 'user_id', string='Người phê duyệt cấp 2', domain=_domain_approver)
    th_approver_l3_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approver_l3_rel', 'th_assessment_id', 'user_id', string='Người phê duyệt cấp 3', domain=_domain_approver)
    th_approver_l4_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approver_l4_rel', 'th_assessment_id', 'user_id', string='Người phê duyệt cấp 4', domain=_domain_approver)

    # Approval tracking
    th_approved_l1_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approved_l1_rel', 'th_assessment_id', 'user_id', string='Đã phê duyệt cấp 1')
    th_approved_l2_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approved_l2_rel', 'th_assessment_id', 'user_id', string='Đã phê duyệt cấp 2')
    th_approved_l3_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approved_l3_rel', 'th_assessment_id', 'user_id', string='Đã phê duyệt cấp 3')
    th_approved_l4_ids = fields.Many2many('res.users', 'th_lpm3_assessment_approved_l4_rel', 'th_assessment_id', 'user_id', string='Đã phê duyệt cấp 4')

    # Notes
    th_note_l1 = fields.Text(string='Nhận xét cấp 1')
    th_note_l2 = fields.Text(string='Nhận xét cấp 2')
    th_note_l3 = fields.Text(string='Nhận xét cấp 3')
    th_note_l4 = fields.Text(string='Nhận xét cấp 4')

    th_level_state_id = fields.Many2one('th.lpm3.level', string='Trạng thái', domain="[('th_program_type', '=', 'assessment')]", group_expand='_read_group_th_level_state', default=lambda self: self.env['th.lpm3.level'].search([('th_code', '=', 'g0'), ('th_program_type', '=', 'assessment')], limit=1).id, required=True, tracking=True, index=True)
    th_state_code = fields.Char(related='th_level_state_id.th_code', string='Mã Trạng thái', store=True)
    th_is_current_user_approver = fields.Boolean(compute='_compute_th_is_current_user_approver', string='Là người duyệt hiện tại')


    @api.depends('th_long_opportunity_id.th_course_id.th_subject_name', 'th_short_opportunity_id.th_subject_ids.name')
    def _compute_th_subject_name(self):
        for record in self:
            if record.th_long_opportunity_id and record.th_long_opportunity_id.exists():
                record.th_subject_name = record.th_long_opportunity_id.th_course_id.th_subject_name
            elif record.th_short_opportunity_id and record.th_short_opportunity_id.exists():
                subjects = record.th_short_opportunity_id.th_subject_ids.mapped('name')
                record.th_subject_name = ', '.join(filter(None, subjects))
            else:
                record.th_subject_name = False
    @api.depends('th_state_code', 'th_approver_l1_ids', 'th_approver_l2_ids', 'th_approver_l3_ids', 'th_approver_l4_ids', 'th_approved_l1_ids', 'th_approved_l2_ids', 'th_approved_l3_ids', 'th_approved_l4_ids')
    def _compute_th_is_current_user_approver(self):
        user = self.env.user
        for record in self:
            is_approver = False
            if record.th_state_code == 'g3':
                is_approver = user in record.th_approver_l1_ids and user not in record.th_approved_l1_ids
            elif record.th_state_code == 'g4':
                is_approver = user in record.th_approver_l2_ids and user not in record.th_approved_l2_ids
            elif record.th_state_code == 'g5':
                is_approver = user in record.th_approver_l3_ids and user not in record.th_approved_l3_ids
            elif record.th_state_code == 'g6':
                is_approver = user in record.th_approver_l4_ids and user not in record.th_approved_l4_ids
            record.th_is_current_user_approver = is_approver

    @api.model
    def _read_group_th_level_state(self, states, domain, order):
        return self.env['th.lpm3.level'].search([('th_program_type', '=', 'assessment')], order='sequence, id')
    
    result = fields.Selection([('failed', 'Không đạt thẩm định'), ('passed', 'Đạt thẩm định'), ('closed', 'Đóng')], string='Kết quả', tracking=True)

    _sql_constraints = [
        ('opportunity_unique', 'unique(th_long_opportunity_id)', 'Cơ hội dài hạn này đã có phiếu thẩm định.'),
        ('short_opportunity_unique', 'unique(th_short_opportunity_id)', 'Cơ hội ngắn hạn này đã có phiếu thẩm định.'),
        ('assessment_source_required', 'check((th_long_opportunity_id IS NULL) != (th_short_opportunity_id IS NULL))', 'Phiếu thẩm định phải liên kết duy nhất với một cơ hội.'),
    ]
    
    @api.depends('th_lecturer_id')
    def _compute_display_name(self):
        for record in self:
            name = f"Phiếu thẩm định: {record.sudo().th_lecturer_id.name if record.th_lecturer_id else 'Mới'}"
            if record.th_long_opportunity_id and record.th_long_opportunity_id.exists():
                name += f" - {record.th_long_opportunity_id.th_subject_name}"
            elif record.th_short_opportunity_id and record.th_short_opportunity_id.exists():
                name += f" - {record.th_short_opportunity_id.th_subject_ids[:1].name if record.th_short_opportunity_id.th_subject_ids else ''}"
            record.display_name = name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('th_long_opportunity_id'):
                opp = self.env['th.lpm3.long.opportunity'].browse(vals['th_long_opportunity_id'])
                vals['th_lecturer_id'] = opp.th_lecturer_id.id
            elif vals.get('th_short_opportunity_id'):
                opp = self.env['th.lpm3.short.opportunity'].browse(vals['th_short_opportunity_id'])
                vals['th_lecturer_id'] = opp.th_lecturer_id.id
        return super().create(vals_list)

    def write(self, vals):
        if 'th_long_opportunity_id' in vals or 'th_short_opportunity_id' in vals:
            for record in self:
                opp_id = vals.get('th_long_opportunity_id', record.th_long_opportunity_id.id)
                short_opp_id = vals.get('th_short_opportunity_id', record.th_short_opportunity_id.id)
                if opp_id:
                    vals['th_lecturer_id'] = self.env['th.lpm3.long.opportunity'].browse(opp_id).th_lecturer_id.id
                elif short_opp_id:
                    vals['th_lecturer_id'] = self.env['th.lpm3.short.opportunity'].browse(short_opp_id).th_lecturer_id.id
                else:
                    vals['th_lecturer_id'] = False
        result = super().write(vals)
        for record in self.filtered(lambda item: item.result in ('passed', 'failed')):
            target_level_code = 'gv3' if record.th_long_opportunity_id else 'gv2b'
            target_level = self.env['th.lpm3.level'].search([
                ('th_code', '=', target_level_code),
                ('th_program_type', '=', 'long' if record.th_long_opportunity_id else 'short')
            ], limit=1)
            level_state = (
                self.env.ref('th_lpm3.short_level_state_gv2b_assessment', raise_if_not_found=False)
                if record.th_short_opportunity_id
                else self.env['th.lpm3.level.state'].search([('th_level_id.name', '=ilike', target_level_code)], order='sequence, id', limit=1)
            )
            values = {'th_assessment_result': record.result}
            
            # Close other assessments of the same subject if passed
            if record.result == 'passed':
                if target_level:
                    values['th_level_id'] = target_level.id
                if level_state:
                    values['th_level_state_id'] = level_state.id
                    
                if record.th_long_opportunity_id:
                    other_assessments = self.env['th.lpm3.assessment'].search([
                        ('id', '!=', record.id),
                        ('result', '!=', 'closed'),
                        ('th_long_opportunity_id.th_course_id', '=', record.th_long_opportunity_id.th_course_id.id)
                    ])
                elif record.th_short_opportunity_id:
                    other_assessments = self.env['th.lpm3.assessment'].search([
                        ('id', '!=', record.id),
                        ('result', '!=', 'closed'),
                        ('th_short_opportunity_id.th_subject_ids', 'in', record.th_short_opportunity_id.th_subject_ids.ids)
                    ])
                else:
                    other_assessments = self.env['th.lpm3.assessment'].browse()
                if other_assessments:
                    other_assessments.write({'result': 'closed'})

            opportunity = record.th_long_opportunity_id or record.th_short_opportunity_id
            if opportunity:
                opportunity.with_context(from_assessment=True).write(values)
                
        return result

    def action_start_processing(self):
        self.ensure_one()
        if self.th_state_code == 'g0':
            target = self.env['th.lpm3.level'].search([('th_code', '=', 'g1'), ('th_program_type', '=', 'assessment')], limit=1)
            if target:
                self.write({'th_level_state_id': target.id})

    def action_propose(self):
        self.ensure_one()
        # VR-01: Chưa gán người phê duyệt cho 1 trong 4 cấp
        if not self.th_approver_l1_ids or not self.th_approver_l2_ids or not self.th_approver_l3_ids or not self.th_approver_l4_ids:
            raise ValidationError(_('Vui lòng gán người phê duyệt cho tất cả các cấp trước khi đề xuất thẩm định'))
        # VR-03: Đã đủ thông tin thẩm định
        if self.th_profile_evaluation != 'passed':
            raise ValidationError(_('Phiếu chưa đủ thông tin thẩm định (Hồ sơ GV chưa đạt), không thể đề xuất'))
        
        target = self.env['th.lpm3.level'].search([('th_code', '=', 'g2'), ('th_program_type', '=', 'assessment')], limit=1)
        if target:
            self.write({'th_level_state_id': target.id})

    def action_send_to_g3(self):
        self.ensure_one()
        if self.th_state_code == 'g2':
            target = self.env['th.lpm3.level'].search([('th_code', '=', 'g3'), ('th_program_type', '=', 'assessment')], limit=1)
            if target:
                self.write({'th_level_state_id': target.id})

    def action_approve(self):
        self.ensure_one()
        user = self.env.user
        sudo_self = self.sudo()
        if self.th_state_code == 'g3':
            if user not in self.th_approver_l1_ids:
                raise ValidationError(_('Bạn không có quyền phê duyệt ở cấp độ này.'))
            sudo_self.write({'th_approved_l1_ids': [(4, user.id)]})
            if len(sudo_self.th_approved_l1_ids) == len(self.th_approver_l1_ids):
                target = self.env['th.lpm3.level'].search([('th_code', '=', 'g4'), ('th_program_type', '=', 'assessment')], limit=1)
                if target:
                    sudo_self.write({'th_level_state_id': target.id})
        elif self.th_state_code == 'g4':
            if user not in self.th_approver_l2_ids:
                raise ValidationError(_('Bạn không có quyền phê duyệt ở cấp độ này.'))
            sudo_self.write({'th_approved_l2_ids': [(4, user.id)]})
            if len(sudo_self.th_approved_l2_ids) == len(self.th_approver_l2_ids):
                target = self.env['th.lpm3.level'].search([('th_code', '=', 'g5'), ('th_program_type', '=', 'assessment')], limit=1)
                if target:
                    sudo_self.write({'th_level_state_id': target.id})
        elif self.th_state_code == 'g5':
            if user not in self.th_approver_l3_ids:
                raise ValidationError(_('Bạn không có quyền phê duyệt ở cấp độ này.'))
            sudo_self.write({'th_approved_l3_ids': [(4, user.id)]})
            if len(sudo_self.th_approved_l3_ids) == len(self.th_approver_l3_ids):
                target = self.env['th.lpm3.level'].search([('th_code', '=', 'g6'), ('th_program_type', '=', 'assessment')], limit=1)
                if target:
                    sudo_self.write({'th_level_state_id': target.id})
        elif self.th_state_code == 'g6':
            if user not in self.th_approver_l4_ids:
                raise ValidationError(_('Bạn không có quyền phê duyệt ở cấp độ này.'))
            sudo_self.write({'th_approved_l4_ids': [(4, user.id)]})
            if len(sudo_self.th_approved_l4_ids) == len(self.th_approver_l4_ids):
                sudo_self.write({'result': 'passed'})
        return True

    def action_reject(self):
        self.ensure_one()
        user = self.env.user
        if self.th_state_code == 'g3' and user not in self.th_approver_l1_ids:
            raise ValidationError(_('Bạn không có quyền từ chối ở cấp độ này.'))
        elif self.th_state_code == 'g4' and user not in self.th_approver_l2_ids:
            raise ValidationError(_('Bạn không có quyền từ chối ở cấp độ này.'))
        elif self.th_state_code == 'g5' and user not in self.th_approver_l3_ids:
            raise ValidationError(_('Bạn không có quyền từ chối ở cấp độ này.'))
        elif self.th_state_code == 'g6' and user not in self.th_approver_l4_ids:
            raise ValidationError(_('Bạn không có quyền từ chối ở cấp độ này.'))

        return {
            'type': 'ir.actions.act_window',
            'name': _('Từ chối Thẩm định'),
            'res_model': 'th.lpm3.assessment.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_th_assessment_id': self.id}
        }


class ThLpm3AssessmentSubLecturer(models.Model):
    _name = 'th.lpm3.assessment.sub.lecturer'
    _description = 'Giảng viên phụ của phiếu thẩm định'

    th_assessment_id = fields.Many2one('th.lpm3.assessment', required=True, ondelete='cascade')
    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên phụ', required=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã KH', readonly=True)
    name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', readonly=True)
    th_email = fields.Char(related='th_lecturer_id.th_email', string='Email', readonly=True)
    th_phone_1 = fields.Char(related='th_lecturer_id.th_phone_1', string='SĐT', readonly=True)

    def action_view_lecturer(self):
        self.ensure_one()
        if not self.th_lecturer_id:
            return
        return {
            'name': 'Thông tin Giảng viên',
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm3.lecturer',
            'res_id': self.th_lecturer_id.id,
            'view_mode': 'form',
            'target': 'new',
            'flags': {'mode': 'readonly'},
            'context': {'create': False, 'edit': False, 'hide_propose_button': True}
        }

