import logging

from markupsafe import Markup
import json

from odoo.addons.queue_job.delay import group, chain
from odoo import fields, models, api, _
from odoo.tools.safe_eval import safe_eval
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)

# _logger = logging.getLogger(__name__)

MAP_FIELDS_CCS_LEAD = {
    'th_partner_id': 'partner_id',
    'th_ward_id': 'th_ward_id',
    'th_district_id': 'th_district_id',
    'th_state_id': 'state_id',
    'th_country_id': 'country_id',
    'th_ward_permanent_id': 'th_ward_permanent_id',
    'th_district_permanent_id': 'th_district_permanent_id',
    'th_state_permanent_id': 'th_state_id',
    'th_country_permanent_id': 'th_country_id',
    'th_place_of_birth_id': 'th_place_of_birth_id',
    'th_ethnicity_id': 'th_ethnicity_id',
    'th_religion_id': 'th_religion_id',
    'th_origin_id': 'th_origin_id',
    'th_admissions_station_id': 'th_admissions_station_id',
    'th_admissions_region_id': 'th_admissions_region_id',
    'th_channel_id': 'th_channel_id',
    'th_source_group_id': 'th_source_group_id',
    'th_title_id': 'title',
}

MAP_FIELDS_CCS_LEAD_STR = {
    'th_street_permanent': 'th_street',
    'th_email': 'email_from',
    'th_phone': 'phone',
    'th_phone2': 'th_phone2',
    'th_street': 'street',
    'th_function': 'function',
    'th_gender': 'th_gender',
    'th_birthday': 'th_birthday',
}


class LeadReuse(models.TransientModel):
    _name = "crm.lead.reuse"
    _description = "Tái sử dụng lead"

    def _get_th_user_ccs(self):
        if self.env.user.has_group('th_crm.th_group_leader_crm'):
            id_users = self.env['crm.team'].search(
                [('th_leader_ids', 'in', self.env.user.id)]).mapped('member_ids').ids
            id_users.append(self.env.user.id)
            return "[('id', 'in', %s)]" % id_users
        elif self._context.get('action_assign'):
            id_users = self.env['crm.team'].search([('user_id', '=', self.env.user.id)]).mapped(
                'member_ids').ids
            id_users.append(self.env.user.id)
            return "[('id', 'in', %s)]" % id_users
        else:
            return "[('id', 'in', %s)]" % self.env['crm.team'].search([('use_opportunities', '=', True)]).mapped(
                'member_ids').ids

    def _get_domain_th_team_ids(self):
        if self._context.get('is_crm'):
            return "[('id', 'in', %s)]" % self.env['crm.team'].search([('use_opportunities', '=', True)]).ids
        else:
            return "[('id', 'in', %s)]" % self.env['crm.team'].search([('th_is_ccs', '=', True)]).ids

    def _th_module_crm(self):
        crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
        return [('th_module_ids', 'in', crm_origin_ids.ids)]

    def _th_get_proposal_reuse_context(self):
        return self._context.get('proposal_reuse_menu') and self._context.get('th_is_partner_proposal')

    name = fields.Char(string="Tên nguồn tái sử dụng")
    th_divide_by = fields.Selection(selection=[('automatic', 'Tự động'), ('handmade', 'Thủ công')], string="Cách chia",
                                    default='automatic')
    th_team_user = fields.Selection(selection=[('team', 'Đội nhóm'), ('individual', 'Cá nhân')], string="Chia cho",
                                    default='team')
    # đang dùng th_select_type
    th_select_type = fields.Selection(selection=[('none', 'Không'),('user', 'Cá nhân'), ('ring', 'Vòng chia')], string="Chia theo",
                                    default='none')
    th_team_ids = fields.Many2many(comodel_name="crm.team", string="Đội", domain=_get_domain_th_team_ids)
    th_user_ids = fields.Many2many(comodel_name="res.users", string="Người phụ trách", domain=_get_th_user_ccs)
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường", domain=_th_module_crm)
    th_source_code_css = fields.Char(string="Mã nguồn CSKH")
    th_domain = fields.Char(string="Điều kiện")
    th_storage = fields.Boolean()
    th_create_reuse = fields.Boolean()
    th_create_from_ccs = fields.Boolean()
    th_invisible_university = fields.Boolean()
    th_dividing_ring_domain = fields.Char(compute="_compute_th_dividing_ring_domain")
    th_status_group_domain = fields.Char(compute="_compute_th_status_group_domain")
    th_dividing_ring_id = fields.Many2one(comodel_name='th.dividing.ring', string='Vòng chia')
    th_stage_id = fields.Many2one(comodel_name='crm.stage', string='Mối quan hệ',domain="[('th_type', '=', 'crm'),('th_auto', '=', False)]")
    th_status_group_id = fields.Many2one(comodel_name="th.status.category", string="Nhóm tình trạng",
                                          copy=False, domain="th_status_group_domain")
    th_status_detail_id = fields.Many2one(comodel_name="th.status.detail",
                                          domain="[('th_status_category_id', '=?', th_status_group_id),('th_type', '=', 'crm')]",
                                          string="Trạng thái chi tiết", copy=False)
    th_check_waiting_lead_qty = fields.Integer("Số lượng đang trong hàng đợi",compute='_compute_th_qty_waiting_lead')
    th_is_partner_proposal = fields.Boolean(string="Tái kho từ đối tác đề xuất", default=False, copy=False)
    th_proposal_reuse_context = fields.Boolean(compute='_compute_th_proposal_reuse_context', store=False)
    th_care_type = fields.Selection(
        selection=[('partner', 'Đối tác tự chăm'), ('advisor', 'Tư vấn chăm')],
        string="Loại chăm sóc",
        default='advisor',
        help="Chọn loại chăm sóc khi tái kho từ đề xuất của đối tác. "
             "Nếu chọn 'Đối tác tự chăm', cơ hội sẽ không qua vòng chia."
    )
    index = fields.Integer()

    @api.depends('th_is_partner_proposal')
    def _compute_th_proposal_reuse_context(self):
        for rec in self:
            rec.th_proposal_reuse_context = self._context.get('proposal_reuse_menu') and rec.th_is_partner_proposal

    @api.depends('th_origin_id')
    def _compute_th_dividing_ring_domain(self):
        domain = []
        for rec in self:
            if rec.th_origin_id:
                # nếu là chia cơ hội
                if self._context.get('reuse_lead'):
                    th_divide_ring_ids = self.env['th.dividing.ring'].sudo().search([('th_is_crm_lead_dividing', '=', True)])
                # nếu là tái kho lên cơ hội
                elif not self._context.get('reuse_lead'):
                    th_divide_ring_ids = self.env['th.dividing.ring'].sudo().search([('th_is_css_dividing', '=', True)])
                domain.append(('id', 'in', th_divide_ring_ids.ids))
            rec.th_dividing_ring_domain = json.dumps(domain)

    @api.depends('th_stage_id')
    def _compute_th_status_group_domain(self):
        for rec in self:
            domain = [('th_type', '=', 'crm')]
            if rec.th_stage_id:
                domain.append(('th_crm_level_ids', 'in', rec.th_stage_id.id))
            rec.th_status_group_domain = json.dumps(domain)


# check các lead trong hàng đợi job
    @api.depends('th_select_type')
    def _compute_th_qty_waiting_lead(self):
        domain = []
        for rec in self:
            rec.th_check_waiting_lead_qty = 0
            if rec.th_select_type:
                # nếu là chia cơ hội hoặc tái kho lên cskh
                if self._context.get('action_assign') or self._context.get('reuse_ccs'):
                    active_ids = self.env['crm.lead'].browse(self._context.get('active_ids'))
                    rec.th_check_waiting_lead_qty = self.env['crm.lead'].search_count([("th_check_waiting_lead", "=", True),('id','in',active_ids.ids)])
                else:
                    active_ids = self.env['ccs.lead'].browse(self._context.get('active_ids'))
                    rec.th_check_waiting_lead_qty = self.env['ccs.lead'].search_count(
                        [("th_check_waiting_lead", "=", True), ('id', 'in', active_ids.ids)])

    @api.onchange('th_status_group_id')
    def onchange_th_status_group_id(self):
        if self.th_status_detail_id and self.th_status_detail_id.th_status_category_id != self.th_status_group_id:
            self.th_status_detail_id = False

    @api.onchange('th_stage_id')
    def onchange_status_group(self):
        for rec in self:
            if rec.th_status_group_id not in rec.env['th.status.category'].search(
                    [('th_type', '=', 'crm'), ('th_crm_level_ids', '=', rec.th_stage_id.id)]):
                rec.th_status_group_id = False

# chia cơ hội hoặc tái kho từ kho cơ hội lên crm.lead
    def open_lead(self):
        active_ids = self.env['crm.lead'].browse(self._context.get('active_ids'))
        if self.th_select_type == 'ring' and not self.th_dividing_ring_id.th_user_ids.ids:
            raise UserError(
                "Vòng chia này chưa có thành viên. Vui lòng bổ sung thêm thành viên vào vòng chia để thực hiện chức năng này")
        if self._context.get('default_th_storage', False):
            raise ValidationError("Vui lòng không chia cơ hội trong kho!")
        valid_leads = active_ids.filtered(
            lambda d: not d.th_check_waiting_lead and not d.th_check_unlink_record
        )
        if not valid_leads:
            raise UserError(
                "Cơ hội đang trong hàng đợi, vui lòng không thao tác thêm nữa!")
        skipped_count = len(active_ids) - len(valid_leads)
        valid_leads.write({'th_check_waiting_lead': True})
        # chia cơ hội
        if self._context.get('action_assign', False):
            origin = self.th_origin_id if self.th_origin_id else False
            self.index = 0
            lead_crm = []
            for i in range(0, len(valid_leads), 100):
                lead_crm.append(valid_leads[i:i + 100])
            for data in lead_crm:
                group_divide_action = self.sudo().delayable(priority=5).th_divide_lead(data, origin)
                group_done = self.delayable(priority=5).th_finish_divide_lead(data)
                chain(group_divide_action, group_done).delay()
            if skipped_count > 0:
                msg = (
                    f"Đang chia {len(valid_leads)} cơ hội (đã bỏ qua {skipped_count} cơ hội đang trong hàng đợi), "
                    "vui lòng đợi ít phút và không thao tác chia nữa!"
                )
            else:
                msg = ("Cơ hội đang được chia, vui lòng đợi ít phút và không thao tác chia nữa!")
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": "Warning",
                    "message": msg,
                    'sticky': True,
                    "warning": False
                }
            )
# tái kho lên cskh
#         if not self._context.get('action_assign'):
#             lead_crm = []
#             for i in range(0, len(active_ids.ids), 100):
#                 lead_crm.append(active_ids[i:i + 100])
#             for datas in lead_crm:
#                 value_reuse = {'name_reuse': self.name,
#                                'ring_id': self.th_dividing_ring_id.id if self.th_dividing_ring_id else False,
#                                'id_origin': self.th_origin_id.id,
#                                'th_type': self.th_select_type,
#                                'th_source_code_css': self.th_source_code_css,
#                                'user_reuse_id': self.th_user_ids.ids,
#                                'th_status_group_id':self.th_status_group_id,
#                                'th_status_detail_id':self.th_status_detail_id,
#                                }
#                 # self.env['crm.lead'].sudo().with_delay().th_create_ccs_lead(datas,value_reuse)
#                 group_divide_action = (self.env['crm.lead'].sudo().delayable().with_delay().th_create_ccs_lead(datas,value_reuse))
#                 group_done = (self.delayable().th_finish_divide_lead(datas))
#                 chain(group_divide_action, group_done).delay()
#             msg = ("Cơ hội đang được tái sử dụng, vui lòng đợi ít phút rồi f5 và không thao tác nữa!")
#             self.env['bus.bus']._sendone(
#                 self.env.user.partner_id,
#                 "simple_notification",
#                 {
#                     "title": "Warning",
#                     "message": msg,
#                     'sticky': True,
#                     "warning": False
#                 }
#             )

# chia cơ hội crm
    def th_divide_lead(self, data, origin):
        try:
            th_is_partner_proposal = self.th_is_partner_proposal
            th_care_type = self.th_care_type or 'advisor'
            leads = data.filtered(lambda rec: not rec.sudo().th_is_close_lead)
            for rec in leads:
                values = {'th_storage': False}
                values['stage_id'] = self.th_stage_id.id if self.th_stage_id and rec.sudo().stage_id.th_auto == False else rec.sudo().stage_id.id
                if self.th_status_detail_id:
                    values['th_status_detail_id'] = self.th_status_detail_id.id
                if self.th_status_group_id:
                    values['th_status_group_id'] = self.th_status_group_id.id
                # nếu có origin thì nó thành tái kho
                if origin:
                    values['th_origin_id'] = origin.id
                    values['th_last_check'] = fields.Date.today()
                    values['stage_id'] = self.env.ref('th_crm.th_stage_lead1').id
                    values['th_student_profile_archived'] = False
                    # rec.th_student_profile_id.unlink() if rec.th_student_profile_id else False

                # Xử lý tái kho từ đề xuất đối tác
                if th_is_partner_proposal:
                    # Xóa đánh dấu đề xuất tái kho
                    values['th_proposal_reuse'] = False
                    values['th_proposal_state'] = 'approved'
                    # Đặt loại chăm sóc theo lựa chọn
                    values['state'] = 'partner' if th_care_type == 'partner' else 'transfer'

                if th_is_partner_proposal and th_care_type == 'partner':
                    # Đối tác tự chăm: không chia theo vòng, giữ nguyên user hoặc không gán
                    pass
                elif self.th_select_type == 'ring':
                    values['user_id'] = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
                elif self.th_select_type == 'user':
                    th_user_ids = self.th_user_ids.ids
                    values['user_id'] = th_user_ids[self.index]
                    self.index = (self.index + 1) % len(th_user_ids)
                rec.sudo().with_context(divide_caregivers=True).write(values)
        except Exception as e:
            _logger.exception('%s', e)  # Ghi log lỗi
            return {"error": e}

# bỏ đánh dấu hàng đợi trong job
    def th_finish_divide_lead(self, records = None):
        msg = ("Tiến trình đã hoàn thành")
        if records:
            records.sudo().write({'th_check_waiting_lead': False})
            msg = ("Tiến trình đã hoàn thành! %s bản ghi" % len(records))
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            "simple_notification",
            {
                "title": "Hoàn tất",
                "message": msg,
                'sticky': True,
                "type": 'success'
            }
        )

# chia cơ hội cskh
    def divide_lead_ccs(self):
        active_ids = self.env['ccs.lead'].browse(self._context.get('active_ids'))
        self.index = 0
        values = {}
        for rec in active_ids:
            if self.th_select_type == 'ring':
                values['th_user_id'] = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
            elif self.th_select_type == 'user':
                th_user_ids = self.th_user_ids.ids
                values['th_user_id'] = th_user_ids[self.index]
                self.index = (self.index + 1) % len(th_user_ids)
            else:
                return
            rec.sudo().write(values)

# tạo mới cơ hội crm.lead từ ccs.lead
#     def th_create_and_divide_lead(self):
#         if self._context.get('crm_form_id'):
#             ccs_lead_ids = self.env['ccs.lead'].browse(self._context.get('crm_form_id'))
#             self.index = 0
#             for rec in ccs_lead_ids:
#                 if self.th_select_type == 'ring':
#                     new_lead = rec.action_create_crm_lead()
#                     user = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
#                     new_lead.sudo().write({'user_id': user,
#                                            'th_dividing_ring_id': self.th_dividing_ring_id.id})
#                 elif self.th_select_type == 'user':
#                     th_user_ids = self.th_user_ids.ids
#                     new_lead = rec.action_create_crm_lead()
#                     new_lead.sudo().write({'user_id': th_user_ids[self.index]})
#                     self.index = (self.index + 1) % len(th_user_ids)
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'reload',
#             }
#         # tạo từ list view cskh
#         else:
#             lead_crm = []
#             ccs_lead_ids = self.env['ccs.lead'].browse(self._context.get('active_ids'))
#             if self.th_check_waiting_lead_qty > 0:
#                 raise UserError(
#                     "Cơ hội đang trong hàng đợi, vui lòng không thao tác thêm nữa!")
#             ccs_lead_ids.sudo().write({'th_check_waiting_lead': True})
#             for i in range(0, len(ccs_lead_ids.ids), 100):
#                 lead_crm.append(ccs_lead_ids[i:i + 100])
#             for data in lead_crm:
#                 group_divide_action = (self.sudo().delayable().with_delay().th_create_lead(data))
#                 group_done = (self.delayable().th_finish_divide_lead(data))
#                 chain(group_divide_action, group_done).delay()
#             msg = ("Cơ hội đang được tạo mới, vui lòng đợi ít phút và không thao tác nữa!")
#             self.env['bus.bus']._sendone(
#                 self.env.user.partner_id,
#                 "simple_notification",
#                 {
#                     "title": "Warning",
#                     "message": msg,
#                     'sticky': True,
#                     "warning": False
#                 }
#             )

# tạo mới cơ hội
#     def th_create_lead(self, data):
#         try:
#             if self.th_select_type == 'ring':
#                 for rec in data:
#                     new_lead = rec.action_create_crm_lead()
#                     user = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
#                     new_lead.sudo().write({'user_id': user,
#                                            'th_dividing_ring_id': self.th_dividing_ring_id.id})
#             elif self.th_select_type == 'user':
#                 th_user_ids = self.th_user_ids.ids
#                 for rec in data:
#                     new_lead = rec.action_create_crm_lead()
#                     new_lead.sudo().write({'user_id': th_user_ids[self.index]})
#                     self.index = (self.index + 1) % len(th_user_ids)
#         except Exception as e:
#             _logger.info(e)  # Ghi log lỗi
#             return {"error": e}

    @api.onchange('th_user_ids')
    def onchange_domain_th_user_ids(self):
        if self.env.user.has_group('th_crm.th_group_admin_crm'):
            return {'domain': {'th_user_ids': [('groups_id', '=', self.env.ref('th_crm.th_group_user_crm').id)]}}

    @api.onchange('th_origin_id')
    def _onchange_th_origin_id(self):
        self.th_dividing_ring_id = False
