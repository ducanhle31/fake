from odoo import fields, models, api, _
import json
from odoo.exceptions import ValidationError
import xmlrpc.client
from datetime import datetime, timedelta


class CrmLead(models.Model):
    _inherit = "crm.lead"

    th_selection_dup_result = fields.Selection(selection=[('keep', 'Trùng-Giữ'), ('change', 'Trùng-Chuyển')], string="Kết quả", default=False, tracking=True)
    th_dup_state = fields.Selection(string='Trạng thái', selection=[('processing', 'Đang xử lý'), ('processed', 'Đã xử lý')], default=False, tracking=True)
    th_delivery_date = fields.Date(string="Ngày bàn giao", copy=False, tracking=True)
    th_self_lead = fields.Boolean(string="Cơ hội tự chốt")
    th_partner_domain = fields.Char(default="[]")
    th_domain_dividing = fields.Char(default=[], compute="_compute_th_domain_dividing")
    th_domain_own = fields.Char(default="[]", compute="_compute_th_domain_own")
    readonly_domain = fields.Char(compute="_compute_readonly_domain")
    th_check_admin = fields.Boolean(compute="_compute_th_check_admin")
    th_dup_need_admin = fields.Boolean()


    # @api.depends('stage_id')
    # def _compute_th_domain_own(self):
    #     for rec in self:
    #         domain = []
    #         th_ownership_id = self.env['th.ownership.unit'].search([]).filtered(lambda l: self.env.uid in l.th_user_partner_b2b_ids.ids)
    #         if th_ownership_id:
    #             domain.append(('id', 'in', th_ownership_id.ids))
    #         else:
    #             domain.append(('id', 'in', []))
    #         rec.th_domain_own = json.dumps(domain)

    def _compute_readonly_domain(self):
        readonly_b2b_enabled = (
            self.env['ir.config_parameter'].sudo().get_param(
                'th_readonly_lock_crm_b2b', default='False'
            ) == 'True'
        )
        for rec in self:
            if not self._context.get('view_b2b', False):
                rec.readonly_domain = json.dumps(
                    ['|', ('th_is_a_duplicate_opportunity', '=', True), ('th_is_close_lead', '=', True)])
            else:
                if readonly_b2b_enabled:
                    rec.readonly_domain = json.dumps([])
                else:
                    rec.readonly_domain = json.dumps(
                        ['|', ('th_is_a_duplicate_opportunity', '=', True), ('state', '=', 'transfer')])

    @api.depends("th_origin_id", 'stage_id')
    def _compute_th_domain_dividing(self):
        for rec in self:
            domain = []
            th_dividing_ids = self.env['th.dividing.ring'].search([('th_origin_id', '=', rec.th_origin_id.id), ('th_is_partner_dividing', '=', True)]).ids
            if th_dividing_ids:
                domain.append(('id', 'in', th_dividing_ids))
            else:
                domain.append(('id', 'in', []))
            rec.th_domain_dividing = json.dumps(domain)

    # mở popup khiếu nại b2b
    def th_send_noti_duplicate_lead_b2b(self):
        self.ensure_one()
        duplicate = self.env['th.duplicate.lead.notify.wr.b2b'].search([('new_lead_id', '=', self.id)], order='id desc', limit=1)
        if self.th_dup_need_admin:
            raise ValidationError("Cơ hội đang cần admin xử lý, không được phép gửi khiếu nại!")
        if not duplicate:
            return {
                'name': 'Khiếu nại',
                'view_mode': 'form',
                'res_model': "th.duplicate.lead.notify.wr.b2b",
                'type': 'ir.actions.act_window',
                'views': [(self.env.ref('th_crm_b2b.th_duplicate_lead_notify_view_form_b2b').id, 'form')],
                'target': 'new',
                'context': {'default_new_lead_id': self.id}
            }
        else:
            return {
                'name': 'Khiếu nại',
                'view_mode': 'form',
                'res_model': "th.duplicate.lead.notify.wr.b2b",
                'type': 'ir.actions.act_window',
                'views': [(self.env.ref('th_crm_b2b.th_duplicate_lead_notify_view_form_b2b').id, 'form')],
                'target': 'new',
                'res_id': duplicate.id,
                'context': {'default_new_lead_id': self.id, 'send':True}
            }

    def th_accept_team(self):
        for rec in self:
            rec.th_dividing_ring_id = rec.th_dividing_ring_id
            rec.user_id = rec.th_dividing_ring_id.action_assign_leads_dividing_ring()
            rec.state = 'transfer'
            rec.th_delivery_date = fields.Datetime.now()

    def th_action_hand_over(self):
        return {
            'name': 'Chọn đội nhóm',
            'view_mode': 'form',
            'res_model': "crm.lead",
            'type': 'ir.actions.act_window',
            'views': [(self.env.ref('th_crm_b2b.th_crm_popup_view_form').id, 'form')],
            'target': 'new',
            'context': {'default_new_lead_id': self.id},
            'res_id': self.id
        }

    def write(self, values):
        for rec in self:
            if self.env.user.id in rec.th_ownership_id.th_user_partner_b2b_ids.ids and rec.state =='transfer':
                values.pop('th_last_check', None)
        result = super(CrmLead, self).write(values)
        return result

    @api.depends('user_id')
    def _compute_th_check_admin(self):
        for rec in self:
            rec.th_check_admin = self.env.user.has_group('th_crm.th_group_admin_crm')

    # def action_open_profile_b2b(self):
    #     self.ensure_one()
    #     return {
    #         'name': 'Hồ sơ',
    #         'view_mode': 'form',
    #         'res_model': 'th.student.profile',
    #         'type': 'ir.actions.act_window',
    #         'target': 'new',
    #         'context': {'default_th_lead_id': self.id, 'no_create': False, 'edit': False},
    #         'res_id': self.th_student_profile_id.id,
    #         'domain': [('id', '=', self.th_student_profile_id.id)],
    #     }
