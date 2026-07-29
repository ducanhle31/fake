from odoo import models, fields, api, _
from odoo.exceptions import UserError
import json


class ThApproveProject(models.Model):
    _name = 'th.approve.project'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Phê duyệt dự án"
    _rec_name = 'th_project_lpm_id'

    th_project_lpm_id = fields.Many2one('th.project.lpm', string='Tên dự án')
    th_project_lpm_code = fields.Char(related="th_project_lpm_id.th_project_code", string="Mã dự án")
    th_project_scope = fields.Text(string="Phạm vi dự án", related="th_project_lpm_id.th_project_scope")
    th_implementation_unit = fields.Char(string="Đơn vị thực hiện",
                                         related="th_project_lpm_id.th_implementation_unit" )
    th_customers = fields.Many2one(related="th_project_lpm_id.th_university_id", string="Đối tượng khách hàng")
    th_lead_the_project = fields.Many2many( string="Chủ trì dự án",
                                          related="th_project_lpm_id.th_lead_the_project", )
    th_project_members = fields.Many2many( string="Thành viên dự án",
                                          related="th_project_lpm_id.th_project_members", )
    th_start_date = fields.Date(string="Ngày bắt đầu",related="th_project_lpm_id.th_start_date")
    th_end_date = fields.Date(string="Ngày kết thúc",related="th_project_lpm_id.th_end_date",)
    th_production_number = fields.Integer(string="Số lượng môn", related="th_project_lpm_id.th_production_number")
    th_total_production_costs = fields.Float(related="th_project_lpm_id.th_total_production_costs")
    th_product_manufacturing_ids = fields.One2many(related="th_project_lpm_id.th_product_manufacturing_ids", string="môn")
    th_user_approve_ids = fields.One2many('th.user.approve', 'th_approve_project_id', string='Người phê duyệt',)
    state = fields.Selection(
        selection=[('draft', 'Dự thảo'),
                   ('pending', 'Chờ phê duyệt'),
                   ('approved', 'Đã phê duyệt'),
                   ('done', 'Hoàn thành dự án'),
                   ('closed', 'Đóng dự án'),
                   ('cancel', 'Tạm dừng/ Hủy')],
        string="Trạng thái",
        default='draft', tracking=True
    ,compute='_compute_state', group_expand='_group_expand_states', store=True)
    th_production_standard_ids = fields.Many2many('th.production.standard',
                                                  string='Tiêu chuẩn sản xuất',compute='_compute_production_standard', tracking=True)
    th_total_proposed_costs = fields.Float(string='Tổng chi phí đề xuất theo tín chỉ', related="th_project_lpm_id.th_total_proposed_costs")
    th_total_object_costs = fields.Float(string='Tổng chi phí đề xuất theo môn', related="th_project_lpm_id.th_total_object_costs")
    th_hidden_button = fields.Boolean(string='ẩn nút', default=False, compute='_compute_th_hidden_button')
    th_cost_qa = fields.Float(string='Chi Phí QA',related="th_project_lpm_id.th_cost_qa")
    th_costs_incurred = fields.Float(string='Chi phí phát sinh',related="th_project_lpm_id.th_costs_incurred")
    # th_percent_costs_incurred = fields.Float(related="th_project_lpm_id.th_percent_costs_incurred")
    # th_selection_costs = fields.Selection(related="th_project_lpm_id.th_selection_costs")
    # th_percent_cost_qa = fields.Float(related="th_project_lpm_id.th_percent_cost_qa")
    th_state_approve = fields.Many2many("res.users", compute='_compute_th_state',string="Người đã phê duyệt")
    th_state_pending = fields.Many2many("res.users", compute='_compute_th_state',string="Người chưa phê duyệt")
    th_is_lpm2 = fields.Boolean(related="th_project_lpm_id.th_is_lpm2", string="Đã chuyển sang LPM2", default=False)
    th_team_ids = fields.Many2many('th.team', string='Đội nhóm', related="th_project_lpm_id.th_team_ids")
    th_complete_manufacture = fields.Char(string='Hoàn thành sản xuất')
    th_complete_payment = fields.Char(string='Hoàn thành thanh toán')

    @api.depends('th_user_approve_ids.status')
    def _compute_th_state(self):
        for record in self:
            approved_users = record.th_user_approve_ids.filtered(lambda r: r.status == 'approved')
            pending_users = record.th_user_approve_ids.filtered(lambda r: r.status == 'pending')
            record.th_state_approve = [(6,0,approved_users.mapped('th_user_id').ids)]
            record.th_state_pending = [(6,0,pending_users.mapped('th_user_id').ids)]


    @api.depends('th_production_standard_ids')
    def _compute_th_hidden_button(self):
        domain = self.th_user_approve_ids.mapped('th_user_id.id')
        for rec in self:
            rec.th_hidden_button =True if self.env.user.id in domain else False

    @api.depends('th_project_lpm_id')
    def _compute_production_standard(self):
        for rec in self:
            standard = []
            if rec.th_project_lpm_id.th_product_manufacturing_ids:
                # Lấy tất cả production standards và sắp xếp theo tên
                production_standards = rec.th_project_lpm_id.th_product_manufacturing_ids.mapped(
                    'th_production_standard_id')
                sorted_standards = production_standards.sorted(key=lambda r: r.th_standard_code)
                standard.extend(sorted_standards.ids)

            rec.th_production_standard_ids = standard if standard else [(5, 0, 0)]

    @api.model
    def _th_action_view_approve_project(self, module_name, action_name):
        """
        Hàm chung cho hành động mở dự án ngắn hạn, dài hạn
        """
        origin_ids = self.env['th.origin'].search([('th_module_ids.name', '=', module_name)]).ids
        if module_name == 'APM':
            return {
                'name': action_name,
                'type': 'ir.actions.act_window',
                'res_model': 'th.approve.project',
                'view_mode': 'kanban,tree,form',
                'domain': [('th_customers', 'in', origin_ids)],
                'context': {'create': 0, 'search_default_state': True},
                'views': [
                    (self.env.ref("th_lpm.th_approve_project_short_kanban_view").id, 'kanban'),
                    (self.env.ref("th_lpm.th_approve_project_short_tree_view").id, 'tree'),
                    (self.env.ref("th_lpm.th_approve_project_short_form_view").id, 'form'),
                ],
                'help': """
                    <p class="o_view_nocontent_smiling_face">
                        Tạo dự án sản xuất mới
                    </p>
                    <p>
                        Tạo dự án sản xuất để quản lý và theo dõi tiến độ phê duyệt
                    </p>
                """,
            }
        else:
            return {
                'name': action_name,
                'type': 'ir.actions.act_window',
                'res_model': 'th.approve.project',
                'view_mode': 'kanban,tree,form',
                'domain': [('th_customers', 'in', origin_ids)],
                'context': {'create': 0, 'search_default_state': True},
                'views': [
                    (self.env.ref("th_lpm.th_approve_project_kanban_view").id, 'kanban'),
                    (self.env.ref("th_lpm.th_approve_project_tree_view").id, 'tree'),
                    (self.env.ref("th_lpm.th_approve_project_form_view").id, 'form'),
                ],
                'help': """
                    <p class="o_view_nocontent_smiling_face">
                        Tạo dự án sản xuất mới
                    </p>
                    <p>
                        Tạo dự án sản xuất để quản lý và theo dõi tiến độ phê duyệt
                    </p>
                """,
            }

    @api.model
    def th_action_view_approve_project_short(self):
        return self._th_action_view_approve_project('APM', 'Dự án ngắn hạn')

    @api.model
    def th_action_view_approve_project_long(self):
        return self._th_action_view_approve_project('CRM', 'Dự án dài hạn')

    def action_approved(self):
        for rec in self.th_user_approve_ids:
            if self.env.user.id == rec.th_user_id.id:
                rec.status = 'approved'
        if not self.th_user_approve_ids.filtered(lambda d: d.status != 'approved'):
            self.state = 'approved'
        else:
            return True

    def action_draft(self):
        for rec in self.th_user_approve_ids:
            rec.status = 'draft'
        self.state = 'draft'
        return True

    def action_pending(self):
        for rec in self.th_user_approve_ids:
            rec.status = 'pending'
        self.state = 'pending'
        return True

    def action_cancel(self):
        for rec in self.th_user_approve_ids:
            rec.status = 'cancel'
        self.state = 'cancel'
        return True

    @api.depends("th_user_approve_ids")
    def _compute_state(self):
        for rec in self:
            if rec.th_user_approve_ids:
                statuses = self.th_user_approve_ids.mapped('status')
                if self.ids == False:
                    self.state = 'draft'
                elif all(status == 'approved' for status in statuses):
                    self.state = 'approved'
                else:
                    self.state = 'draft'
                # if rec.env.user in rec.th_user_approve_ids.mapped('th_user_id'):
                #     rec.state = rec.th_user_approve_ids.filtered(lambda d: d.th_user_id == rec.env.user)[0].status
                # else:
                #     for approver in rec.th_user_approve_ids:
                #         rec.state = approver.status
            else:
                rec.state = 'pending'
    def _group_expand_states(self, states, domain, order):
        return [key for key, val in type(self).state.selection]

    def write(self, values):
        res = super(ThApproveProject, self).write(values)
        for rec in self:
            if values.get('state') == 'approved':
                rec.th_project_lpm_id.th_approve = True
            elif 'state' in values and values.get('state') != 'approved':
                rec.th_project_lpm_id.th_approve = False
        return res

    @api.model_create_multi
    def create(self, values_list):
        # Add code here
        return super(ThApproveProject, self).create(values_list)

    def unlink(self):
        is_center_manager = self.env.user.has_group('th_lpm.group_lpm_center_manager')
        for rec in self:
            if rec.state == "approved":
                raise UserError(_('Không thể xóa dự án đã phê duyệt.'))
            if not is_center_manager and self.env.user not in rec.th_lead_the_project:
                raise UserError(_('Chỉ chủ trì dự án hoặc quản lý trung tâm mới có thể xóa dự án.'))
        return super().unlink()

    def action_th_products_approve_short_manufacturing(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm.th_course_action")
        action['domain'] = [('id', 'in', self.th_product_manufacturing_ids.ids)]
        return action

    def action_th_products_approve_manufacturing(self):
        for rec in self:
            action = self.env["ir.actions.actions"]._for_xml_id("th_lpm.th_approve_products_manufacturing_action")
            action['domain'] = [('id', 'in', rec.th_product_manufacturing_ids.ids)]
            action['context'] = {'default_th_project_lpm_id': rec.th_project_lpm_id.id,'create': False}
        return action
    
    
    def action_th_transfer_lpm2(self):
        """
        Chuyển/Đồng bộ toàn bộ danh sách học phần từ LPM1 sang LPM2
        Có thể thực hiện nhiều lần để cập nhật dữ liệu
        """
        if self.state != 'approved':
            raise UserError("Chỉ có thể chuyển dự án đã được phê duyệt sang LPM2!")
        
        th_type_course = ''
        # Kiểm tra dự án là dài hạn hay ngắn hạn
        if self.th_project_lpm_id.th_university_id.th_module_ids:
            for module in self.th_project_lpm_id.th_university_id.th_module_ids:
                if module.name == 'APM':
                    # Xử lý cho dự án ngắn hạn
                    th_type_course = 'Short_type'
                    break
                else:
                    # Xử lý cho dự án dài hạn
                    th_type_course = 'Long_type'

        # Tìm dự án trong LPM2
        lpm2_project = self.env['th.project.lpm2'].search([
            ('th_project_code', '=', self.th_project_lpm_id.th_project_code)
        ], limit=1)
        
        # Tìm các office production tương ứng với team names và chỉ lấy những team có trong LPM2
        office_production_ids = []
        valid_office_productions = []
        if self.th_project_lpm_id.th_team_ids:
            # Lấy tất cả office production có sẵn trong LPM2
            all_office_production = self.env['th.office.production'].search([])
            available_office_names = set(all_office_production.mapped('name'))
            
            for team in self.th_project_lpm_id.th_team_ids:
                # Chỉ thêm vào nếu team name tồn tại trong LPM2
                if team.name in available_office_names:
                    office_production = all_office_production.filtered(lambda x: x.name == team.name)
                    if office_production:
                        office_production_ids.append(office_production[0].id)
                        valid_office_productions.append(office_production[0])

        # Lọc thành viên dự án chỉ lấy những người nằm trong các office production hợp lệ
        valid_member_ids = []
        if valid_office_productions and self.th_project_lpm_id.th_project_members:
            # Lấy tất cả user_ids từ các office production hợp lệ
            all_office_user_ids = set()
            for office in valid_office_productions:
                all_office_user_ids.update(office.th_user_ids.ids)
                # Thêm cả manager nếu có
                if office.th_manager_id:
                    all_office_user_ids.add(office.th_manager_id.id)
            
            # Lọc thành viên dự án chỉ lấy những người có trong office production
            for member in self.th_project_lpm_id.th_project_members:
                if member.id in all_office_user_ids:
                    valid_member_ids.append(member.id)
        else:
            # Nếu không có office production hợp lệ thì không có thành viên nào được đồng bộ
            valid_member_ids = []

        project_data = {
            'name': self.th_project_lpm_id.name,
            'th_project_code': self.th_project_lpm_id.th_project_code,
            'th_description': self.th_project_lpm_id.th_description,
            'th_project_manager_ids': [(6, 0, self.th_project_lpm_id.th_lead_the_project.ids)],
            'th_member_ids': [(6, 0, valid_member_ids)] if valid_member_ids else False,
            'th_production_office_ids': [(6, 0, office_production_ids)] if office_production_ids else False,
            'th_start_date': self.th_project_lpm_id.th_start_date,
            'th_end_date': self.th_project_lpm_id.th_end_date,
            'th_origin_id': self.th_project_lpm_id.th_university_id.id if self.th_project_lpm_id.th_university_id else False,
            'th_is_project_lpm1': True,
        }
        
        created_courses = 0
        updated_courses = 0
        is_project_updated = False
        
        if lpm2_project:
            # Cập nhật dự án nếu có thay đổi
            update_fields = {}
            for field, new_value in project_data.items():
                current_value = getattr(lpm2_project, field)
                
                # Xử lý riêng cho trường Many2many
                if field == 'th_project_manager_ids':
                    if set(current_value.ids) != set(new_value[0][2]):
                        update_fields[field] = new_value
                # Xử lý đặc biệt cho th_member_ids
                elif field == 'th_member_ids':
                    # Lấy danh sách thành viên hiện tại trong LPM2
                    current_member_ids = set(current_value.ids)
                    # Lấy danh sách thành viên mới được lọc từ LPM1
                    new_member_ids = set(new_value[0][2]) if new_value else set()
                    
                    # Kiểm tra xem có sự thay đổi không
                    if current_member_ids != new_member_ids:
                        # Tính toán lại danh sách thành viên hợp lệ dựa trên office production
                        all_office_production = self.env['th.office.production'].search([])
                        available_office_names = set(all_office_production.mapped('name'))
                        
                        # Lấy các office production hợp lệ
                        valid_office_productions = []
                        for team in self.th_project_lpm_id.th_team_ids:
                            if team.name in available_office_names:
                                office_production = all_office_production.filtered(lambda x: x.name == team.name)
                                if office_production:
                                    valid_office_productions.append(office_production[0])
                        
                        # Lọc thành viên chỉ lấy những người có trong office production
                        valid_member_ids = []
                        if valid_office_productions and self.th_project_lpm_id.th_project_members:
                            all_office_user_ids = set()
                            for office in valid_office_productions:
                                all_office_user_ids.update(office.th_user_ids.ids)
                                if office.th_manager_id:
                                    all_office_user_ids.add(office.th_manager_id.id)
                            
                            for member in self.th_project_lpm_id.th_project_members:
                                if member.id in all_office_user_ids:
                                    valid_member_ids.append(member.id)
                        
                        # Chỉ cập nhật nếu có sự khác biệt
                        if set(current_member_ids) != set(valid_member_ids):
                            update_fields[field] = [(6, 0, valid_member_ids)] if valid_member_ids else [(5,)]
                # Xử lý đặc biệt cho th_production_office_ids
                elif field == 'th_production_office_ids':
                    # Lấy danh sách office production hiện tại trong LPM2
                    current_office_ids = set(current_value.ids)
                    # Lấy danh sách office production mới từ teams trong LPM1
                    new_office_ids = set(new_value[0][2]) if new_value else set()
                    
                    # Kiểm tra xem có sự thay đổi không
                    if current_office_ids != new_office_ids:
                        # Lấy tất cả office production có sẵn trong LPM2
                        all_office_production = self.env['th.office.production'].search([])
                        available_office_names = set(all_office_production.mapped('name'))
                        
                        # Lọc chỉ những team có tồn tại trong LPM2
                        valid_office_ids = []
                        for team in self.th_project_lpm_id.th_team_ids:
                            if team.name in available_office_names:
                                office_production = all_office_production.filtered(lambda x: x.name == team.name)
                                if office_production:
                                    valid_office_ids.append(office_production[0].id)
                        
                        # Chỉ cập nhật nếu có office production hợp lệ
                        if valid_office_ids:
                            update_fields[field] = [(6, 0, valid_office_ids)]
                        # Nếu không có team nào khớp với office production trong LPM2, giữ nguyên giá trị hiện tại
                # Xử lý riêng cho trường Many2one
                elif lpm2_project._fields[field].type == 'many2one':
                    # So sánh ID của Many2one với giá trị mới
                    current_id = current_value.id if current_value else False
                    if current_id != new_value:
                        update_fields[field] = new_value
                else:
                    # Xử lý cho các trường thông thường
                    if current_value != new_value:
                        update_fields[field] = new_value
            
            if update_fields:
                lpm2_project.write(update_fields)
                is_project_updated = True
                # Ghi log cập nhật dự án
                updated_field_names = []
                for field in update_fields.keys():
                    field_label = lpm2_project._fields[field].string
                    updated_field_names.append(field_label)
                
                lpm2_project.message_post(
                    body=f"Dự án được cập nhật từ LPM1. Các trường thay đổi: {', '.join(updated_field_names)}",
                    message_type='notification'
                )
        else:
            if th_type_course == 'Short_type':
                approved_status = self.env.ref(
                    'th_lpm2.th_project_status_short_approved',
                    raise_if_not_found=False,
                )
            elif th_type_course == 'Long_type':
                approved_status = self.env.ref(
                    'th_lpm2.th_project_status_long_approved',
                    raise_if_not_found=False,
                )
            if not approved_status:
                raise UserError(
                    "Không tìm thấy trạng thái 'Phê duyệt dự án'.")
            # Tạo dự án mới với trạnh thái phê duyệt
            lpm2_project = self.env['th.project.lpm2'].create({
                **project_data,
                'th_project_status_id': approved_status.id,
            })

        # Xử lý các học phần
        for manufacturing in self.th_product_manufacturing_ids:
            course_data = {
                'th_project_template_id': manufacturing.th_project_template_id.id if manufacturing.th_project_template_id else False,
                'th_course_code': manufacturing.th_default_code if th_type_course == 'Short_type' else manufacturing.th_term_code,
                'th_production_standard': manufacturing.th_production_standard_id.th_description_attribute if manufacturing.th_production_standard_id else '',
                'th_project_id': lpm2_project.id,
                'th_aum_code': manufacturing.th_default_code if th_type_course == 'Long_type' else False,
                'th_credit': manufacturing.th_number_of_credits,
                'th_type': manufacturing.th_type,
                'th_language': manufacturing.th_language,
                'th_type_object': manufacturing.th_object_type_name,
                'th_origin_id': manufacturing.th_units_used_id.id if manufacturing.th_units_used_id else False,
                'th_major_ids': [(6, 0, manufacturing.th_major_ids.ids)],
                'th_is_course_lpm1': True,
                'th_lecturer_status': 'not_available',
                'th_production_status': 'not_started',
                'th_evaluation_status': 'not_sent',
                'th_solution_line': manufacturing.th_c1,
                'th_subject': manufacturing.th_c2,
                'th_topic': manufacturing.th_c3,
            }
            
            # Tìm học phần đã tồn tại trong LPM2
            course_code = manufacturing.th_default_code if th_type_course == 'Short_type' else manufacturing.th_term_code
            existing_course = self.env['th.course.lpm2'].search([
                ('th_course_code', '=', course_code),
                ('th_project_id', '=', lpm2_project.id)
            ], limit=1)
            
            if existing_course:
                # Cập nhật học phần nếu có thay đổi
                course_update_fields = {}
                for field, new_value in course_data.items():
                    if field == 'th_project_id':  # Bỏ qua trường project_id
                        continue
                        
                    current_value = getattr(existing_course, field)
                    
                    # Xử lý riêng cho trường Many2many
                    if field == 'th_major_ids':
                        if set(current_value.ids) != set(new_value[0][2]):
                            course_update_fields[field] = new_value
                    # Xử lý riêng cho trường Many2one
                    elif existing_course._fields[field].type == 'many2one':
                        # So sánh ID của Many2one với giá trị mới
                        current_id = current_value.id if current_value else False
                        if current_id != new_value:
                            course_update_fields[field] = new_value
                    else:
                        # Xử lý cho các trường thông thường
                        if current_value != new_value:
                            course_update_fields[field] = new_value
                
                if course_update_fields:
                    existing_course.write(course_update_fields)
                    updated_courses += 1
            else:
                # Tạo học phần mới
                self.env['th.course.lpm2'].create(course_data)
                created_courses += 1
        
        # Đánh dấu đã chuyển sang LPM2
        if not self.th_project_lpm_id.th_is_lpm2:
            self.th_project_lpm_id.th_is_lpm2 = True
        
        # Tạo thông báo phù hợp
        if created_courses > 0 and updated_courses > 0:
            message = f"Đã tạo mới {created_courses} học phần và cập nhật {updated_courses} học phần trong LPM2"
        elif created_courses > 0:
            message = f"Đã tạo mới {created_courses} học phần trong LPM2"
        elif updated_courses > 0:
            message = f"Đã cập nhật {updated_courses} học phần trong LPM2"
        else:
            message = "Không có thay đổi nào được phát hiện"
        
        if is_project_updated:
            message += ". Thông tin dự án đã được cập nhật"
        
        # Ghi log note tại LPM1
        self.message_post(
            body=f"Đồng bộ dữ liệu sang LPM2 với mã dự án: {lpm2_project.th_project_code}. {message}",
            message_type='notification'
        )
        
        # Ghi log note tại LPM2
        lpm2_project.message_post(
            body=f"Dữ liệu được đồng bộ từ LPM1. {message}. Dự án gốc LPM1: {self.th_project_lpm_id.th_project_code}",
            message_type='notification'
        )
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công!',
                'message': message,
                'type': 'success',
                'sticky': False,
            }
        }
    
class ApprovalCategory(models.Model):
    _inherit = 'th.custom.approval.category'

    def create_request_product(self):
        action = {
            "name": _("Phê duyệt sản phẩm"),
            "type": "ir.actions.act_window",
            "res_model": "th.custom.approval.request",
            "views": [[self.env.ref("th_lpm.approval_request_product_view_tree").id, "tree"], [False, "form"]],
            "domain": [('th_category_id', "=",  self.env.ref('th_lpm.th_custom_approval_product_category_data').id)],
            "context": {
                'create': True,
                'form_view_initial_mode': 'edit',
                'default_name': _('New') if self.th_automated_sequence else self.name,
                'default_th_category_id': self.env.ref('th_lpm.th_custom_approval_product_category_data').id,
                'default_request_owner_id': self.env.user.id,
                'default_request_status': 'new'
            },
        }

        return action

