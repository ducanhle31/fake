from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
import xlrd
import xlwt
import base64
from datetime import datetime, timedelta

try:
    import cStringIO as stringIOModule
except ImportError:
    try:
        import StringIO as stringIOModule
    except ImportError:
        import io as stringIOModule


class ThProfileHandoverSession(models.Model):
    _name = "th.profile.handover.session"
    _description = "Đợt bàn giao hồ sơ"

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    name = fields.Char(string='Đợt')
    state = fields.Selection(selection=[('draft', 'Nháp'),
                                        ('waiting', 'Chờ chốt'),
                                        ('completed', 'Hoàn thành')],
                             string="Trạng thái", compute='_compute_state', store=True, default='draft')
    th_origin_id = fields.Many2one('th.origin', string='Trường')
    th_student_profile_ids = fields.One2many('th.student.profile', 'th_handover_list_id', string='Hồ sơ')
    th_student_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_student_selected_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_handover_list = fields.Binary(string="Danh sách hồ sơ tải lên")
    th_file_name = fields.Char()
    th_date_of_delivery = fields.Date(string="Ngày bàn giao trường")

    def action_take_profile(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise ValidationError("Bạn không có quyền thực hiện hành động này!")

        view_id = self.env.ref('th_setup_parameters.th_student_profile_view_tree').id
        list_profile = self.env['th.student.profile'].search(
            [('th_origin_id', '=', self.th_origin_id.id),
             ('th_handover_status', '=', 'handing_over'),
             ('th_selected_handover', '=', False),
             ('th_check_handover', '=', False)])
        if list_profile:
            for rec in list_profile:
                rec.th_handover_list_id = self.id
            domain = [('id', 'in', list_profile.ids)]
            return {
                'name': 'Hồ sơ sinh viên',
                'view_mode': 'tree',
                'res_model': 'th.student.profile',
                'view_id': view_id,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'domain': domain,
                'context': {'create': False, 'profile_id': self.id, 'change_handover_status': True}
            }
        else:
            raise ValidationError(
                "Không có hồ sơ nào phù hợp hoặc các hồ sơ phù hợp đã được chọn trong đợt bàn giao khác!")


    @api.constrains('name')
    def _check_duplicated_name(self):
        for rec in self:
            if self.search_count(
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên đợt hồ sơ tồn %s đã tồn tại." % rec.name)


    def action_open_profile(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_setup_parameters.th_student_profile_view_act')
        profile_list = self.env['th.student.profile'].search(
            [('th_handover_list_id', '=', self.id), ('th_check_handover', '=', True)])
        action['domain'] = [('id', 'in', profile_list.ids)]
        action['context'] = {'create': 0}
        return action

    def action_open_selected_profile(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_setup_parameters.th_student_profile_view_act')
        profile_list = self.env['th.student.profile'].search(
            [('th_handover_list_id', '=', self.id), ('th_selected_handover', '=', True)])
        action['name'] = 'Hồ sơ đã chọn (đang chờ bàn giao)'
        action['domain'] = [('id', 'in', profile_list.ids)]
        action['target'] = 'new'
        action['context'] = {'create': 0, 'cancel_profile': True}
        return action

    @api.depends('th_student_profile_count')
    def _compute_state(self):
        for rec in self:
            if rec.state == 'completed':
                continue
            if rec.th_student_profile_count:
                rec.state = 'waiting'
            else:
                rec.state = 'draft'

    def _compute_th_student_profile_count(self):
        for rec in self:
            rec.th_student_profile_count = self.env['th.student.profile'].search_count([
                ('th_handover_list_id', '=', rec.id),
                ('th_check_handover', '=', True),
            ])
            rec.th_student_selected_profile_count = self.env['th.student.profile'].search_count([
                ('th_handover_list_id', '=', rec.id),
                ('th_selected_handover', '=', True),
            ])

    def action_handover(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise ValidationError("Bạn không có quyền thực hiện hành động này!")

        for rec in self:
            if rec.th_student_selected_profile_count == 0:
                raise ValidationError(
                    'Cần thiết lập danh sách hồ sơ chờ bàn giao, hãy duyệt hồ sơ để chọn ra hồ sơ cần bàn giao!')
            else:
                profile_list = self.env['th.student.profile'].search(
                    [('th_handover_list_id', '=', self.id), ('th_selected_handover', '=', True)])
                profile_list.change_handover_status()
                rec.state = 'waiting'

    def action_draft(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise ValidationError("Bạn không có quyền thực hiện hành động này!")

        for rec in self:
            if rec.state == 'waiting':
                profile_list = self.env['th.student.profile'].search(
                    [('th_handover_list_id', '=', self.id), ('th_selected_handover', '=', True)])
                profile_list.return_handover_status()
                rec.state = 'draft'

    def action_complete(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise ValidationError("Bạn không có quyền thực hiện hành động này!")

        for rec in self:
            if rec.state == 'waiting':
                rec.state = 'completed'

    # Tải mẫu bàn giao hồ sơ
    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_pms/static/xlsx/filemaubangiaohs.xlsx',
            'target': 'new',
        }
