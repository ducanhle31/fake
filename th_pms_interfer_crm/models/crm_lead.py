from odoo import fields, models, api, _


class CrmLead(models.Model):
    _inherit = "crm.lead"

    th_student_profile_id = fields.Many2one(comodel_name="th.student.profile", string="Hồ sơ")
    th_date_of_delivery = fields.Date(related='th_student_profile_id.th_date_of_delivery', store=True)
    th_decision_date = fields.Date(related='th_student_profile_id.th_decision_date', store=True)
    th_profile_status = fields.Selection(related='th_student_profile_id.th_profile_status', store=True)



    def write(self, values):
        if values.get('th_student_profile_id', False):
            for rec in self:
                self.env['th.student.profile'].browse(values.get('th_student_profile_id', False)).th_lead_id = rec.id
        for rec in self:
            if not self._context.get('th_test_import', False):
                if values.get('th_tuition_handed') or values.get('th_fees') or values.get('th_admission_decision') or values.get('th_student_profile_id') or values.get('th_enrollment_list'):
                    if rec.th_auto_next_level().th_crm_level:
                        rec.with_context(th_test_import=True).stage_id = rec.th_auto_next_level().th_crm_level.id
        return super().write(values)

    def action_create_profile(self):
        self.ensure_one()
        decision_create_date = False
        default_handover_status = 'not_handed'
        self.th_withdraw_profile_id = self.stage_id
        # if self.th_check_admission:
        #     default_handover_status = 'handed_over'
        #     decision_create_date = self.th_admission_list_id.create_date
        profile_exist = self.env['th.student.profile'].sudo().search([('th_lead_id', '=', self.id)], limit=1)
        if profile_exist:
            self.th_student_profile_id = profile_exist
            if self.th_auto_next_level():
                self.stage_id = self.th_auto_next_level().th_crm_level.id
            return True
        return {
            'name': 'Tạo hồ sơ',
            'view_mode': 'form',
            'res_model': 'th.student.profile',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_th_lead_id': self.id,
                        'default_th_origin_id': self.th_origin_id.id,
                        'default_th_partner_id': self.partner_id.id,
                        'default_th_first_and_last_name': self.partner_id.name,
                        'default_th_profile_status': 'missing',
                        'default_th_date_of_delivery': decision_create_date,
                        'default_th_handover_status': default_handover_status,
                        'default_th_citizen_identification': self.partner_id.th_citizen_identification,
                        'default_th_date_iden': self.partner_id.th_date_identification,
                        'default_th_street': self.partner_id.street,
                        'default_th_ward_id': self.partner_id.th_ward_id.id,
                        'default_th_district_id': self.partner_id.th_district_id.id,
                        'default_th_state_id': self.partner_id.state_id.id,
                        'default_th_country_id': self.partner_id.country_id.id,
                        'default_th_street_permanent': self.partner_id.th_street,
                        'default_th_ward_permanent_id': self.partner_id.th_ward_permanent_id.id,
                        'default_th_district_permanent_id': self.partner_id.th_district_permanent_id.id,
                        'default_th_state_permanent_id': self.partner_id.th_state_id.id,
                        'default_th_country_permanent_id': self.partner_id.th_country_id.id,
                        'default_th_ethnicity_id': self.partner_id.th_ethnicity_id.id,
                        'default_th_religion_id': self.partner_id.th_religion_id.id,
                        'default_th_place_of_birth_id': self.partner_id.th_place_of_birth_id.id,
                        'default_th_gender': self.partner_id.th_gender,
                        'default_th_birthday': self.partner_id.th_birthday,
                        },
        }

    # Rút hồ sơ
    def action_withdraw_profile(self):
        if self.th_withdraw_profile_id:
            if not self.stage_id.is_won:
                self.stage_id = self.th_withdraw_profile_id
            self.th_student_profile_id.unlink()
            self.th_student_profile_id = False
            self.th_auto_next_level()

    def action_open_profile(self):
        self.ensure_one()
        return {
            'name': 'Hồ sơ',
            'view_mode': 'form',
            'res_model': 'th.student.profile',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_th_lead_id': self.id, 'no_create': False},
            'res_id': self.th_student_profile_id.id,
            'domain': [('id', '=', self.th_student_profile_id.id)],
        }

    # Kiểm tra hồ sơ
    def _get_profile_condition(self, rec):
        domain = []

        # if not rec.th_student_profile_id:
        #     domain.append(('th_no_profile', '=', True))
        # else:
        #     domain.append(('th_no_profile', '=', False))
        #
        # if rec.th_student_profile_id.th_profile_status in ('missing', 'minimum'):
        #     domain.append(('th_missing_profile', '=', True))
        #     if rec.th_student_profile_id.th_handover_status == 'handed_over' or rec.th_check_admission:
        #         domain.append(('th_enough_profile', '=', True))
        #         domain.append(('th_handed_over_profile', '=', True))
        #     else:
        #         domain.append(('th_enough_profile', '=', False))
        #         domain.append(('th_handed_over_profile', '=', False))
        # elif rec.th_student_profile_id.th_profile_status == 'full':
        #     domain.append(('th_enough_profile', '=', True))
        #     if rec.th_student_profile_id.th_handover_status == 'handed_over' or rec.th_check_admission:
        #         domain.append(('th_handed_over_profile', '=', True))
        #     else:
        #         domain.append(('th_handed_over_profile', '=', False))
        # else:
        #     domain.append(('th_missing_profile', '=', False))
        #     domain.append(('th_enough_profile', '=', False))
        #     domain.append(('th_handed_over_profile', '=', False))

        if not rec.th_student_profile_id:
            domain.append(('th_no_profile', '=', True))
        else:
            domain.append(('th_no_profile', '=', False))

        enough_profile = rec.th_student_profile_id.th_handover_status == 'handed_over' or rec.th_check_admission

        if rec.th_student_profile_id.th_profile_status in ('missing', 'minimum'):
            domain.append(('th_missing_profile', '=', True))
            domain.append(('th_enough_profile', '=', enough_profile))
            domain.append(('th_handed_over_profile', '=', enough_profile))

        elif rec.th_student_profile_id.th_profile_status == 'full':
            domain.append(('th_enough_profile', '=', True))
            domain.append(('th_handed_over_profile', '=', enough_profile))
        else:
            domain.append(('th_missing_profile', '=', False))
            domain.append(('th_enough_profile', '=', False))
            domain.append(('th_handed_over_profile', '=', False))

        domain.append(('th_admission_decision', '=', rec.th_admission_decision))
        domain.append(('th_enrollment_list', '=', rec.th_enrollment_list))

        return domain


    def th_archive_lead(self, data):
        # val = {
        #     'th_storage': True,
        #     'th_student_profile_archived': True,
        # }
        if data.mapped('th_student_profile_id'):
            data.mapped('th_student_profile_id').write({'active': True})
        data.write({'th_student_profile_archived': True})
        return super().th_archive_lead(data)

    def th_check_condition_lead(self, old_lead, new_lead):
        res = super().th_check_condition_lead(old_lead, new_lead)

        th_last_check = (fields.Datetime.now() - old_lead.th_last_check)
        th_last_check = th_last_check.total_seconds() / (24 * 60 * 60)
        th_last_check = round(th_last_check, 2)

        check_condition = self.env['th.check.condition'].search(
            [('th_date_from', '<=', th_last_check), ('th_date_to', '>', th_last_check),
             ('th_crm_level_id', '=', old_lead.stage_id.id),
             ('th_status_detail_id', '=', old_lead.th_status_detail_id.id)], limit=1).th_result

        if check_condition and not (old_lead.sudo().th_is_close_lead or old_lead.sudo().stage_id.is_won):
            if check_condition == "transfer" and old_lead.th_student_profile_id:
                old_lead.sudo().with_context(crm_create=True).th_student_profile_id.sudo().active = False

        return res

    # CRM B2B
    def action_open_profile_b2b(self):
        self.ensure_one()
        return {
            'name': 'Hồ sơ',
            'view_mode': 'form',
            'res_model': 'th.student.profile',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_th_lead_id': self.id, 'no_create': False, 'edit': False},
            'res_id': self.th_student_profile_id.id,
            'domain': [('id', '=', self.th_student_profile_id.id)],
        }