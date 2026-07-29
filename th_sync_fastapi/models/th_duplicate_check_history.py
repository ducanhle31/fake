from odoo import fields, models, api
import logging

_logger = logging.getLogger(__name__)
class ThDuplicateCheckHistory(models.Model):
    _name = 'th.duplicate.check.history'
    _inherit = ["th.duplicate.check.history", "th.intermediate.table"]

    def th_action_merge(self):
        self.th_lead_samp_id_old.with_context({'duplicate_arbitration': True,
                                               'th_crm_lead_arbitrate_lose': self.th_lead_samp_id_new}).th_trigger_crm_lead(self.th_lead_samp_id_old,  'update' ,  th_type_sync='an_hour')
        res = super(ThDuplicateCheckHistory, self).th_action_merge()
        return res
