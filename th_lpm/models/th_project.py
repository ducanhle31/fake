from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import json

class ThProject(models.Model):
    _name = 'th.project.lpm'
    _description = "Dự án"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    th_project_code = fields.Char(string="Mã dự án", required=True)
    name = fields.Char(string="Tên", required=True)
    th_description = fields.Text(string="Mô tả")
    th_project_scope = fields.Text(string="Phạm vi dự án")
    th_implementation_unit = fields.Char(string="Đơn vị thực hiện")
    th_lead_the_project = fields.Many2many('res.users','th_project_lpm_lead_rel','project_id','user_id',  string="Chủ trì dự án")
    th_project_members = fields.Many2many('res.users','th_project_lpm_member_rel','project_id','user_id', string="Thành viên dự án")
    th_start_date = fields.Date(string="Ngày bắt đầu")
    th_end_date = fields.Date(string="Ngày kết thúc")
    th_university_id = fields.Many2one('th.origin', string="Trường")
    th_catalog_warehouse_id = fields.Many2one('th.catalog.warehouse', string="Danh mục sản xuất")
    th_product_manufacturing_ids = fields.One2many('th.product.manufacturing', 'th_project_lpm_id', string="môn")
    th_catalog_warehouse_Selection = fields.Selection(selection='_get_warehouse_selection',
                                                       string="Danh mục sản xuất",
                                                       group_expand='_group_expand_states')
    th_total_proposed_costs = fields.Float(string='Tổng chi phí đề xuất theo tín chỉ', readonly=True)
    th_total_object_costs = fields.Float(string='Tổng chi phí đề xuất theo môn',readonly=True)
    th_total_production_costs = fields.Float(string="Tổng chi phí sản xuất theo TCSX (Dự kiến)", compute="_th_total_production_costs")
    th_production_number = fields.Integer(string="Số lượng môn",readonly=True)
    th_cost_qa = fields.Float(string='Chi Phí QA', compute='_compute_th_costs_incurred')
    th_percent_cost_qa = fields.Float(string='Phần trăm chi phí QA', default='30')
    th_percent_costs_incurred = fields.Float(string='Phần trăm chi phí phát sinh', default='10')
    th_costs_incurred = fields.Float(string='Chi phí phát sinh')
    th_selection_costs = fields.Selection(
        selection=[('proposed', 'Theo tín chỉ'),
                   ('object', 'Theo môn')], string="Chi phí theo")
    th_approve = fields.Boolean(string="Đã được phê duyệt")
    th_is_lpm2 = fields.Boolean(string="Đã chuyển sang LPM2", default=False)
    readonly_domain = fields.Char(compute="_compute_readonly_domain")
    th_team_ids = fields.Many2many('th.team', string="Đội nhóm")
    th_lead_domain = fields.Char(compute='_compute_lead_domain', string='Domain chủ trì')
    th_members_domain = fields.Char(compute='_compute_members_domain', string='Domain thành viên')
    th_estimated_cost = fields.Float(string="Chi phí dự kiến")

    @api.constrains('th_project_code','name')
    def _th_check_unique_project_code_name(self):
        """
        Check ràng buộc mã và tên dự án là duy nhất
        """
        for rec in self:
            if self.search_count([('th_project_code', '=', rec.th_project_code), ('id', '!=', rec.id)]) > 0:
                raise ValidationError(_('Mã dự án "%s" đã tồn tại') % rec.th_project_code)
            if self.search_count([('name', '=', rec.name), ('id', '!=', rec.id)]) > 0:
                raise ValidationError(_('Tên dự án "%s" đã tồn tại') % rec.name)

    # mở view dài hạn
    @api.model
    def th_action_view_project_long_term(self):
        origin = self.env['th.origin'].search([('th_module_ids.name', '=', 'CRM')]).ids
        return {
            'name': 'Kế hoạch dài hạn',
            'type': 'ir.actions.act_window',
            'res_model': 'th.project.lpm',
            'view_mode': 'tree, kanban, form',
            'domain': [('th_university_id', 'in', origin)],
            'context': {'search_default_th_catalog_warehouse_id': True,  'default_project_type': 'long_term'},
            'views': [
                (self.env.ref("th_lpm.th_project_view_tree").id, 'tree'),
                (self.env.ref("th_lpm.th_project_view_kanban").id, 'kanban'),
                (self.env.ref("th_lpm.th_project_view_form").id, 'form'),
            ],
        }

    # mở view ngắn hạn
    @api.model
    def th_action_view_project_short_term(self):
        origin = self.env['th.origin'].search([('th_module_ids.name', '=', 'APM')]).ids
        return {
            'name': 'Kế hoạch ngắn hạn',
            'type': 'ir.actions.act_window',
            'res_model': 'th.project.lpm',
            'view_mode': 'tree, kanban, form',
            'domain': [('th_university_id', 'in', origin)],
            'context': {'search_default_th_catalog_warehouse_id': True, 'default_project_type': 'short_term'},
            'views': [
                (self.env.ref("th_lpm.th_short_project_view_tree").id, 'tree'),
                (self.env.ref("th_lpm.th_short_project_view_kanban").id, 'kanban'),
                (self.env.ref("th_lpm.th_short_project_view_form").id, 'form'),
            ],
        }

    # domain cho trường dựa trên phân loại dự án
    @api.onchange('th_university_id')
    def _compute_university_domain(self):
        if self.env.context.get('default_project_type') == 'long_term':
            origin_ids = self.env['th.origin'].search([('th_module_ids.name', '=', 'CRM')]).ids
        else:
            origin_ids = self.env['th.origin'].search([('th_module_ids.name', '=', 'APM')]).ids

        return {'domain': {'th_university_id': [('id', 'in', origin_ids)]}}

    # domain cho chủ trì dự án dựa trên đội nhóm đã chọn
    @api.depends('th_team_ids')
    def _compute_lead_domain(self):
        for rec in self:
            user_ids = []
            for team in rec.th_team_ids:
                if team.th_manager_id:
                    user_ids.append(team.th_manager_id.id)
            user_ids = list(set(user_ids))
            # Tạo domain cho chủ trì dự án - chỉ cho phép chọn trưởng nhóm của các đội đã chọn
            rec.th_lead_domain = json.dumps([('id', 'in', user_ids)]) if user_ids else json.dumps([('id', '=', 0)])

    # Tự động set chủ trì dự án là trưởng nhóm của các đội nhóm đã chọn
    @api.onchange('th_team_ids')
    def _onchange_th_team_ids(self):
        if self.th_team_ids:
            managers = self.th_team_ids.mapped('th_manager_id')
            self.th_lead_the_project = [(6, 0, managers.ids)]
        else:
            # Xóa cả chủ trì và thành viên nếu không có đội nhóm nào được chọn
            self.th_lead_the_project = [(5, 0, 0)]
            self.th_project_members = [(5, 0, 0)]

    # Tính domain cho thành viên dự án dựa trên đội nhóm
    @api.depends('th_team_ids')
    def _compute_members_domain(self):
        for rec in self:
            member_ids = []
            # Lấy toàn bộ thành viên của tất cả đội nhóm đã chọn
            for team in rec.th_team_ids:
                if team.th_user_ids:
                    member_ids.extend(team.th_user_ids.ids)
            # Loại bỏ trùng
            member_ids = list(set(member_ids))
            # Nếu có thành viên thì tạo domain, nếu không thì trả về domain rỗng
            rec.th_members_domain = json.dumps([('id', 'in', member_ids)]) if member_ids else json.dumps(
                [('id', '=', 0)])

    # Đảm bảo thành viên dự án luôn thuộc các đội nhóm đã chọn
    @api.onchange('th_team_ids', 'th_project_members')
    def _onchange_th_team_ids_remove_members(self):
        if self.th_team_ids:
            # Lấy tất cả thành viên hợp lệ từ các đội nhóm đã chọn
            valid_member_ids = set(self.th_team_ids.mapped('th_user_ids').ids)

            # Kiểm tra và chỉ giữ lại những thành viên hợp lệ
            current_members = set(self.th_project_members.ids)
            invalid_members = current_members - valid_member_ids

            if invalid_members:
                # Loại bỏ thành viên không hợp lệ
                valid_members = current_members - invalid_members
                self.th_project_members = [(6, 0, list(valid_members))]
        else:
            # Nếu không chọn đội nhóm nào → xoá toàn bộ thành viên
            self.th_project_members = [(5, 0, 0)]

    def write(self, vals):
        if 'th_team_ids' in vals and vals.get('th_team_ids'):
            for command in vals['th_team_ids']:
                if command[0] == 6:  # command (6, _, ids) means replace all
                    teams = self.env['th.team'].browse(command[2])
                    managers = teams.mapped('th_manager_id')
                    # Cập nhật lại chủ trì dự án
                    if managers:
                        vals['th_lead_the_project'] = [(6, 0, managers.ids)]
                    break
        return super(ThProject, self).write(vals)

    @api.model
    def create(self, vals):
        if 'th_team_ids' in vals:
            # Xử lý các lệnh của th_team_ids
            team_ids = []
            for command in vals.get('th_team_ids', []):
                if command[0] == 4:  # Thêm từng đội nhóm
                    team_ids.append(command[1])
                elif command[0] == 6:  # Thay thế toàn bộ danh sách
                    team_ids = command[2]
            if team_ids:
                teams = self.env['th.team'].browse(team_ids)
                managers = teams.mapped('th_manager_id')
                if managers:
                    vals['th_lead_the_project'] = [(6, 0, managers.ids)]
        return super(ThProject, self).create(vals)

    def unlink(self):
        is_center_manager = self.env.user.has_group('th_lpm.group_lpm_center_manager')
        for rec in self:
            if rec.th_approve:
                raise UserError(_('Không thể xóa kế hoạch của dự án đã phê duyệt.'))
            if not is_center_manager and self.env.user not in rec.th_lead_the_project:
                raise UserError(_('Chỉ chủ trì dự án hoặc quản lý trung tâm mới có thể xóa dự án.'))
        return super().unlink()

    def _compute_readonly_domain(self):
        is_center_manager = self.env.user.has_group('th_lpm.group_lpm_center_manager')
        for rec in self:
            if not rec.th_approve or is_center_manager or self.env.user in rec.th_lead_the_project:
                rec.readonly_domain = False
            else:
                rec.readonly_domain = json.dumps([])

    @api.depends('th_selection_costs', 'th_percent_cost_qa', 'th_percent_costs_incurred')
    def _compute_th_costs_incurred(self):
        for rec in self:
            if rec.th_selection_costs == 'proposed' and rec.th_total_proposed_costs > 0:
                rec.th_costs_incurred = (rec.th_total_proposed_costs / 100) * rec.th_percent_costs_incurred
                rec.th_cost_qa = (rec.th_total_proposed_costs / 100) * rec.th_percent_cost_qa
            elif rec.th_selection_costs == 'object' and rec.th_total_object_costs > 0:
                rec.th_costs_incurred = (rec.th_total_object_costs / 100) * rec.th_percent_costs_incurred
                rec.th_cost_qa = (rec.th_total_object_costs / 100) * rec.th_percent_cost_qa
            else:
                rec.th_costs_incurred = 0
                rec.th_cost_qa = 0
    @api.model
    def _get_warehouse_selection(self):
        warehouses = self.env['th.catalog.warehouse'].search([])
        return [(str(warehouse.id), warehouse.name) for warehouse in warehouses]
    @api.model
    def _group_expand_states(self, states, domain, order):
        warehouses = self.env['th.catalog.warehouse'].search([])
        state = [(str(warehouse.id), warehouse.name) for warehouse in warehouses]
        return [key for key, val in state]

    def action_th_product_manufacturing(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm.th_product_manufacturing_action")
        return action

    def action_th_course(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm.th_course_action")
        action['context'] = {
            'default_th_project_lpm_id': self.id,
            'default_th_units_used_id': self.th_university_id.id
        }
        return action

    # @api.model
    # def _th_total_production_costs(self):
    #     for rec in self:
    #         cost = 0
    #         th_total_object_costs = 0
    #         th_total_proposed_costs = 0
    #         th_production_number = 0
    #         if rec.th_product_manufacturing_ids:
    #             for record in rec.th_product_manufacturing_ids:
    #                 cost += record.th_standard_costs
    #                 th_total_object_costs += record.th_object_costs
    #                 th_total_proposed_costs += record.th_proposed_costs
    #                 th_production_number = len(rec.th_product_manufacturing_ids.ids)
    #         rec.th_total_production_costs = cost
    #         rec.th_total_object_costs = th_total_object_costs
    #         rec.th_total_proposed_costs = th_total_proposed_costs
    #         rec.th_production_number = th_production_number
    @api.model
    def _th_total_production_costs(self):
        for rec in self:
            rec.th_total_production_costs = sum(rec.th_product_manufacturing_ids.mapped('th_standard_costs'))
            rec.th_total_object_costs = sum(rec.th_product_manufacturing_ids.mapped('th_object_costs'))
            rec.th_total_proposed_costs = sum(rec.th_product_manufacturing_ids.mapped('th_proposed_costs'))
            rec.th_production_number = len(rec.th_product_manufacturing_ids)

    def action_th_project_lpm_transfer_lpm2(self):
        """
        Chuyển/Đồng bộ toàn bộ danh sách học phần từ LPM1 sang LPM2
        Có thể thực hiện nhiều lần để cập nhật dữ liệu
        """
        if not self.th_approve:
            raise UserError("Chỉ có thể chuyển dự án đã được phê duyệt sang LPM2!")

        th_type_course = ''
        # Kiểm tra dự án là dài hạn hay ngắn hạn
        if self.th_university_id.th_module_ids:
            for module in self.th_university_id.th_module_ids:
                if module.name == 'APM':
                    # Xử lý cho dự án ngắn hạn
                    th_type_course = 'Short_type'
                    break
                else:
                    # Xử lý cho dự án dài hạn
                    th_type_course = 'Long_type'

        # Tìm dự án trong LPM2
        lpm2_project = self.env['th.project.lpm2'].search([
            ('th_project_code', '=', self.th_project_code)
        ], limit=1)

        # Tìm các office production tương ứng với team names và chỉ lấy những team có trong LPM2
        office_production_ids = []
        valid_office_productions = []
        if self.th_team_ids:
            # Lấy tất cả office production có sẵn trong LPM2
            all_office_production = self.env['th.office.production'].search([])
            available_office_names = set(all_office_production.mapped('name'))

            for team in self.th_team_ids:
                # Chỉ thêm vào nếu team name tồn tại trong LPM2
                if team.name in available_office_names:
                    office_production = all_office_production.filtered(lambda x: x.name == team.name)
                    if office_production:
                        office_production_ids.append(office_production[0].id)
                        valid_office_productions.append(office_production[0])

        # Lọc thành viên dự án chỉ lấy những người nằm trong các office production hợp lệ
        valid_member_ids = []
        if valid_office_productions and self.th_project_members:
            # Lấy tất cả user_ids từ các office production hợp lệ
            all_office_user_ids = set()
            for office in valid_office_productions:
                all_office_user_ids.update(office.th_user_ids.ids)
                # Thêm cả manager nếu có
                if office.th_manager_id:
                    all_office_user_ids.add(office.th_manager_id.id)

            # Lọc thành viên dự án chỉ lấy những người có trong office production
            for member in self.th_project_members:
                if member.id in all_office_user_ids:
                    valid_member_ids.append(member.id)
        else:
            # Nếu không có office production hợp lệ thì không có thành viên nào được đồng bộ
            valid_member_ids = []

        project_data = {
            'name': self.name,
            'th_project_code': self.th_project_code,
            'th_description': self.th_description,
            'th_project_manager_ids': [(6, 0, self.th_lead_the_project.ids)],
            'th_member_ids': [(6, 0, valid_member_ids)] if valid_member_ids else False,
            'th_production_office_ids': [(6, 0, office_production_ids)] if office_production_ids else False,
            'th_start_date': self.th_start_date,
            'th_end_date': self.th_end_date,
            'th_origin_id': self.th_university_id.id if self.th_university_id else False,
            'th_is_project_lpm1': True,
        }

        created_courses = 0
        updated_courses = 0
        is_project_updated = False

        if self.th_is_lpm2 and lpm2_project:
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
                        for team in self.th_team_ids:
                            if team.name in available_office_names:
                                office_production = all_office_production.filtered(lambda x: x.name == team.name)
                                if office_production:
                                    valid_office_productions.append(office_production[0])

                        # Lọc thành viên chỉ lấy những người có trong office production
                        valid_member_ids = []
                        if valid_office_productions and self.th_project_members:
                            all_office_user_ids = set()
                            for office in valid_office_productions:
                                all_office_user_ids.update(office.th_user_ids.ids)
                                if office.th_manager_id:
                                    all_office_user_ids.add(office.th_manager_id.id)

                            for member in self.th_project_members:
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
                        for team in self.th_team_ids:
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
            raise UserError("Kế hoạch này chưa được được chuyển sang LPM2!")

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
            body=f"Dữ liệu được đồng bộ từ LPM1. {message}. Dự án gốc LPM1: {self.th_project_code}",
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
