from odoo import models, _
import logging

_logger = logging.getLogger(__name__)


class DuplicateCheckHistory(models.Model):
    _inherit = 'th.duplicate.check.history'

    def th_action_merge(self):
        lose_leads = self.mapped('th_lead_samp_id_new').sudo().exists()

        merge_notes = {
            rec.th_lead_samp_id_new.id: _(
                "Phân xử trùng thủ công, cơ hội %s - Thắng, cơ hội %s - Thua"
            ) % (
                rec.th_lead_samp_id_old.name,
                rec.th_lead_samp_id_new.name,
            )
            for rec in self
            if rec.th_lead_samp_id_old and rec.th_lead_samp_id_new
        }

        result = super().th_action_merge()

        for lead in lose_leads.exists():
            try:
                lead.with_context(th_sync=True).th_sync_put_bcm_lead(
                    merge_note=merge_notes.get(lead.id)
                )
            except Exception as e:
                _logger.exception(
                    "Lỗi PUT BCM sau phân xử trùng. Lead ID=%s, UUID=%s: %s",
                    lead.id,
                    lead.th_uuid,
                    str(e),
                )

        return result