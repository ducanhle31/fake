# -*- coding: utf-8 -*-
from typing import List, Optional
import logging
import time

from fastapi import HTTPException
from odoo.exceptions import UserError

from ..schemas import ResponseEndpoint

_logger = logging.getLogger(__name__)


class ThSyncMailMessageMixin:
    """Mixin đồng bộ lognote mail.message bằng th_uuid của record relation."""

    def _th_duration_ms(self, start_time: float) -> float:
        return round((time.perf_counter() - start_time) * 1000, 2)

    def _th_check_auth(self, fastapi):
        if not fastapi:
            raise HTTPException(
                status_code=401,
                detail={
                    "status": "error",
                    "message": "Xác thực không thành công",
                    "error_code": "401",
                },
            )

    def _th_log_api(
        self,
        fastapi,
        data: object,
        state: str,
        total_time_ms: float,
        model_name: str = "mail.message",
        function_name: str = None,
        description: str = None,
        method: str = None,
        endpoint_path: str = None,
        status_code: int = None,
        error_details: str = None,
        response_data: object = None,
        system_source: str = "Sambala",
        system_target: str = "B2B",
    ):
        log_data = {
            "state": state,
            "th_model": model_name,
            "th_description": description,
            "th_input_data": str(data),
            "th_function_call": function_name,
            "th_endpoint": function_name,
            "th_method": method,
            "th_system_source": system_source,
            "th_system_target": system_target,
            "th_url": endpoint_path,
            "th_total_time": total_time_ms,
            "th_error_details": error_details,
            "th_response_data": str(response_data) if response_data is not None else None,
        }
        if status_code:
            log_data["th_description"] = f"{description} (Status: {status_code})"

        try:
            fastapi.env["th.log.api"].sudo().create(log_data)
        except Exception as e:
            _logger.error("Lỗi ghi log API mail.message: %s", e)

    def _th_is_syncable_lognote(self, message) -> bool:
        message.ensure_one()
        note_subtype = message.env.ref("mail.mt_note", raise_if_not_found=False)

        if not message.exists():
            return False
        if not message.model or not message.res_id:
            return False
        if message.message_type != "comment":
            return False
        if not note_subtype or message.subtype_id.id != note_subtype.id:
            return False
        if message.env.context.get("th_sync"):
            return False
        if not message.author_id:
            return False
        if not message.author_id.user_ids:
            return False

        related_record = message.env[message.model].sudo().browse(message.res_id).exists()
        if not related_record:
            return False
        if not getattr(related_record, "th_uuid", False):
            return False

        return True

    def _th_prepare_mail_message_payload(self, message) -> Optional[dict]:
        if not self._th_is_syncable_lognote(message):
            return None

        related_record = message.env[message.model].sudo().browse(message.res_id).exists()
        author_th_uuid = False

        if message.author_id and message.author_id.user_ids:
            partner = message.author_id
            author_th_uuid = getattr(partner, "th_uuid", False)

        return {
            "th_uuid": getattr(message, "th_uuid", False),
            "model": message.model,
            "relation_th_uuid": getattr(related_record, "th_uuid", False),
            "author_th_uuid": author_th_uuid,
            "body": message.body or "",
            "message_type": "comment",
            "subtype_xmlid": "mail.mt_note",
            "date": str(message.date) if message.date else None,
        }

    def _th_resolve_mail_message_vals(self, env, values: dict) -> dict:
        model_name = values.get("model")
        relation_th_uuid = values.get("relation_th_uuid")
        author_th_uuid = values.get("author_th_uuid")
        author_email = values.get("author_email")

        if not model_name or not relation_th_uuid:
            raise UserError("Thiếu model hoặc relation_th_uuid")

        target_record = env[model_name].sudo().search(
            [("th_uuid", "=", relation_th_uuid)],
            limit=1
        )
        if not target_record:
            raise UserError(
                f"Không tìm thấy bản ghi đích model={model_name}, th_uuid={relation_th_uuid}"
            )

        author_partner = False
        if author_th_uuid or author_email:
            author_partner = env["res.partner"].sudo().search(
                ['|', ("th_uuid", "=", author_th_uuid), ("email", "=", author_email)],
                limit=1
            )

        subtype = env.ref(values.get("subtype_xmlid") or "mail.mt_note", raise_if_not_found=False)
        if not subtype:
            raise UserError("Không tìm thấy subtype lognote")

        vals = {
            "model": model_name,
            "res_id": target_record.id,
            "author_id": author_partner.id if author_partner else False,
            "body": values.get("body") or "",
            "message_type": values.get("message_type") or "comment",
            "subtype_id": subtype.id,
        }

        if values.get("date"):
            vals["date"] = values.get("date")
        if values.get("th_uuid"):
            vals["th_uuid"] = values.get("th_uuid")

        return vals

    def _th_create_or_update_mail_message(
        self,
        fastapi,
        values: dict,
        start_time: float,
        endpoint_path: str,
    ) -> ResponseEndpoint:
        function_name = "th_sync_mail_message"
        th_uuid = values.get("th_uuid")

        try:
            vals = self._th_resolve_mail_message_vals(fastapi.env, values)

            existing = False
            if th_uuid:
                existing = fastapi.env["mail.message"].sudo().search(
                    [("th_uuid", "=", th_uuid)],
                    limit=1
                )

            if existing:
                existing.with_context(th_sync=True).write(vals)
                rec = existing
                action_msg = "Cập nhật"
            else:
                rec = fastapi.env["mail.message"].sudo().with_context(th_sync=True).create(vals)
                action_msg = "Tạo mới"

            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi=fastapi,
                data=values,
                state="success",
                total_time_ms=total_time_ms,
                model_name="mail.message",
                function_name=function_name,
                description=f"{action_msg} lognote mail.message thành công",
                method="POST",
                endpoint_path=endpoint_path,
                status_code=200,
                response_data={"id": rec.id},
            )

            return ResponseEndpoint(
                status="success",
                message=f"{action_msg} lognote thành công",
                data={
                    "id": rec.id,
                    "th_uuid": getattr(rec, "th_uuid", False),
                    "processing_time": total_time_ms,
                },
            )

        except UserError as e:
            total_time_ms = self._th_duration_ms(start_time)
            self._th_log_api(
                fastapi=fastapi,
                data=values,
                state="error",
                total_time_ms=total_time_ms,
                model_name="mail.message",
                function_name=function_name,
                description=str(e),
                method="POST",
                endpoint_path=endpoint_path,
                status_code=400,
                error_details=str(e),
            )
            return ResponseEndpoint(status="error", message=str(e), error_code="400")

        except Exception as e:
            total_time_ms = self._th_duration_ms(start_time)
            _logger.error("Lỗi sync mail.message th_uuid=%s: %s", th_uuid, e)
            self._th_log_api(
                fastapi=fastapi,
                data=values,
                state="error",
                total_time_ms=total_time_ms,
                model_name="mail.message",
                function_name=function_name,
                description=f"Lỗi hệ thống: {str(e)}",
                method="POST",
                endpoint_path=endpoint_path,
                status_code=500,
                error_details=str(e),
            )
            return ResponseEndpoint(
                status="error",
                message=f"Lỗi hệ thống: {str(e)}",
                error_code="500",
            )

    def _th_collect_syncable_lognotes(self, env, model_name=None, res_id=None, limit=100):
        domain = [
            ("message_type", "=", "comment"),
            ("author_id", "!=", False),
            ("model", "!=", False),
            ("res_id", "!=", False),
        ]

        note_subtype = env.ref("mail.mt_note", raise_if_not_found=False)
        if note_subtype:
            domain.append(("subtype_id", "=", note_subtype.id))
        if model_name:
            domain.append(("model", "=", model_name))
        if res_id:
            domain.append(("res_id", "=", res_id))

        messages = env["mail.message"].sudo().search(domain, order="id asc", limit=limit)
        return messages.filtered(self._th_is_syncable_lognote)