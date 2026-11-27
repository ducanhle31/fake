import logging

import xmlrpc.client

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


# def _get_server_aff(self):
#     server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1, order='id desc')
#     if not server_api:
#         return False, False
#     try:
#         result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
#         return server_api, result_apis
#     except Exception as e:
#         _logger.exception("%s", e)
#         return False, False


class ThDuplicateCheckHistory(models.Model):
    _name = 'th.duplicate.check.history'
    _inherit = ['mail.thread']
    _description = 'Lịch sử kiểm tra trùng'

    th_name_lead_lose = fields.Char(string="Tên cơ hội thua")
    th_ownership_id = fields.Many2one('th.ownership.unit', string="Đơn vị sở hữu", default=lambda self: self.env.user.th_ownership_id.id)
    th_status_group_id = fields.Many2one(comodel_name="th.status.category", string="Nhóm tình trạng")
    th_status_detail_id = fields.Many2one(comodel_name="th.status.detail", string="Trạng thái chi tiết")
    th_stage_id = fields.Many2one("crm.stage",string="Mối quan hệ")
    th_description = fields.Text(string="Mô tả", tracking=True)
    th_major_id = fields.Many2one(comodel_name="th.major", string="Ngành đăng ký")
    th_registration_date = fields.Date(string="Ngày đăng ký", tracking=True, copy=False)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", tracking=True, copy=False)
    th_lead_b2b_id = fields.Integer('ID cơ hội B2B')
    th_lead_samp_id_old = fields.Many2one("crm.lead", 'ID cơ hội SamP thua')
    th_lead_samp_id_new = fields.Many2one("crm.lead", 'ID cơ hội SamP thắng')
    th_graduation_system_id = fields.Many2one(comodel_name="th.graduation.system", string="Hệ tốt nghiệp",)
    th_admissions_station_id = fields.Many2one(comodel_name="th.admissions.station", string="Trạm tuyển sinh")
    th_admissions_region_id = fields.Many2one(comodel_name="th.admissions.region", string="Vùng tuyển sinh")
    th_channel_id = fields.Many2one(comodel_name="th.info.channel", string="Kênh", tracking=True)
    th_dividing_ring_id = fields.Many2one(comodel_name="th.dividing.ring", string="Vòng chia", tracking=True)
    user_id = fields.Many2one(comodel_name="res.users", string="Người phụ trách", tracking=True)
    th_source_name = fields.Char(string="Tên nguồn", tracking=True, copy=False)
    th_source_group_id = fields.Many2one(comodel_name="th.source.group", string="Nhóm nguồn", tracking=True, copy=False)
    th_form_name = fields.Char('Tên form nhúng', copy=False)
    th_uuid_form = fields.Char('Mã form', copy=False)
    th_partner_referred_id = fields.Many2one(comodel_name="res.partner", string="Người giới thiệu", tracking=True, copy=False, index=True)
    th_duplicate_type = fields.Selection(selection=[('manual', 'Thủ công'), ('auto', 'Tự động'), ('need_handle', 'Cần xử lý'), ('no_results', 'Chưa có điều kiện')],
                                         string="Loại xử lý", copy=False, default='auto')
    state = fields.Selection(selection=[('keep', 'Đối tác tự chăm'), ('transfer', 'Tư vấn chăm')], string="Loại chăm sóc", default=False)
    th_self_lead = fields.Boolean(string="Cơ hội tự chốt")

    """
        mô tả
            old là id lead thua
            new là id lead thắng
            lead 1
            Lead 2 vào thua => Lead 1 có lịch sử như sau:
                Lịch sử Lead 2: {id gốc: 1, id mới: 2}
            Lead 2 vào thắng => Lead 1 có lịch sử như sau:
                Lịch sử Lead 2: {id gốc:1, id mới: 1}
    """

    @api.constrains('th_ownership_id')
    def _check_ownership_unit(self):
        for rec in self:
            if not rec.th_ownership_id:
                raise ValidationError(
                    _("Bạn chưa được gán Đơn vị sở hữu, không thể tạo Cơ hội, liên hệ admin.")
                )
    def th_action_merge(self):
        try:
            # sau khi ấn nút chuyển thì old sẽ thắng, new thua
            for rec in self:
                rec.th_lead_samp_id_old.message_ids = False
                # if rec.th_lead_b2b_id:
                #     val = self.th_update_lead_aff(rec, th_link=True)
                # if rec.th_lead_samp_id_old.th_crm_lead_b2b_id:
                #     val = self.th_update_lead_aff(rec)

                # gửi thông báo thắng cho cơ hội trùng được giữ lại
                rec.th_lead_samp_id_old.activity_schedule(
                    'crm_lead.th_crm_icon',
                    summary='Khiếu nại CRM đã xử lý xong',
                    note='Thông báo: Cơ hội %s sau khi phân xử khiếu nại đã được xử thắng' % rec.th_lead_samp_id_old.name,
                    user_id=rec.th_lead_samp_id_old.th_user_complaints.id,
                )
                # gửi thông báo thua cho cơ hội đang chăm
                rec.th_lead_samp_id_new.activity_schedule(
                    'crm_lead.th_crm_icon',
                    summary='Khiếu nại CRM đã xử lý xong',
                    note='Thông báo: Cơ hội %s sau khi phân xử khiếu nại đã bị xử thua' % rec.th_lead_samp_id_new.name,
                    user_id=rec.th_lead_samp_id_new.create_uid.id,
                )
                # gửi thông báo thua cho các lead trùng khiếu nại còn lại
                lead_dup_complaints_remaining = rec.env['th.duplicate.check.history'].search([
                    '|',
                    ('th_lead_samp_id_old', '=', rec.th_lead_samp_id_new.id),
                    ('th_lead_samp_id_new', '=', rec.th_lead_samp_id_new.id),
                    ('th_duplicate_type', '=', 'need_handle'),
                    ('th_lead_samp_id_old', '!=', rec.th_lead_samp_id_old.id)]).mapped('th_lead_samp_id_old')
                if lead_dup_complaints_remaining:
                    for lead in lead_dup_complaints_remaining:
                        lead.activity_schedule(
                            'crm_lead.th_crm_icon',
                            summary='Khiếu nại CRM đã xử lý xong',
                            note='Thông báo: Cơ hội %s sau khi phân xử khiếu nại đã bị xử thua' % lead.name,
                            user_id=lead.th_user_complaints.id,
                        )

                vals_history = {
                    'th_name_lead_lose': rec.th_lead_samp_id_new.name,
                    'th_ownership_id': rec.th_lead_samp_id_new.th_ownership_id.id,
                    'th_status_group_id': rec.th_lead_samp_id_new.th_status_group_id.id,
                    'th_status_detail_id': rec.th_lead_samp_id_new.th_status_detail_id.id,
                    'th_stage_id': rec.th_lead_samp_id_new.stage_id.id,
                    'th_description': rec.th_lead_samp_id_new.th_description,
                    'th_major_id': rec.th_lead_samp_id_new.th_major_id.id,
                    'th_lead_samp_id_old': rec.th_lead_samp_id_new.id,
                    'th_lead_samp_id_new': rec.th_lead_samp_id_old.id,
                    'th_graduation_system_id': rec.th_lead_samp_id_new.th_graduation_system_id.id,
                    'th_admissions_station_id': rec.th_lead_samp_id_new.th_admissions_station_id.id,
                    'th_admissions_region_id': rec.th_lead_samp_id_new.th_admissions_region_id.id,
                    'th_registration_date': rec.th_lead_samp_id_new.th_registration_date,
                    'th_last_check': rec.th_lead_samp_id_new.th_last_check,
                    'th_lead_b2b_id': rec.th_lead_samp_id_new.th_crm_lead_b2b_id,
                    'th_channel_id': rec.th_lead_samp_id_new.th_channel_id.id,
                    'th_source_group_id': rec.th_lead_samp_id_new.th_source_group_id.id,
                    'th_form_name': rec.th_lead_samp_id_new.th_form_name,
                    'th_uuid_form': rec.th_lead_samp_id_new.th_uuid_form,
                    'th_partner_referred_id': rec.th_lead_samp_id_new.th_partner_referred_id.id,
                    'state': rec.th_lead_samp_id_new.state,
                    'th_dividing_ring_id': rec.th_lead_samp_id_new.th_dividing_ring_id.id,
                    'user_id': rec.th_lead_samp_id_new.user_id.id,
                    'th_self_lead': rec.th_lead_samp_id_new.th_self_lead,
                }

                # thêm lịch sử trùng cho lead thua
                new_history = self.create(vals_history)

                vals = {
                    'th_ownership_id': rec.th_ownership_id.id,
                    'th_description': rec.th_description,
                    'th_duplicate_processed_lead': True,
                    'th_registration_date': rec.create_date,
                    'th_last_check': rec.th_last_check,
                    'th_status_group_id': rec.th_status_group_id.id,
                    'th_status_detail_id': rec.th_status_detail_id.id,
                    'stage_id': rec.th_stage_id.id,
                    'th_major_id': rec.th_major_id.id,
                    'th_crm_lead_b2b_id': rec.th_lead_b2b_id,
                    'th_graduation_system_id': rec.th_graduation_system_id.id,
                    'th_admissions_station_id': rec.th_admissions_station_id.id,
                    'th_admissions_region_id': rec.th_admissions_region_id.id,
                    'th_channel_id': rec.th_channel_id.id,
                    'th_source_group_id': rec.th_source_group_id.id,
                    'th_form_name': rec.th_form_name,
                    'th_uuid_form': rec.th_uuid_form,
                    'th_partner_referred_id': rec.th_partner_referred_id.id,
                    'state': rec.state,
                    'th_duplicate_type': 'manual',
                    'th_dividing_ring_id': rec.th_dividing_ring_id.id,
                    'user_id': rec.user_id.id,
                    'th_self_lead': rec.th_self_lead,
                }

                # đổi chỗ 2 lead, th_lead_samp_id_old sẽ thắng, còn th_lead_samp_id_new sẽ thua
                # self.th_lead_samp_id_old.sudo().write(vals)
                rec.th_lead_samp_id_old.sudo().write({
                    'th_duplicate_processed_lead': True,
                    'th_duplicate_type': 'manual',
                    'th_dup_need_admin': False,
                    'th_is_a_duplicate_opportunity': False,
                })
                # rec.th_lead_samp_id_old.th_student_profile_id.write({'active': True})
                # rec.th_lead_samp_id_new.th_student_profile_id.write({'active': False})
                # lognote của cơ hội thua
                # rec.th_lead_samp_id_old.sudo().message_ids = False
                lose_note_ids = rec.th_lead_samp_id_new.sudo().message_ids.sorted(key=lambda n : n.id, reverse=False)
                for note in lose_note_ids:
                    note_new = note.copy()
                    note_new.date = note.sudo().date
                    note_new.sudo().res_id = rec.th_lead_samp_id_old.id
                    track_list = []
                    if note.tracking_value_ids:
                        for tracking in note.tracking_value_ids:
                            new_track_value = tracking.copy()
                            track_list.append(new_track_value.id)
                    note_new.sudo().tracking_value_ids = [(6, 0, track_list)]
                msg1 = _("Phân xử trùng thủ công, cơ hội %s - Thắng, cơ hội %s - Thua" % (rec.th_lead_samp_id_old.name,rec.th_lead_samp_id_new.name))
                # msg2 = _("Phân xử trùng thủ công, cơ hội %s - Thua" % rec.th_lead_samp_id_new.name)
                ccs_lead = self.env['ccs.lead'].search([('th_lead_id', '=', rec.th_lead_samp_id_new.id)], limit=1)
                if ccs_lead:
                    ccs_lead.with_user(self.env.ref('base.user_root')).sudo().message_post(body=msg1)
                rec.th_lead_samp_id_old.sudo().message_post(body=msg1)
                rec.th_lead_samp_id_new.sudo().message_post(body=msg1)
                rec.th_lead_samp_id_new.sudo().write({
                    'th_is_a_duplicate_opportunity': True,
                    'th_storage': False,
                    'th_duplicate_processed_lead': True,
                    'th_duplicate_type': 'manual',
                })
                log_note = _("Đã phân xử thành công")
                self.env['bus.bus']._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Warning",
                        "message": log_note,
                        "warning": False
                    })

                # xoá khiếu nại cần phải xử lý
                self.th_lead_samp_id_new.sudo().write({'th_duplicate_type': 'manual', 'th_crm_lead_b2b_id': False})

                # xoá lịch sử trùng của lead thắng
                rec.unlink()
        except Exception as e:
            raise ValidationError(e)


    # Hàm đẩy kết quả về cho crm-c1
    # def th_update_lead_aff(self, rec, th_link=None):
    #     vals = {}
    #     try:
    #         server_api, result_apis = _get_server_aff(self)
    #         if not server_api:
    #             raise ValidationError('Không tìm thấy server!')
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         # tìm và kết nối crm với crm-c1
    #         lead_aff = False
    #         if th_link:
    #             lead_aff = rec.th_lead_b2b_id
    #             vals['th_dup_state'] = 'processed'
    #             vals['th_selection_dup_result'] = 'keep'
    #             vals['th_is_a_duplicate_opportunity'] = False
    #             vals['th_lead_crm_samp_id'] = rec.th_lead_samp_id_old.id
    #         else:
    #             lead_aff = rec.th_lead_samp_id_old.th_crm_lead_b2b_id
    #             vals['th_dup_state'] = 'processed'
    #             vals['th_selection_dup_result'] = 'change'
    #             vals['th_is_a_duplicate_opportunity'] = True
    #             vals['th_lead_crm_samp_id'] = 0
    #
    #         crm_aff_id = result_apis.execute_kw(db, uid_api, password, 'crm.lead', 'search', [[['id', '=', lead_aff]]])
    #         if not crm_aff_id:
    #             raise ValidationError('không tìm thấy crm_aff_id!')
    #         lead_id = result_apis.execute_kw(db, uid_api, password, 'crm.lead', 'write', [crm_aff_id, vals], {'context': {'th_test_import': True}})
    #     except Exception as e:
    #         _logger.exception("%s", e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(rec.ids),
    #             'th_input_data': str(vals),
    #             'th_function_call': str('th_update_lead_aff'),
    #         })
    #         return False
