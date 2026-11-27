from markupsafe import Markup
import json

from odoo.addons.queue_job.delay import group, chain
from odoo import fields, models, api, _
from odoo.tools.safe_eval import safe_eval
from odoo.exceptions import ValidationError, UserError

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
    _inherit = "crm.lead.reuse"


# chia cơ hội crm
    def th_divide_lead(self, data, origin):
        res = super().th_divide_lead(data, origin)

        if origin:
            leads = data.filtered(lambda rec: not rec.sudo().th_is_close_lead)
            for rec in leads:
                if rec.th_student_profile_id:
                    rec.th_student_profile_id.sudo().unlink()

        return res