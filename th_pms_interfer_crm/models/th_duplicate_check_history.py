import xmlrpc.client

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ThDuplicateCheckHistory(models.Model):
    _inherit = 'th.duplicate.check.history'


    def th_action_merge(self):

        for rec in self:
            if rec.th_lead_samp_id_old.th_student_profile_id:
                rec.th_lead_samp_id_old.th_student_profile_id.sudo().write({'active': True})
            if rec.th_lead_samp_id_new.th_student_profile_id:
                rec.th_lead_samp_id_new.th_student_profile_id.sudo().write({'active': False})

        return super().th_action_merge()