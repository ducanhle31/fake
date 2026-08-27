from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta
import base64
import openpyxl
from io import BytesIO


class ThProfileExistSession(models.Model):
    _name = "th.profile.exist.session"
    _description = "Đợt hồ sơ tồn hàng tháng"

    name = fields.Char(string='Đợt')
    th_student_profile_ids = fields.One2many('th.student.profile', 'th_exist_list_id', string='Hồ sơ')
    th_student_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_student_selected_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_date_from = fields.Date("Từ ngày", default=lambda self: fields.Date.today().replace(day=1))
    th_date_to = fields.Date("Đến ngày", default=lambda self: fields.Date.today().replace(day=1)+relativedelta(months=1, days=-1))
    th_exist_session_list = fields.Binary(string="Danh sách hồ sơ tải lên")
    th_file_name = fields.Char()

    def action_open_selected_exist_profile(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_setup_parameters.th_student_profile_view_act')
        profile_list = self.env['th.student.profile'].search(
            [('th_exist_list_id', '=', self.id), ('th_selected_exist', '=', True)])
        action['name'] = 'Hồ sơ tồn đã chọn '
        action['domain'] = [('id', 'in', profile_list.ids)]
        action['target'] = 'new'
        action['context'] = {'create': 0, 'cancel_exist_profile': True}
        return action

    def action_open_exist_profile(self):
        action = self.env['ir.actions.act_window']._for_xml_id('th_setup_parameters.th_student_profile_view_act')
        profile_list = self.env['th.student.profile'].search(
            [('th_exist_list_id', '=', self.id), ('th_check_exist', '=', True)])
        action['domain'] = [('id', 'in', profile_list.ids)]
        action['context'] = {'create': 0}
        return action

    def _compute_th_student_profile_count(self):
        for rec in self:
            profile_list = self.env['th.student.profile'].search(
                [('th_exist_list_id', '=', self.id), ('th_check_exist', '=', True)])
            profile_selected_list = self.env['th.student.profile'].search(
                [('th_exist_list_id', '=', self.id), ('th_selected_exist', '=', True)])
            rec.th_student_profile_count = len(profile_list.ids)
            if rec.th_student_profile_count != 0 and rec.state != 'completed':
                rec.state = 'waiting'
            rec.th_student_selected_profile_count = len(profile_selected_list.ids)

    def action_take_profile(self):
        view_id = self.env.ref('th_setup_parameters.th_student_profile_view_tree').id

        status = self.env['th.status.category'].search(
            [('name', 'ilike', 'Ngừng chăm sóc'),
             ('th_type','=','crm')])

        leads = self.env['crm.lead'].search(
            [('th_status_group_id', '=', status.id),('th_is_a_duplicate_opportunity', '=', False)])

        list_profile = self.env['th.student.profile'].search(
            [('th_lead_id', 'not in', leads.ids),
             ('th_selected_exist', '=', False),
            '|','&',
                ('th_level_up_date_getfly', '>=', self.th_date_from),
                ('th_level_up_date_getfly', '<=', self.th_date_to),
                '&',
                ('th_l8_aof_date', '>=', self.th_date_from),
                ('th_l8_aof_date', '<=', self.th_date_to)])

        if list_profile:
            for rec in list_profile:
                rec.th_exist_list_id = self.id
            domain = [('id', 'in', list_profile.ids)]
            return {
                'name': 'Hồ sơ sinh viên',
                'view_mode': 'tree',
                'res_model': 'th.student.profile',
                'view_id': view_id,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'domain': domain,
                'context': {'create': False, 'profile_id': self.id, 'change_exist_status': True, 'name_session': self.name},
            }
        else:
            raise ValidationError(
                "Không có hồ sơ nào phù hợp hoặc các hồ sơ phù hợp đã được chọn trong đợt bàn giao khác!")

    @api.constrains('name')
    def _check_duplicated_name(self):
        for rec in self:
            if self.search_count(
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên đợt bàn giao hồ sơ %s đã tồn tại." % rec.name)


    # Duyệt hồ sơ tải lên
    def action_take_upload_profile(self):
        for rec in self:
            if not rec.th_exist_session_list:
                raise ValidationError('Hệ thống không tìm thấy Danh sách hồ sơ tải lên!')

            try:
                file_data = base64.decodebytes(rec.th_exist_session_list)
                workbook = openpyxl.load_workbook(BytesIO(file_data), data_only=True)
                sheet = workbook.active
            except Exception:
                raise ValidationError('File tải lên không đúng định dạng Excel .xlsx!')

            for row in sheet.iter_rows(min_row=2, values_only=True):
                profile_id = row[0]
                if not profile_id:
                    continue

                try:
                    if isinstance(profile_id, str):
                        profile_id = profile_id.strip().replace('.', '').replace(',', '')
                    profile_id = int(profile_id)
                except (TypeError, ValueError):
                    raise ValidationError("ID hồ sơ không hợp lệ: %s" % profile_id)

                profile = self.env['th.student.profile'].browse(profile_id)
                if profile:
                    profile.th_selected_exist = True
                    profile.th_missing_file = rec.name
                    profile.th_exist_list_id = rec.id

# Xóa đợt sẽ xóa hết thông tin trường HS.thu thiếu
    def unlink(self):
        for rec in self:
            rec.th_student_profile_ids.write({'th_selected_exist': False,'th_missing_file': False})
        res = super(ThProfileExistSession, self).unlink()
        return res

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_pms_interfer_crm/static/xlsx/filemauhston.xlsx',
            'target': 'new',
        }
