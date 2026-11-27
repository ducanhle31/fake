from odoo import models, api, fields, _
from odoo.exceptions import ValidationError
import xlrd
import xlwt
import base64
from datetime import datetime, timedelta
import xlsxwriter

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
                             string="Trạng thái", default='draft')
    th_origin_id = fields.Many2one('th.origin', string='Trường')
    th_student_profile_ids = fields.One2many('th.student.profile', 'th_handover_list_id', string='Hồ sơ')
    th_student_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_student_selected_profile_count = fields.Integer(compute='_compute_th_student_profile_count')
    th_handover_list = fields.Binary(string="Danh sách hồ sơ tải lên")
    th_file_name = fields.Char()
    th_date_of_delivery = fields.Date(string="Ngày bàn giao trường")

    def action_take_profile(self):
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

    def action_take_upload_profile(self):
        for rec in self:
            if rec.th_handover_list:
                wb = xlrd.open_workbook(file_contents=base64.decodebytes(rec.th_handover_list))
                sheet = wb.sheet_by_index(0)
                for i in range(1, sheet.nrows):
                    row = sheet.row_values(i)
                    if row[0]:
                        lead_name = str(row[0])
                        profile = self.env['th.student.profile'].search(
                            [('th_origin_id', '=', self.th_origin_id.id),
                             ('th_handover_status', '=', 'handing_over'),
                             ('th_name', '=', lead_name)])
                        if profile:
                            profile.th_handover_list_id = self.id
                            profile.th_selected_handover = True
                        else:
                            raise ValidationError(
                                'Tập tin tải lên có chứa hồ sơ không hợp lệ. Vui lòng kiểm tra lại hồ sơ có Tên cơ hội %s!' % lead_name)
                    elif row[0]:
                        continue
            else:
                raise ValidationError('Hệ thống không tìm thấy Danh sách hồ sơ tải lên!')

    @api.constrains('name')
    def _check_duplicated_name(self):
        for rec in self:
            if self.search_count(
                    [('name', 'in', ['True', rec.name]), ('id', '!=', rec.id)]) > 0:
                raise ValidationError("Tên đợt bàn giao hồ sơ %s đã tồn tại." % rec.name)

    def action_download_template(self):
        return {
            'type': 'ir.actions.act_url',
            'url': '/th_crm/static/xlsx/filemaubangiaohs.xlsx',
            'target': 'new',
        }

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

    def _compute_th_student_profile_count(self):
        for rec in self:
            profile_list = self.env['th.student.profile'].search(
                [('th_handover_list_id', '=', self.id), ('th_check_handover', '=', True)])
            profile_selected_list = self.env['th.student.profile'].search(
                [('th_handover_list_id', '=', self.id), ('th_selected_handover', '=', True)])
            rec.th_student_profile_count = len(profile_list.ids)
            if rec.th_student_profile_count != 0 and rec.state != 'completed':
                rec.state = 'waiting'
            rec.th_student_selected_profile_count = len(profile_selected_list.ids)

    def action_handover(self):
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
        for rec in self:
            if rec.state == 'waiting':
                profile_list = self.env['th.student.profile'].search(
                    [('th_handover_list_id', '=', self.id), ('th_selected_handover', '=', True)])
                profile_list.return_handover_status()
                rec.state = 'draft'

    def action_complete(self):
        for rec in self:
            if rec.state == 'waiting':
                rec.state = 'completed'

    def action_export_profile(self):
        wb = xlwt.Workbook(encoding="UTF-8")
        date_str = str(datetime.today().strftime("%d_%m_%Y"))
        ws = wb.add_sheet(date_str)
        xlwt.add_palette_colour('custom_color', 0x21)
        wb.set_colour_RGB(0x21, 192, 192, 192)
        header_style = xlwt.easyxf(
            'font: bold on, name Times New Roman; '
            'alignment: horz center; '
            'borders: left thin, right thin, top thin, bottom thin; '
            'pattern: pattern solid, fore_colour custom_color;')

        ws.col(0).width = 10 * 100
        ws.col(1).width = 10 * 500
        ws.col(2).width = 10 * 500
        ws.col(3).width = 10 * 1000
        ws.col(4).width = 10 * 1000
        ws.col(5).width = 10 * 1000
        ws.col(6).width = 10 * 1000
        ws.col(7).width = 10 * 1000
        ws.col(8).width = 10 * 1500
        ws.col(9).width = 10 * 1500
        ws.col(10).width = 10 * 1500
        ws.col(11).width = 10 * 1500
        ws.col(12).width = 10 * 1500
        ws.col(13).width = 10 * 1500
        ws.col(14).width = 10 * 1500
        ws.col(15).width = 10 * 1500
        ws.col(16).width = 10 * 1500
        ws.col(17).width = 10 * 1500
        ws.col(18).width = 10 * 1500
        ws.col(19).width = 10 * 1500
        ws.col(20).width = 10 * 1500
        ws.col(21).width = 10 * 1500
        ws.col(22).width = 10 * 1500
        ws.col(23).width = 10 * 1500
        ws.col(24).width = 10 * 1500
        ws.col(25).width = 10 * 1500
        ws.col(26).width = 10 * 1500
        ws.col(27).width = 10 * 1500
        ws.col(28).width = 10 * 1500
        ws.col(29).width = 10 * 1500
        ws.col(30).width = 10 * 1500
        ws.col(31).width = 10 * 1500
        ws.col(32).width = 10 * 1500
        ws.col(33).width = 10 * 1500
        ws.col(34).width = 10 * 1500
        ws.col(35).width = 10 * 1500
        ws.col(36).width = 10 * 1500
        ws.col(37).width = 10 * 1500
        ws.col(38).width = 10 * 1500
        ws.col(39).width = 10 * 1500
        ws.col(40).width = 10 * 1500
        ws.col(41).width = 10 * 1500
        ws.col(42).width = 10 * 1500
        ws.col(43).width = 10 * 1500
        ws.col(44).width = 10 * 1500
        ws.col(45).width = 10 * 1500
        ws.col(46).width = 10 * 1500
        ws.col(47).width = 10 * 1500
        ws.col(48).width = 10 * 1500
        ws.col(49).width = 10 * 1500
        ws.col(50).width = 10 * 1500
        ws.col(51).width = 10 * 1500
        ws.col(52).width = 10 * 1500
        ws.col(53).width = 10 * 1500
        ws.col(54).width = 10 * 1500
        ws.col(55).width = 10 * 1500
        ws.col(56).width = 10 * 1500
        ws.col(57).width = 10 * 1500
        ws.col(58).width = 10 * 1500
        ws.col(59).width = 10 * 1500
        ws.col(60).width = 10 * 1500
        ws.col(61).width = 10 * 1500
        ws.col(62).width = 10 * 1500
        ws.col(63).width = 10 * 1500
        ws.col(64).width = 10 * 1500
        ws.col(65).width = 10 * 1500
        ws.col(66).width = 10 * 1500
        ws.col(67).width = 10 * 1500
        ws.col(68).width = 10 * 1500
        ws.col(69).width = 10 * 1500
        ws.col(70).width = 10 * 1500
        ws.col(71).width = 10 * 1500
        ws.col(72).width = 10 * 1500
        ws.col(73).width = 10 * 1500
        ws.col(74).width = 10 * 1500
        ws.col(75).width = 10 * 1500
        ws.col(76).width = 10 * 1500
        ws.col(77).width = 10 * 1500
        ws.col(78).width = 10 * 1500
        ws.col(79).width = 10 * 1500
        ws.col(80).width = 10 * 1500
        ws.col(81).width = 10 * 1500
        ws.col(82).width = 10 * 1500
        ws.col(83).width = 10 * 1500
        ws.col(84).width = 10 * 1500
        ws.col(85).width = 10 * 1500
        ws.col(86).width = 10 * 1500
        ws.col(87).width = 10 * 1500
        ws.col(88).width = 10 * 1500
        ws.col(89).width = 10 * 1500
        ws.col(90).width = 10 * 1500
        ws.col(91).width = 10 * 1500
        ws.col(92).width = 10 * 1500
        ws.col(93).width = 10 * 1500

        ws.write(0, 0, u'STT', header_style)
        ws.write(0, 1, u'Mã KH', header_style)
        ws.write(0, 2, u'Mã cơ hội', header_style)
        ws.write(0, 3, u'Họ và tên', header_style)
        ws.write(0, 4, u'Ngày sinh', header_style)
        ws.write(0, 5, u'Nơi sinh', header_style)
        ws.write(0, 6, u'Ngày thí sinh nộp HS', header_style)
        ws.write(0, 7, u'Giới tính', header_style)
        ws.write(0, 8, u'Dân tộc', header_style)
        ws.write(0, 9, u'Tôn giáo', header_style)
        ws.write(0, 10, u'Quốc tịch', header_style)
        ws.write(0, 11, u'SĐT', header_style)
        ws.write(0, 12, u'Email', header_style)
        ws.write(0, 13, u'Số CCCD', header_style)
        ws.write(0, 14, u'Ngày cấp CCCD', header_style)
        ws.write(0, 15, u'Ngành đăng ký học', header_style)
        ws.write(0, 16, u'Trình độ đào tạo', header_style)
        ws.write(0, 17, u'Hệ đào tạo', header_style)
        ws.write(0, 18, u'Số hiệu bằng THPT', header_style)
        ws.write(0, 19, u'Số vào sổ THPT', header_style)
        ws.write(0, 20, u'Ngày tháng năm tốt nghiệp THPT', header_style)
        ws.write(0, 21, u'Tổ hợp xét tuyển', header_style)
        ws.write(0, 22, u'Điểm môn 1 lớp 12', header_style)
        ws.write(0, 23, u'Điểm môn 2 lớp 12', header_style)
        ws.write(0, 24, u'Điểm môn 3 lớp 12', header_style)
        ws.write(0, 25, u'Điểm TBC TL/Học tập (Tháng 4)', header_style)
        ws.write(0, 26, u'Điểm TBC TL/Học tập (Tháng 10)', header_style)
        ws.write(0, 27, u'Hạng tốt nghiệp', header_style)
        ws.write(0, 28, u'Học lực lớp 12', header_style)
        ws.write(0, 29, u'Hạnh kiểm lớp 12', header_style)
        ws.write(0, 30, u'Vỏ/Bìa', header_style)
        ws.write(0, 31, u'Ảnh', header_style)
        ws.write(0, 32, u'Bằng', header_style)
        ws.write(0, 33, u'CN TN', header_style)
        ws.write(0, 34, u'Bảng điểm', header_style)
        ws.write(0, 35, u'Học bạ', header_style)
        ws.write(0, 36, u'Phiếu ĐKDT', header_style)
        ws.write(0, 37, u'Giấy KS', header_style)
        ws.write(0, 38, u'Số lượng CCCD', header_style)
        ws.write(0, 39, u'SYLL', header_style)
        ws.write(0, 40, u'Phiếu chuyển đổi kết quả học tập', header_style)
        ws.write(0, 41, u'Mã Tỉnh', header_style)
        ws.write(0, 42, u'Mã Quận/Huyện', header_style)
        ws.write(0, 43, u'Trường THPT', header_style)
        ws.write(0, 44, u'Mã trường ĐH, CĐ', header_style)
        ws.write(0, 45, u'Nơi cấp bằng tốt nghiệp', header_style)
        ws.write(0, 46, u'Ngành đã tốt nghiệp', header_style)
        ws.write(0, 47, u'Số hiệu bằng tốt nghiệp', header_style)
        ws.write(0, 48, u'Số vào sổ', header_style)
        ws.write(0, 49, u'Năm tốt nghiệp', header_style)
        ws.write(0, 50, u'Nghề nghiệp', header_style)
        ws.write(0, 51, u'Đơn vị công tác', header_style)
        ws.write(0, 52, u'Hộ khẩu thường trú', header_style)
        ws.write(0, 53, u'Tỉnh/Thành phố', header_style)
        ws.write(0, 54, u'Quận/Huyện', header_style)
        ws.write(0, 55, u'Xã/Phường', header_style)
        ws.write(0, 56, u'Thôn/Xóm/Khu dân cư/Tổ dân phố', header_style)
        ws.write(0, 57, u'Địa chỉ liên hệ', header_style)
        ws.write(0, 58, u'Tỉnh/Thành phố', header_style)
        ws.write(0, 59, u'Quận/Huyện', header_style)
        ws.write(0, 60, u'Xã/Phường', header_style)
        ws.write(0, 61, u'Thôn/Xóm/Khu dân cư/Tổ dân phố', header_style)
        ws.write(0, 62, u'Họ tên cha', header_style)
        ws.write(0, 63, u'Nghề nghiệp cha', header_style)
        ws.write(0, 64, u'Năm sinh cha', header_style)
        ws.write(0, 65, u'Họ tên mẹ', header_style)
        ws.write(0, 66, u'Nghề nghiệp mẹ', header_style)
        ws.write(0, 67, u'Năm sinh mẹ', header_style)
        ws.write(0, 68, u'Họ tên người giám hộ', header_style)
        ws.write(0, 69, u'Nghề nghiệp người giám hộ', header_style)
        ws.write(0, 70, u'Năm sinh người giám hộ', header_style)
        ws.write(0, 71, u'Khác', header_style)
        ws.write(0, 72, u'Mô tả', header_style)
        ws.write(0, 73, u'Người phụ trách', header_style)
        ws.write(0, 74, u'Mối quan hệ', header_style)
        ws.write(0, 75, u'Ngày thanh toán', header_style)
        ws.write(0, 76, u'Kênh thông tin', header_style)
        ws.write(0, 77, u'Nguồn khách hàng', header_style)
        ws.write(0, 78, u'Tên nguồn', header_style)
        ws.write(0, 79, u'Liên hệ lần cuối', header_style)
        ws.write(0, 80, u'Tình trạng hồ sơ', header_style)
        ws.write(0, 81, u'Tình trạng gọi hồ sơ', header_style)
        ws.write(0, 82, u'Ngày bàn giao trường', header_style)
        ws.write(0, 83, u'Tình trạng bàn giao', header_style)
        ws.write(0, 84, u'Vùng tuyển sinh', header_style)
        ws.write(0, 85, u'Trạm tuyển sinh', header_style)
        ws.write(0, 86, u'Lý do', header_style)
        ws.write(0, 87, u'Ngày bàn giao sang NEU', header_style)
        ws.write(0, 88, u'Ngày nhập hồ sơ xét tuyển', header_style)
        ws.write(0, 89, u'Quyết định trúng tuyển', header_style)
        ws.write(0, 90, u'Đợt xét tuyển', header_style)
        ws.write(0, 91, u'Đợt nhập học', header_style)
        ws.write(0, 92, u'Trạng thái chi tiết', header_style)
        ws.write(0, 93, u'Ngày dự kiến lên L8', header_style)

        style = xlwt.easyxf(
            'font: name Times New Roman; '
            'alignment: horz center; '
            'borders: left thin, right thin, top thin, bottom thin; '
            'protection: cell_locked false;')
        style.num_format_str = '#,##0'
        index = 1
        for rec in self.env['th.student.profile'].search(
                [('th_handover_list_id', '=', self.id), ('th_check_handover', '=', True)]):
            if rec:
                date_of_receipt = ''
                th_expected_l8_date = ''
                if rec.th_date_of_receipt:
                    date_of_receipt = rec.th_date_of_receipt.strftime('%d-%m-%Y')
                date_of_birth = ''
                if rec.th_lead_id:
                    th_expected_l8_date = rec.th_lead_id.th_level_up_date_getfly.strftime('%d-%m-%Y') if rec.th_lead_id.th_level_up_date_getfly else ''
                if rec.th_birthday:
                    date_of_birth = rec.th_birthday.strftime('%d-%m-%Y')
                date_identification = ''
                if rec.th_date_iden:
                    date_identification = rec.th_date_iden.strftime('%d-%m-%Y')
                settlement_date = ''
                if rec.th_lead_id.th_settlement_date:
                    settlement_date = rec.th_lead_id.th_settlement_date.strftime('%d-%m-%Y')
                last_check = ''
                if rec.th_last_check:
                    last_check = rec.th_last_check.strftime('%d-%m-%Y')
                date_of_delivery = ''
                if rec.th_date_of_delivery:
                    date_of_delivery = rec.th_date_of_delivery.strftime('%d-%m-%Y')
                ws.write(index, 0, index, style)
                ws.write(index, 1, rec.th_lead_id.th_customer_code or '', style)
                ws.write(index, 2, rec.th_lead_id.name_id_sequence or '', style)
                ws.write(index, 3, rec.th_partner_id.name or '', style)
                ws.write(index, 4, date_of_birth, style)
                ws.write(index, 5, rec.th_place_of_birth_id.name or '', style)
                ws.write(index, 6, date_of_receipt, style)
                ws.write(index, 7, rec.get_selection_label(rec.th_gender) or '', style)
                ws.write(index, 8, rec.th_ethnicity_id.name or '', style)
                ws.write(index, 9, rec.th_religion_id.name or '', style)
                ws.write(index, 10, rec.th_country_id.name or '', style)
                ws.write(index, 11, rec.th_partner_id.phone or '', style)
                ws.write(index, 12, rec.th_partner_id.email or '', style)
                ws.write(index, 13, rec.th_citizen_identification or '', style)
                ws.write(index, 14, date_identification, style)
                ws.write(index, 15, rec.th_lead_id.th_major_id.name or '', style)
                ws.write(index, 16, rec.th_lead_id.th_graduation_system_id.name or '', style)
                ws.write(index, 17, rec.th_lead_id.th_training_system_id.name or '', style)
                ws.write(index, 18, rec.th_high_school_diploma_number or '', style)
                ws.write(index, 19, rec.th_high_school_ref_number or '', style)
                ws.write(index, 20, rec.th_high_school_graduation_date or '', style)
                ws.write(index, 21, rec.th_combination_sub_id.name or '', style)
                ws.write(index, 22, str(rec.th_subject_score_1) or '', style)
                ws.write(index, 23, str(rec.th_subject_score_2) or '', style)
                ws.write(index, 24, str(rec.th_subject_score_3) or '', style)
                ws.write(index, 25, str(rec.th_medium_score_in4) or '', style)
                ws.write(index, 26, str(rec.th_medium_score_in10) or '', style)
                ws.write(index, 27, rec.th_graduation_rank or '', style)
                ws.write(index, 28, rec.th_12_performance or '', style)
                ws.write(index, 29, rec.th_12_conduct or '', style)
                ws.write(index, 30, rec.th_cover_profile or '', style)
                ws.write(index, 31, rec.th_profile_image or '', style)
                ws.write(index, 32, rec.th_profile_degree or '', style)
                ws.write(index, 33, rec.th_profile_graduate or '', style)
                ws.write(index, 34, rec.th_profile_transcript or '', style)
                ws.write(index, 35, rec.th_school_profile or '', style)
                ws.write(index, 36, rec.th_pdk or '', style)
                ws.write(index, 37, rec.th_birth_certificate or '', style)
                ws.write(index, 38, rec.th_citizen_identification_submitted or '', style)
                ws.write(index, 39, rec.th_curriculum_vitae or '', style)
                ws.write(index, 40, rec.th_score_transfer or '', style)
                ws.write(index, 41, rec.th_state_id.code or '', style)
                ws.write(index, 42, rec.th_district_id.th_ref or '', style)
                ws.write(index, 43, rec.th_high_school or '', style)
                ws.write(index, 44, '', style)
                ws.write(index, 45, rec.th_awarding_diplomas or '', style)
                ws.write(index, 46, rec.th_major_studied or '', style)
                ws.write(index, 47, rec.th_certificate_number or '', style)
                ws.write(index, 48, rec.th_reference_number or '', style)
                ws.write(index, 49, rec.th_graduation_year or '', style)
                ws.write(index, 50, rec.th_job or '', style)
                ws.write(index, 51, rec.th_unit_for_work or '', style)
                ws.write(index, 52,
                         (rec.th_street_permanent or '') + ' ' +
                         (rec.th_residential_permanent or '') + ' ' +
                         (rec.th_ward_permanent_id.name or '') + ' ' +
                         (rec.th_district_permanent_id.name or '') + ' ' +
                         (rec.th_state_permanent_id.name or '') + ' ' +
                         (rec.th_country_permanent_id.name or ''),
                         style)
                ws.write(index, 53, rec.th_state_permanent_id.name or '', style)
                ws.write(index, 54, rec.th_district_permanent_id.name or '', style)
                ws.write(index, 55, rec.th_ward_permanent_id.name or '', style)
                ws.write(index, 56, rec.th_residential_permanent or '', style)
                ws.write(index, 57,
                         (rec.th_street or '') + ' ' +
                         (rec.th_residential or '') + ' ' +
                         (rec.th_ward_id.name or '') + ' ' +
                         (rec.th_district_id.name or '') + ' ' +
                         (rec.th_state_id.name or '') + ' ' +
                         (rec.th_country_id.name or ''),
                         style)
                ws.write(index, 58, rec.th_state_id.name or '', style)
                ws.write(index, 59, rec.th_district_id.name or '', style)
                ws.write(index, 60, rec.th_ward_id.name or '', style)
                ws.write(index, 61, rec.th_residential or '', style)
                ws.write(index, 62, rec.th_father_name or '', style)
                ws.write(index, 63, rec.th_father_job or '', style)
                ws.write(index, 64, rec.th_father_birther or '', style)
                ws.write(index, 65, rec.th_mother_name or '', style)
                ws.write(index, 66, rec.th_mother_job or '', style)
                ws.write(index, 67, rec.th_mother_birther or '', style)
                ws.write(index, 68, '', style)
                ws.write(index, 69, '', style)
                ws.write(index, 70, '', style)
                ws.write(index, 71, rec.th_other or '', style)
                ws.write(index, 72, rec.th_lead_id.th_description or '', style)
                ws.write(index, 73, rec.th_lead_id.user_id.name or '', style)
                ws.write(index, 74, rec.th_lead_id.stage_id.name or '', style)
                ws.write(index, 75, settlement_date or '', style)
                ws.write(index, 76, rec.th_lead_id.th_channel_id.name or '', style)
                ws.write(index, 77, rec.th_lead_id.th_source_group_id.name or '', style)
                ws.write(index, 78, rec.th_lead_id.th_source_name or '', style)
                ws.write(index, 79, last_check or '', style)
                ws.write(index, 80, rec.get_selection_label(rec.th_profile_status) or '', style)
                ws.write(index, 81, rec.th_calling_status_id.name or '', style)
                ws.write(index, 82, date_of_delivery or '', style)
                ws.write(index, 83, rec.get_selection_label(rec.th_handover_status) or '', style)
                ws.write(index, 84, rec.th_lead_id.th_admissions_region_id.name or '', style)
                ws.write(index, 85, rec.th_lead_id.th_admissions_station_id.name or '', style)
                ws.write(index, 86, rec.th_reason or '', style)
                ws.write(index, 87, '', style)
                ws.write(index, 88, '', style)
                ws.write(index, 89, '', style)
                ws.write(index, 90, '', style)
                ws.write(index, 91, '', style)
                ws.write(index, 92, rec.th_lead_id.th_status_detail_id.name or '', style)
                ws.write(index, 93, th_expected_l8_date or '', style)
                index += 1

        stream = stringIOModule.BytesIO()
        wb.save(stream)
        xls = stream.getvalue()
        vals = {
            'name': 'BÀN GIAO HỒ SƠ ĐỢT ' + self.name + '.xls',
            'datas': base64.b64encode(xls),
            'type': 'binary',
            'res_model': 'th.profile.handover.session',
            'res_id': self.id,
        }
        file_xls = self.env['ir.attachment'].create(vals)
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/' + str(file_xls.id) + '?download=true',
            'target': 'new',
        }

    def action_export_admission_list(self):
        self.ensure_one()

        # Tạo workbook và worksheet trong bộ nhớ
        stream = stringIOModule.BytesIO()
        workbook = xlsxwriter.Workbook(stream, {'in_memory': True})
        sheet_name = datetime.today().strftime("%d_%m_%Y")
        worksheet = workbook.add_worksheet(sheet_name)

        # Định nghĩa màu và style
        header_format = workbook.add_format({
            'bold': True,
            'font_name': 'Times New Roman',
            'font_size': 13,
            'align': 'center',
            'valign': 'vcenter',
            'border': 1,
            'bg_color': '#C0C0C0',  # xám nhạt
        })
        cell_format = workbook.add_format({
            'font_name': 'Times New Roman',
            'font_size': 13,
            'border': 1
        })

        # Thiết lập độ rộng cột
        worksheet.set_column(0, 0, 10)
        worksheet.set_column(1, 1, 25)
        worksheet.set_column(2, 3, 15)
        worksheet.set_column(4, 6, 25)

        # Header
        headers = ['Mã cơ hội', 'Họ và tên', 'Ngày sinh', 'Giới tính', 'Hệ tốt nghiệp', 'Ngành đăng ký', 'Nơi sinh']
        for col, h in enumerate(headers):
            worksheet.write(0, col, h, header_format)

        # Dữ liệu
        student_profiles = self.env['th.student.profile'].search([
            ('th_handover_list_id', '=', self.id),
            ('th_check_handover', '=', True)
        ])

        row = 1
        for rec in student_profiles:
            date_of_birth = ''
            if rec.th_birthday:
                date_of_birth = rec.th_birthday.strftime('%d-%m-%Y')

            worksheet.write(row, 0, rec.th_lead_id.name_id_sequence or '', cell_format)
            worksheet.write(row, 1, rec.th_partner_id.name or '', cell_format)
            worksheet.write(row, 2, date_of_birth, cell_format)
            worksheet.write(row, 3, rec.get_selection_label(rec.th_gender) or '', cell_format)
            worksheet.write(row, 4, rec.th_graduation_system_id.name or '', cell_format)
            worksheet.write(row, 5, rec.th_major_id.name or '', cell_format)
            worksheet.write(row, 6, rec.th_place_of_birth_id.name or '', cell_format)
            row += 1

        workbook.close()
        xlsx_data = stream.getvalue()

        # Tạo attachment
        attachment = self.env['ir.attachment'].create({
            'name': f'DANH SÁCH XÉT TUYỂN ĐỢT {self.name}.xlsx',
            'datas': base64.b64encode(xlsx_data),
            'type': 'binary',
            'res_model': 'th.profile.handover.session',
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }
