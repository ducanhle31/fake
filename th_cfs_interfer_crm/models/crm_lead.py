import psycopg2
from odoo import api, fields, models, _
from odoo.addons.queue_job.delay import chain


class CrmLead(models.Model):
    _inherit = "crm.lead"

    # tái kho lên cskh từ kho
    def th_create_ccs_lead(self, active_ids, value_reuse):
        index = 0
        user_ids = False
        th_ring_id = self.env['th.dividing.ring'].browse(value_reuse.get('ring_id', False))
        th_origin = value_reuse.get('id_origin', False)
        stage_ccs_id = self.env.ref('th_crm.th_stage_lead24').id
        th_source_code_css = value_reuse.get('th_source_code_css', False) if value_reuse.get('th_source_code_css',
                                                                                             False) else False
        th_type_divide = value_reuse.get('th_type', False)
        opportunity_count = 0
        lst_reuse_id = []
        val_list = []
        # active_ids = self.env['crm.lead'].sudo().search([('id', 'in', active_ids)])
        active_ids.sudo().write({"th_check_unlink_record": True})
        for rec in active_ids:
            if th_type_divide == 'ring':
                user_ids = th_ring_id.action_assign_leads_dividing_ring()
            elif th_type_divide == 'user':
                user_ids = value_reuse.get('user_reuse_id', False)[index]
            query = """
                    SELECT id,th_lead_id,th_opportunity_ready_count,th_origin_id FROM ccs_lead
                    WHERE (th_phone = %(phone)s AND th_phone IS NOT NULL)
                       OR (th_phone2 = %(phone2)s AND th_phone2 IS NOT NULL)
                       AND th_origin_id = %(id_origin)s
                    ORDER BY th_opportunity_ready_count DESC
                    LIMIT 1;
                """

            params = {
                'phone': rec.phone if rec.phone else None,
                'phone2': rec.th_phone2 if rec.th_phone2 else None,
                'id_origin': value_reuse.get('id_origin', None)
            }

            self.env.cr.execute(query, params)
            opportunity_count_max = self.env.cr.fetchone()

            if opportunity_count_max:
                if opportunity_count_max[1] != None:
                    continue
                if opportunity_count_max:
                    opportunity_count = 0 if not opportunity_count_max[2] else opportunity_count_max[2]
                    opportunity_count = opportunity_count + 1
                else:
                    opportunity_count = 1
                if opportunity_count_max[3] == th_origin and opportunity_count_max[0] != None:
                    self.env['ccs.lead'].sudo().browse(opportunity_count_max[0]).update({
                        'th_opportunity_ready_count': opportunity_count,
                        'th_block_css': False,
                        'th_opportunity_ready': False,
                        'th_stage_id': stage_ccs_id,
                    })
                lst_reuse_id.append(rec.id)
            else:
                val = {
                    'th_reuse_source': value_reuse.get('name_reuse', False),
                    'th_lead_id': rec.id,
                    'name': rec.partner_id.name,
                    'th_partner_id': rec.partner_id.id,
                    'th_phone': rec.phone,
                    'th_phone2': rec.th_phone2,
                    'th_email': rec.email_from,
                    'th_admissions_region_id': rec.th_admissions_region_id.id,
                    'th_admissions_station_id': rec.th_admissions_station_id.id,
                    'th_major_ids': rec.th_major_ids.ids,
                    'th_major_id': rec.th_major_id.id,
                    'th_team_id': rec.team_id.id,
                    'th_dividing_ring_id': th_ring_id.id if th_ring_id else False,
                    'th_ownership_id': rec.th_ownership_id.id,
                    'th_reuse_origin_ids': [(6, 0, rec.th_ccs_reuse_origin_ids.ids)],
                    'th_source_name': rec.th_source_name,
                    'th_source_code_ccs': th_source_code_css,
                    'th_source_code_reused': rec.th_ccs_source_code_reused,
                    'th_user_id': user_ids,
                    'th_partner_referred_id': rec.th_partner_referred_id.id if rec.th_partner_referred_id else False,
                    'th_origin_id': th_origin if th_origin else rec.th_origin_id.id,
                    'th_channel_id': rec.th_channel_id.id,
                    'th_source_group_id': rec.th_source_group_id.id,
                    'th_gender': rec.th_gender,
                    'th_title_id': rec.title.id,
                    'th_function': rec.function,
                    'th_place_of_birth_id': rec.th_place_of_birth_id.id,
                    'th_ethnicity_id': rec.th_ethnicity_id.id,
                    'th_birthday': rec.th_birthday,
                    'th_religion_id': rec.th_religion_id.id,
                    'th_street': rec.street,
                    'th_ward_id': rec.th_ward_id.id,
                    'th_district_id': rec.th_district_id.id,
                    'th_state_id': rec.th_state_id.id,
                    'th_country_id': rec.country_id.id,
                    'th_street_permanent': rec.th_street,
                    'th_ward_permanent_id': rec.th_ward_permanent_id.id,
                    'th_district_permanent_id': rec.th_district_permanent_id.id,
                    'th_state_permanent_id': rec.th_state_id.id,
                    'th_country_permanent_id': rec.th_country_id.id,
                    'th_opportunity_ready_count': opportunity_count,
                    'th_opportunity_ready': False,
                    'th_first_university_id': rec.th_origin_id.id if rec.th_origin_id else False,
                }
                val_list.append(val)
                lst_reuse_id.append(rec.id)
            index = (index + 1) % len(value_reuse.get('user_reuse_id', False)) if th_type_divide == 'user' else 0
        new_css_lead = self.env["ccs.lead"].sudo().with_context(crm_reuse=True).create(val_list)
        if lst_reuse_id:
            unlink_job = self.delayable().with_delay(channel='root', eta=5)._unlink_reused_leads(lst_reuse_id)
            chain(unlink_job).delay()

    def _unlink_reused_leads(self, lst_reuse_id):
        max_retries = 3
        for _ in range(max_retries):
            try:
                leads = self.env['crm.lead'].sudo().browse(lst_reuse_id).exists()
                if leads:
                    leads.unlink()
                return
            except psycopg2.errors.SerializationFailure:
                self.env.cr.rollback()
