    # -*- coding: utf-8 -*-
import logging
from odoo import api, models
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)


class MailMessage(models.Model):
    _name = "mail.message"
    _inherit = ["mail.message", "th.b2b.sync.mixin"]

    _TH_SYNC_API_TYPE = 'b2b'

    def _build_payload_bpm(self, rec):
        related = self.env[rec.model].sudo().browse(rec.res_id).exists()
        return {
            "th_uuid": rec.th_uuid,
            "model": 'th.bpm',
            "relation_th_uuid": getattr(related, "th_uuid", None),
            "author_th_uuid": getattr(rec.author_id, "th_uuid", None) or None,
            "author_email": getattr(rec.author_id, "email", None) or None,
            "message_type": "comment",
            "subtype_xmlid": "mail.mt_note",
            "body": rec.body or "",
            "subject": rec.subject or "",
            "date": rec.date.strftime("%Y-%m-%d %H:%M:%S") if rec.date else None,
        }

    def _is_syncable_lognote_bpm(self, rec):
        if self.env.context.get("th_sync"):
            return False

        # Chỉ đồng bộ lognote của th.apm theo đối tác
        if rec.model != "th.apm":
            return False

        if not rec.res_id:
            return False

        if not rec.th_uuid:
            return False

        if rec.message_type != "comment":
            return False

        if self._is_image_only_lognote_bpm(rec):
            return False

        note = self.env.ref("mail.mt_note", raise_if_not_found=False)
        if not note or rec.subtype_id.id != note.id:
            return False

        if not rec.author_id or not rec.author_id.user_ids:
            return False

        related = self.env["th.apm"].sudo().browse(rec.res_id).exists()
        if not related:
            return False

        if not getattr(related, "th_uuid", False):
            return False
        if related.th_ownership_unit_id and related.th_ownership_unit_id.th_type == 'aum':
            return False
        return True

    def _is_image_only_lognote_bpm(self, rec):
        """
        Bỏ qua lognote chỉ đính kèm ảnh, không có nội dung text thực tế.
        """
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
                if not rec._is_syncable_lognote_bpm(rec):
                    continue

                payload = rec._build_payload_bpm(rec)
                rec._th_push_to_outbox(
                    'POST',
                    '/api/mail_messages_all',
                    [payload],
                    api_type='b2b',   
                    th_module='apm'
                )

            except Exception as e:
                _logger.error("Sync mail.message lỗi id=%s: %s", rec.id, e)

        return records

    def write(self, vals):
        result = super().write(vals)

        if self.env.context.get('th_sync'):
            return result

        for rec in self:
            try:
                if not rec._is_syncable_lognote_bpm(rec):
                    continue

                payload = rec._build_payload_bpm(rec)
                rec._th_push_to_outbox(
                    'PUT',
                    '/api/mail_messages',
                    payload,
                    api_type='b2b',
                    th_module='apm'
                )

            except Exception as e:
                _logger.error("Update sync mail.message lỗi id=%s: %s", rec.id, e)

        return result

    def unlink(self):
        if self.env.context.get('th_sync'):
            return super().unlink()

        for rec in self:
            try:
                if not rec._is_syncable_lognote_bpm(rec):
                    continue

                rec._th_push_to_outbox(
                    'DELETE',
                    '/api/mail_messages',
                    {},
                    api_type='b2b',
                    th_module='apm'
                )

            except Exception as e:
                _logger.error("Delete sync mail.message lỗi id=%s: %s", rec.id, e)

        return super().unlink()