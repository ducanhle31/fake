# -*- coding: utf-8 -*-
import logging
from odoo import api, models
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)


class MailMessage(models.Model):
    _name = "mail.message"
    _inherit = ["mail.message", "th.b2b.sync.mixin"]

    _TH_SYNC_API_TYPE = "b2b"

    def _build_payload_crm_lead(self, rec):
        lead = self.env["crm.lead"].sudo().browse(rec.res_id).exists()

        return {
            "th_uuid": rec.th_uuid,
            "model": "crm.lead",
            "relation_th_uuid": getattr(lead, "th_uuid", None),
            "author_th_uuid": getattr(rec.author_id, "th_uuid", None) or None,
            "author_email": getattr(rec.author_id, "email", None) or None,
            "message_type": "comment",
            "subtype_xmlid": "mail.mt_note",
            "body": rec.body or "",
            "subject": rec.subject or "",
            "date": rec.date.strftime("%Y-%m-%d %H:%M:%S") if rec.date else None,
        }

    def _is_syncable_crm_lead_lognote(self, rec):
        if self.env.context.get("th_sync"):
            return False

        if rec.model != "crm.lead":
            return False

        if not rec.res_id:
            return False

        if not rec.th_uuid:
            return False

        if rec.message_type != "comment":
            return False

        if self._is_image_only_lognote(rec):
            return False

        note = self.env.ref("mail.mt_note", raise_if_not_found=False)
        if not note or rec.subtype_id.id != note.id:
            return False

        if not rec.author_id or not rec.author_id.user_ids:
            return False

        lead = self.env["crm.lead"].sudo().browse(rec.res_id).exists()
        if not lead:
            return False

        if not getattr(lead, "th_uuid", False):
            return False

        # Chỉ đồng bộ lognote của CRM không thuộc owner AUM
        if not lead.th_ownership_id or lead.th_ownership_id.th_type == "aum":
            return False

        return True

    def _is_image_only_lognote(self, rec):
        attachments = rec.attachment_ids
        if not attachments:
            return False

        has_image_attachment = any(
            (att.mimetype or "").startswith("image/")
            for att in attachments
        )

        body_text = html2plaintext(rec.body or "").strip()
        return has_image_attachment and not body_text

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        for rec in records:
            try:
                if not rec._is_syncable_crm_lead_lognote(rec):
                    continue

                payload = rec._build_payload_crm_lead(rec)

                rec._th_push_to_outbox(
                    "POST",
                    "/api/mail_messages_all",
                    [payload],
                    th_module="crm",
                )

            except Exception as e:
                _logger.error("Sync crm.lead lognote lỗi id=%s: %s", rec.id, e)

        return records

    def write(self, vals):
        result = super().write(vals)

        if self.env.context.get("th_sync"):
            return result

        for rec in self:
            try:
                if not rec._is_syncable_crm_lead_lognote(rec):
                    continue

                payload = rec._build_payload_crm_lead(rec)

                rec._th_push_to_outbox(
                    "PUT",
                    "/api/mail_messages",
                    payload,
                    th_module="crm",
                )

            except Exception as e:
                _logger.error("Update sync crm.lead lognote lỗi id=%s: %s", rec.id, e)

        return result
