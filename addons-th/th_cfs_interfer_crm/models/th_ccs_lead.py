from odoo import api, fields, models, _
import json
from odoo.exceptions import ValidationError, UserError
MAP_FIELDS_PARTNER = {
    'name': 'name',
    'th_email': 'email',
    'th_phone': 'phone',
    'th_phone2': 'th_phone2',
    'th_street': 'street',
    'th_ward_id': 'th_ward_id',
    'th_district_id': 'th_district_id',
    'th_state_id': 'state_id',
    'th_country_id': 'country_id',
    'th_street_permanent': 'th_street',
    'th_ward_permanent_id': 'th_ward_permanent_id',
    'th_district_permanent_id': 'th_district_permanent_id',
    'th_state_permanent_id': 'th_state_id',
    'th_country_permanent_id': 'th_country_id',
    'th_gender': 'th_gender',
    'th_birthday': 'th_birthday',
    'th_place_of_birth_id': 'th_place_of_birth_id',
    'th_ethnicity_id': 'th_ethnicity_id',
    'th_religion_id': 'th_religion_id',
    'th_title_id': 'title',
    'th_function': 'function',
}

MAP_FIELDS_LEAD = {
    'th_admissions_station_id': 'th_admissions_station_id',
    'th_admissions_region_id': 'th_admissions_region_id',
    'th_origin_id': 'th_origin_id',
    'th_channel_id': 'th_channel_id',
    'th_source_group_id': 'th_source_group_id',
    'th_reuse_source': 'th_reuse_source',
}


class ThCcsLead(models.Model):
    _inherit = "ccs.lead"


    th_team_id = fields.Many2one(comodel_name="crm.team", string="Đội CSKH", domain="[('th_is_ccs', '=', True)]", copy=False, tracking=True)
    th_lead_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội")
    th_is_lead_dup = fields.Boolean( string="Cơ hội bị trùng", related="th_lead_id.th_is_a_duplicate_opportunity", store=True)
    th_crm_status_group_id = fields.Many2one(related="th_lead_id.th_status_group_id", string="Tình trạng gọi")
    crm_stage_id = fields.Many2one(related="th_lead_id.stage_id", string="Mối quan hệ")
    crm_user_id = fields.Many2one(related="th_lead_id.user_id", string="Người phụ trách cơ hội")

    th_stage_id = fields.Many2one(comodel_name="crm.stage", string="Mối quan hệ",
                                  domain="[('th_type', '=', 'ccs'),('th_auto', '=', False)]",
                                  index=True, tracking=True, readonly=False, store=True, copy=False,
                                  ondelete='restrict', default=lambda lead: lead.env['crm.stage'].search(
            domain=[('team_id', '=', False), ('fold', '=', False), ('th_type', '=', 'ccs')], order='sequence, id',
            limit=1).id)
    th_is_won = fields.Boolean(string="", related="th_stage_id.is_won", copy=False)

    th_domain_user_id = fields.Char(compute="_compute_th_domain_user")
    th_dividing_ring_id = fields.Many2one(comodel_name='th.dividing.ring', string='Vòng chia')
    th_customer_attitude_id = fields.Many2one(comodel_name="th.customer.attitude", string="Phân loại thái độ khách hàng")
    th_first_university_id = fields.Many2one("th.origin", string="Trường ban đầu")

    def write(self, values):
        if 'th_stage_id' in values and values['th_stage_id'] == self.env.ref('th_crm.th_stage_lead26').id:
            # Nếu chưa có giá trị trong "Ngày lên C2", ghi nhận ngày lên C2
            if not self.th_level_c2_datetime:
                values['th_level_c2_datetime'] = fields.Datetime.now()

        if values.get('th_description'):
            values['th_last_check'] = fields.Date.today()
        if values.get('th_team_id') and not self._context.get('th_test_import', False):
            for rec in self:
                values['th_user_id'] = self.env['crm.team'].browse(values.get('th_team_id')).action_assign_leads(rec)[values.get('th_team_id')]
        res = super(ThCcsLead, self).write(values)
        if values.get('th_dividing_ring_id'):
            self.th_user_id = self.th_dividing_ring_id.action_assign_leads_dividing_ring()
        if values.get('th_origin_id') or values.get('th_partner_id'):
            for rec in self:
                if rec.th_partner_id and rec.th_origin_id and rec.id:
                    exist_lead = self.env['crm.lead'].sudo().search(
                        [('th_origin_id', '=', rec.th_origin_id.id),
                         ('partner_id', '=', rec.th_partner_id.id), ('th_is_a_duplicate_opportunity', '=', False)],
                        limit=1)
                    if exist_lead and rec.th_lead_id != exist_lead and not rec.th_block_css:
                        rec.unlink()
        return res

    @api.onchange('th_user_id')
    def onchange_th_user_id(self):
        if self.th_user_id and self.th_user_id.id in self.env['crm.team'].search([('th_is_ccs', '=', True)]).mapped(
                'member_ids').ids:
            count = self.env['crm.team'].search_count(
                [('th_is_ccs', '=', True), ('member_ids', '=', self.th_user_id.id)])
            if count == 1:
                self.th_team_id = self.env['crm.team'].search(
                    [('th_is_ccs', '=', True), ('member_ids', '=', self.th_user_id.id)])
            elif count > 1:
                if not self.th_team_id:
                    self.th_team_id = self.env['crm.team'].search(
                        [('th_is_ccs', '=', True), ('member_ids', '=', self.th_user_id.id)], limit=1)
                return {'domain': {'team_id': [('id', 'in', self.env['crm.team'].search(
                    [('th_is_ccs', '=', True), ('member_ids', '=', self.th_user_id.id)]).ids)]}}
        elif self.th_user_id and self.th_user_id.id not in self.env['crm.team'].search(
                [('th_is_ccs', '=', True)]).mapped('member_ids').ids:
            self.th_team_id = False

    @api.onchange('th_team_id')
    def _onchange_th_team_id(self):
        if not self.th_user_id.id in self.th_team_id.mapped('member_ids').ids and self.th_user_id:
            self.th_user_id = False

    @api.model_create_multi
    def create(self, vals_list):
        cskh = self.env['th.ownership.unit'].sudo().search([('is_cskh', '=', True)], limit=1)

        for vals in vals_list:
            # Ghi nhận ngày lên C2 nếu cơ hội CSKH lên level C2
            if vals.get('th_stage_id') == self.env.ref('th_crm.th_stage_lead26').id:
                vals['th_level_c2_datetime'] = fields.Datetime.now()

            if not vals.get('th_ownership_id'):
                vals['th_ownership_id'] = cskh.id if cskh else False

            origin = vals.get('th_origin_id')
            partner = vals.get('th_partner_id')

            if origin and partner:
                exist = self.env['crm.lead'].sudo().search([
                    ('th_origin_id', '=', origin),
                    ('partner_id', '=', partner),
                    ('th_is_a_duplicate_opportunity', '=', False),
                ], limit=1)

                if exist:
                    raise UserError(f"Đã tồn tại cơ hội cho KH này: {exist.name}. Không thể tạo trùng.")

        return super().create(vals_list)

    @api.onchange('th_stage_id')
    def onchange_status_detail(self):
        for rec in self:
            if rec.th_status_detail_id not in rec.env['th.status.detail'].search(
                    [('th_crm_level_ids', '=', rec.th_stage_id.id)]):
                rec.th_status_detail_id = False

    @api.depends('th_dividing_ring_id')
    def _compute_th_domain_user(self):
        for rec in self:
            domain = []
            if rec.th_dividing_ring_id:
                team_member_ids = self.env['th.dividing.ring'].search(
                    [('id', '=', rec.th_dividing_ring_id.id)]).th_user_ids.ids
                domain.append(('id', 'in', team_member_ids))
            rec.th_domain_user_id = json.dumps(domain)

    # nút tạo mới cơ hội từ form view
    def action_create_crm_lead_form(self):
        if self.filtered(lambda t: not t.th_stage_id.is_won == True) or self.filtered(lambda t: t.th_opportunity_ready != False):
            stage = self.env['crm.stage'].search([('is_won', '=', True), ('th_type', '=', 'ccs')], limit=1)
            raise ValidationError(_(f"Tồn tại bản ghi không phải mối quan hệ {stage.name} hoặc bản ghi đã tạo cơ hội"))
        check_block_css_lead = self.filtered(lambda x: x.th_block_css != False)
        if check_block_css_lead:
            raise ValidationError("Tồn tại cơ hội chăm sóc bị block, vui lòng xem lại!")
        else:
            view_id = self.env.ref('th_crm.th_lead_reuse_view_form2').id
            context = self.env.context.copy()
            context.update({'default_th_create_from_ccs': True})
            context.update({'is_crm': True})
            # if not self._context.get('active_ids') or self._context.get('active_id'):
            context.update({'crm_form_id': self.id})
            # self.env['crm.lead.reuse'].browse(self._context.get('active_id')).th_create_reuse = True
            return {
                'name': 'Tạo cơ hội và chia',
                'view_mode': 'form',
                'res_model': 'crm.lead.reuse',
                'type': 'ir.actions.act_window',
                'target': 'new',
                'views': [[view_id, 'form']],
                # 'res_id': self._context.get('active_id'),
                'context': context,
            }

    # Tạo mới cơ hội CRM từ C2 CSKH
    def action_create_crm_lead(self):
        new_lead = False
        for rec in self:
            data = rec.copy_data()
            vals_partner = {
                MAP_FIELDS_PARTNER[key]: data[0].get(key)
                for key in MAP_FIELDS_PARTNER.keys()
            }
            vals_lead = {
                MAP_FIELDS_LEAD[key]: data[0].get(key)
                for key in MAP_FIELDS_LEAD.keys()
            }
            vals_partner['th_module_ids'] = [
                [6, 0, [self.env.ref('th_setup_parameters.th_crm_module').id]]
            ]

            partner = self.env['res.partner']
            domain_partner = []

            if not rec.th_partner_id:
                if rec.th_phone:
                    phone = [rec.th_phone]
                    if rec.th_phone2:
                        phone.append(rec.th_phone2)
                    domain_partner.append(('phone', 'in', phone))
                if rec.th_phone2:
                    domain_partner.insert(0, '|')
                    domain_partner.append(('th_phone2', 'in', [rec.th_phone, rec.th_phone2]))
                if rec.th_email:
                    domain_partner.insert(0, '&')
                    domain_partner.append(('email', '=', rec.th_email))

                partner = partner.search(domain_partner, limit=1)
                if not partner:
                    partner = self.env['res.partner'].create(vals_partner)
                else:
                    partner.write({'name': rec.name})
            else:
                partner = rec.th_partner_id

            vals_lead.update({
                'partner_id': partner.id,
                'name': 'MỚI',
                'team_id': rec.th_team_id.id,
                'th_dividing_ring_id': rec.th_dividing_ring_id.id,
                'th_origin_id': rec.th_origin_id.id or self.env.ref('th_setup_parameters.th_aum_university_origin').id,
                'th_major_ids': [(6, 0, rec.th_major_ids.ids)],
                'th_major_id': rec.th_major_id.id,
                'th_description': rec.th_description,
                'th_reuse_ccs_getfly': str(rec.th_level_up_date) if rec.th_level_up_date else False,
                'th_name_ccs_getfly': rec.th_user_id.name if rec.th_user_id else False,
                'th_code_ccs_getfly': rec.th_source_code_ccs,
                'th_ownership_id': rec.th_ownership_id.id if rec.th_ownership_id else False,
                'th_partner_referred_id': rec.th_partner_referred_id.id if rec.th_partner_referred_id else False,
                'th_source_name': rec.th_source_name,
                'th_channel_id': self.env.ref('th_setup_parameters.th_aum_info_channel_loc').id,
                'th_ccs_status_detail_id': rec.th_status_detail_id.id if rec.th_status_detail_id else False,
                'th_ccs_customer_attitude_id': rec.th_customer_attitude_id.id if rec.th_customer_attitude_id else False,
                'th_ccs_reuse_origin_ids': [(6, 0, rec.th_reuse_origin_ids.ids)] if rec.th_reuse_origin_ids else False,
                'th_ccs_source_code_ccs': rec.th_source_code_ccs or False,
                'th_ccs_source_code_reused': rec.th_source_code_reused or False,
            })

            ex_stage = self.env['th.status.detail'].search([('th_is_new_stage_lead', '=', True)], limit=1)
            if ex_stage:
                vals_lead.update({
                    'th_status_group_id': ex_stage.th_status_category_id.id,
                    'th_status_detail_id': ex_stage.id,
                })

            if self._context.get('archive_to_warehouse'):
                vals_lead.update({
                    'th_ccs_status_detail_id': rec.th_status_detail_id.id if rec.th_status_detail_id else False,
                    'th_ccs_customer_attitude_id': rec.th_customer_attitude_id.id if rec.th_customer_attitude_id else False,
                    'th_ccs_reuse_origin_ids': rec.th_reuse_origin_ids.ids if rec.th_reuse_origin_ids else False,
                    'th_ccs_source_code_ccs': rec.th_source_code_ccs,
                    'th_ccs_source_code_reused': rec.th_source_code_reused,
                })

            new_lead = self.env['crm.lead'].sudo().with_context(id_ccs=rec.id).create(vals_lead)

            if self._context.get('archive_to_warehouse'):
                rec.unlink()
            else:
                rec.th_lead_id = new_lead.id
                rec.th_opportunity_ready = True
                rec.th_partner_id = partner.id

        return new_lead
    # Nút mở popup cơ hội CRM
    def action_open_crm_lead(self):
        self.ensure_one()
        return {
            'name': 'Cơ hội CRM',
            'view_mode': 'form',
            'res_model': 'crm.lead',
            'type': 'ir.actions.act_window',
            'context': {'create': False, 'edit': False, 'delete': False, 'copy': False, 'is_css_lead': True},
            'res_id': self.th_lead_id.id,
            'domain': [('id', '=', self.th_lead_id.id)],
        }

    def action_create_crm_lead_lst(self):
        if self.filtered(lambda t: not t.th_stage_id.is_won == True) or self.filtered(lambda t: t.th_opportunity_ready != False):
            stage = self.env['crm.stage'].search([('is_won', '=', True), ('th_type', '=', 'ccs')], limit=1)
            raise ValidationError(_(f"Tồn tại bản ghi không phải mối quan hệ {stage.name} hoặc bản ghi đã tạo cơ hội"))
        check_block_css_lead = self.filtered(lambda x: x.th_block_css != False)
        if check_block_css_lead:
            raise ValidationError("Tồn tại cơ hội chăm sóc bị block, vui lòng xem lại!")
        else:
            view_id = self.env.ref('th_crm.th_lead_reuse_view_form2').id
            context = self.env.context.copy()
            context.update({'default_th_create_from_ccs': True})
            context.update({'is_crm': True})
            # if not self._context.get('active_ids') or self._context.get('active_id'):
            #     context.update({'crm_form_id': self.id})
            # self.env['crm.lead.reuse'].browse(self._context.get('active_id')).th_create_reuse = True
            return {
                'name': 'Tạo cơ hội và chia',
                'view_mode': 'form',
                'res_model': 'crm.lead.reuse',
                'type': 'ir.actions.act_window',
                'target': 'new',
                'views': [[view_id, 'form']],
                # 'res_id': self._context.get('active_id'),
                'context': context,
            }

    # Danh sách đen
    def action_black_list_ccs_lead(self):
        for rec in self:
            rec.th_block_css_lead = True

    def action_cancel_black_list_ccs_lead(self):
        for rec in self:
            rec.th_block_css_lead = False

    # Thu hồi về kho
    def action_archive_to_warehouse(self):
        for rec in self:
            if rec.th_block_css:
                raise UserError('Không thể thu hồi cơ hội đã bị block!')
            lead_archive_to_warehouse = rec.with_context(archive_to_warehouse=True).action_create_crm_lead()
            lead_archive_to_warehouse.th_storage = True

        action = self.env.ref('crm.crm_lead_action_pipeline').read()[0]
        action.update({
            'view_mode': 'tree,form',
            'domain': [('th_storage', '=', True)],
            'target': 'current',
        })
        return action