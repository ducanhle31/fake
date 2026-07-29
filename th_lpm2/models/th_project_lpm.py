from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from odoo.tools.safe_eval import safe_eval
import json

class ThProjectLpm(models.Model):
    _name = 'th.project.lpm2'
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = 'Dự án sản xuất học liệu LPM2'

    name = fields.Char(string='Tên dự án')
    th_project_code = fields.Char(string='Mã dự án')
    th_description = fields.Text(string='Diễn giải')
    th_course_count = fields.Integer(string='Số lượng khóa học', compute='_compute_course_count')
    th_project_manager_ids = fields.Many2many('res.users',
                                              'project_manager_users_rel',
                                              'project_id',
                                              'user_id',
                                              string='Quản lý dự án')
    th_member_ids = fields.Many2many('res.users',
                                     'project_member_users_rel',
                                     'project_id',
                                     'user_id',
                                     string='Nhân sự tham gia')
    th_start_date = fields.Date(string="Ngày bắt đầu")
    th_end_date = fields.Date(string="Ngày kết thúc")
    th_department = fields.Char(string='Bộ phận')
    th_production_office_ids = fields.Many2many('th.office.production', string='Phòng sản xuất')
    th_project_status_id = fields.Many2one('th.project.status', string='Trạng thái dự án',
                                           group_expand='_read_group_request_status')
    th_course_ids = fields.One2many('th.course.lpm2', 'th_project_id', string='Danh sách khóa học')
    th_origin_id = fields.Many2one('th.origin', string='Trường')

    # các trường này sẽ được sử dụng trong dự án dài hạn
    th_customer_object = fields.Char(string='Đối tượng khách hàng')
    th_major_ids = fields.Many2many('th.major', string='Ngành học')
    # th_project_manager_id_domain = fields.Char(compute='_compute_project_manager_id_domain', string='Domain quản lý dự án')
    th_members_domain = fields.Char(compute='_compute_members_domain', string='Domain thành viên')
    th_is_project_lpm1 = fields.Boolean(string='Dự án từ LPM1', default=False)
    th_total_produced = fields.Integer(string='Tổng hoàn thành sản xuất', default=0)
    th_total_paid = fields.Integer(string='Tổng thanh toán', default=0)

    # Tự động set quản lý dự án là trưởng nhóm của các phòng sx đã chọn
    @api.onchange('th_production_office_ids')
    def _onchange_th_production_office_ids(self):
        if self.th_production_office_ids:
            managers = self.th_production_office_ids.mapped('th_manager_id')
            if managers:
                self.update({'th_project_manager_ids': [(6, 0, managers.ids)]})
            else:
                # Xóa cả quản lý và thành viên nếu không có phòng sx nào được chọn
                self.update({
                    'th_project_manager_ids': [(5, 0, 0)],
                    'th_member_ids': [(5, 0, 0)]
                })

    # Tính domain cho thành viên dự án dựa trên phòng sx
    @api.depends('th_production_office_ids')
    def _compute_members_domain(self):
        for rec in self:
            member_ids = []
            # Lấy toàn bộ thành viên của tất cả phòng sx đã chọn
            for team in rec.th_production_office_ids:
                if team.th_user_ids:
                    member_ids.extend(team.th_user_ids.ids)
            # Loại bỏ trùng
            member_ids = list(set(member_ids))
            # Nếu có thành viên thì tạo domain, nếu không thì trả về domain rỗng
            rec.th_members_domain = json.dumps([('id', 'in', member_ids)]) if member_ids else json.dumps(
                [('id', '=', 0)])

    # Đảm bảo thành viên dự án luôn thuộc các phòng sx đã chọn
    @api.onchange('th_production_office_ids', 'th_member_ids')
    def _onchange_th_production_office_ids_remove_members(self):
        if self.th_production_office_ids:
            # Lấy tất cả thành viên hợp lệ từ các phòng sx đã chọn
            valid_member_ids = set(self.th_production_office_ids.mapped('th_user_ids').ids)

            # Kiểm tra và chỉ giữ lại những thành viên hợp lệ
            current_members = set(self.th_member_ids.ids)
            invalid_members = current_members - valid_member_ids

            if invalid_members:
                # Loại bỏ thành viên không hợp lệ
                valid_members = current_members - invalid_members
                self.th_member_ids = [(6, 0, list(valid_members))]
        else:
            # Nếu không chọn phòng sx nào → xoá toàn bộ thành viên
            self.th_member_ids = [(5, 0, 0)]
            self.th_project_manager_ids = [(5, 0, 0)]

    # mở view cấu hình dự án
    def th_lpm_project_config_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_project_form_action")
        action.update({
            'res_id': self.id,
            'view_mode': 'form',
            'context': {'th_type_status': 'short_status'},
        })
        return action

    # mở view khóa học
    def th_lpm_action_view_courses(self):
        # Sử dụng action có domain filter theo active_id để persist khi reload
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_course_action")

        # Xử lý context an toàn
        current_context = action.get('context', {})
        if isinstance(current_context, str):
            # Sử dụng safe_eval với context chứa active_id
            eval_context = {'active_id': self.id}
            try:
                current_context = safe_eval(current_context, eval_context) if current_context else {}
            except:
                # Nếu eval thất bại, sử dụng context mặc định
                current_context = {}

        # Merge context với thông tin project
        action['context'] = dict(current_context, **{
            'active_id': self.id,
            'active_model': 'th.project.lpm',
            'default_th_project_id': self.id,
            'create': 1,
        })

        return action

    # tính số lượng khóa học trong dự án
    @api.depends('th_course_ids')
    def _compute_course_count(self):
        for rec in self:
            rec.th_course_count = len(rec.th_course_ids)

    # kiểm tra mã và tên dự án có trùng lặp không
    @api.constrains('th_project_code')
    def _check_unique_code_name(self):
        for rec in self:
            domain = [('id', '!=', rec.id),('th_project_code', '=', rec.th_project_code)]
            if self.search_count(domain):
                raise ValidationError('Không được trùng mã dự án!')

    @api.model
    def _read_group_request_status(self, stages, domain, order):
        if self.env.context.get('th_type_status') == 'short_status':
            rec = self.env['th.project.status'].search([('th_type_status', '=', 'short_status')])
        else:
            rec = self.env['th.project.status'].search([('th_type_status', '=', 'long_status')])
        return rec

    # mở view cấu hình dự án
    def th_lpm_long_project_config_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_long_project_form_action")
        action.update({
            'res_id': self.id,
            'view_mode': 'form',
            'context': {'th_type_status': 'long_status'},
        })
        return action

    # mở view học phần
    def th_lpm_action_view_long_courses(self):
        # Sử dụng action có domain filter theo active_id để persist khi reload
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_long_course_action")

        # Xử lý context an toàn
        current_context = action.get('context', {})
        if isinstance(current_context, str):
            # Sử dụng safe_eval với context chứa active_id
            eval_context = {'active_id': self.id}
            try:
                current_context = safe_eval(current_context, eval_context) if current_context else {}
            except:
                # Nếu eval thất bại, sử dụng context mặc định
                current_context = {}

        # Merge context với thông tin project
        action['context'] = dict(current_context, **{
            'active_id': self.id,
            'active_model': 'th.project.lpm',
            'default_th_project_id': self.id,
            'create': 1,
        })

        return action

    @api.model
    def create(self, vals):
        # Nếu có phòng sản xuất được chọn, tự động thêm quản lý
        if vals.get('th_production_office_ids'):
            # Chuyển đổi format của th_production_office_ids từ vals
            if vals['th_production_office_ids'][0][0] == 6:
                office_ids = vals['th_production_office_ids'][0][2]
            else:
                office_ids = []
                for command in vals['th_production_office_ids']:
                    if command[0] == 4:
                        office_ids.append(command[1])
                    elif command[0] == 6:
                        office_ids = command[2]
                        break

            if office_ids:
                offices = self.env['th.office.production'].browse(office_ids)
                manager_ids = offices.mapped('th_manager_id').ids
                if manager_ids:
                    vals['th_project_manager_ids'] = [(6, 0, manager_ids)]

        return super().create(vals)

    def write(self, vals):
        # Nếu có thay đổi phòng sản xuất, tự động cập nhật quản lý
        if vals.get('th_production_office_ids'):
            # Chuyển đổi format của th_production_office_ids từ vals
            if vals['th_production_office_ids'][0][0] == 6:
                office_ids = vals['th_production_office_ids'][0][2]
            else:
                office_ids = []
                for command in vals['th_production_office_ids']:
                    if command[0] == 4:
                        office_ids.append(command[1])
                    elif command[0] == 6:
                        office_ids = command[2]
                        break

            if office_ids:
                offices = self.env['th.office.production'].browse(office_ids)
                manager_ids = offices.mapped('th_manager_id').ids
                if manager_ids:
                    vals['th_project_manager_ids'] = [(6, 0, manager_ids)]
            else:
                vals['th_project_manager_ids'] = [(5, 0, 0)]
                vals['th_member_ids'] = [(5, 0, 0)]

        return super().write(vals)
