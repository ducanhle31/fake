"""Standalone migration script: sign (EE) -> sign_oca

Run via Odoo shell:
python odoo-bin shell -d <db> --no-http --stop-after-init
>>> exec(open('D:/Ee/odoo-16.0+e.20230313/run_migrate.py', encoding='utf-8').read())
>>> env.cr.commit()
"""

import logging
import secrets

import base64
import json
import re
from io import BytesIO

from PyPDF2 import PdfFileReader, PdfFileWriter
from reportlab.lib.colors import transparent
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Image as RlImage, Paragraph
from reportlab.lib.styles import ParagraphStyle

from odoo import _, api, fields, models
from odoo.exceptions import MissingError, UserError, ValidationError

_logger = logging.getLogger(__name__)

STATE_MAP = {
    "sent": "0_sent",
    "draft": "1_draft",
    "signed": "2_signed",
    "canceled": "3_cancel",
}

FIELD_TYPE_MAP = {
    "text": "text",
    "textarea": "text",
    "initial": "signature",
    "signature": "signature",
    "checkbox": "check",
    "selection": "text",
}

LOG_ACTION_MAP = {
    "create": "create",
    "open": "view",
    "save": "edit_field",
    "sign": "sign",
    "refuse": "cancel",
    "cancel": "cancel",
    "update_mail": "configure",
    "update": "edit_field",
}

DEFAULT_ROLES = ["Customer", "Employee"]


def _to_id(val):
    """Coerce Odoo Many2one to int."""
    if val is None or val is False:
        return False
    if hasattr(val, "id"):
        return val.id
    return val


def _extract_role_names(raw_name):
    """Extract display names from EE role field.

    Handles translatable dicts and plain strings.
    Returns list of all string values.
    """
    if not raw_name:
        return []
    if isinstance(raw_name, dict):
        return [v for v in raw_name.values() if isinstance(v, str)]
    s = str(raw_name).strip()
    try:
        data = json.loads(s)
        if isinstance(data, dict):
            return [v for v in data.values() if isinstance(v, str)]
    except Exception:
        pass
    vals = re.findall(r"['\"]([^'\"]+)['\"]", s)
    return vals if vals else [s]


class _Migrator:
    def __init__(self, env):
        self.env = env
        self._role_cache = {}

    @staticmethod
    def _gen_access_token():
        return secrets.token_urlsafe(32)

    def _check_prerequisites(self):
        def ok(name):
            return self.env["ir.module.module"].sudo().search(
                [("name", "=", name), ("state", "=", "installed")], limit=1
            )

        if not ok("sign"):
            raise MissingError(_("Module 'sign' (EE) chua duoc cai dat."))
        if not ok("sign_oca"):
            raise MissingError(_("Module 'sign_oca' chua duoc cai dat."))

    def _ensure_default_roles(self):
        Role = self.env["sign.oca.role"]
        for name in DEFAULT_ROLES:
            if not Role.search([("name", "=", name)], limit=1):
                Role.create({"name": name, "domain": "[]"})

    def _get_or_create_role(self, ee_role):
        """Create or find OCA role using the EXACT EE role name (no translation).

        EE role name may be a translatable dict - we extract the first string.
        We search OCA by that exact name. If found, reuse it.
        If not, create a new OCA role with the same name.
        """
        raw_name = ee_role.name if ee_role else DEFAULT_ROLES[0]
        names = _extract_role_names(raw_name)
        role_name = names[0] if names else str(raw_name)

        if role_name in self._role_cache:
            return self._role_cache[role_name]

        rec = self.env["sign.oca.role"].search(
            [("name", "=", role_name)], limit=1
        )
        if not rec:
            rec = self.env["sign.oca.role"].create({"name": role_name, "domain": "[]"})
        self._role_cache[role_name] = rec
        return rec

    def _build_ee_role_id_to_oca_role_id_map(self):
        """Build {EE role.id: OCA role.id} by matching role NAMES.

        EE and OCA have separate role tables - IDs are never equal.
        We match by extracting the display name from EE role, then looking it
        up by name in OCA roles.
        If EE role has no matching OCA role, it is skipped (no fallback).
        """
        self._ee_role_id_to_oca_role_id = {}

        ee_roles = self.env["sign.item.role"].sudo().search([])
        oca_roles = self.env["sign.oca.role"].sudo().search([])
        oca_name_to_id = {r.name: r.id for r in oca_roles}

        for ee_role in ee_roles:
            names = _extract_role_names(ee_role.name)
            role_name = names[0] if names else str(ee_role.name)
            if role_name in oca_name_to_id:
                self._ee_role_id_to_oca_role_id[ee_role.id] = oca_name_to_id[role_name]
                _logger.info(
                    " EE role %s (%s) -> OCA role %s (%s)",
                    ee_role.id, role_name,
                    oca_name_to_id[role_name], role_name,
                )
            else:
                _logger.warning(
                    "EE role %s (%s) -> NO OCA match! available: %s",
                    ee_role.id, role_name, list(oca_name_to_id.keys()),
                )

        _logger.info("EE->OCA role map: %s", self._ee_role_id_to_oca_role_id)

    def _get_or_create_field(self, ee_item_type):
        name = ee_item_type.name or ee_item_type.item_type
        oca_type = FIELD_TYPE_MAP.get(ee_item_type.item_type, "text")
        field = self.env["sign.oca.field"].search(
            [("name", "=", name)], limit=1
        )
        if not field:
            field = self.env["sign.oca.field"].create(
                {"name": name, "field_type": oca_type}
            )
        return field

    def _get_pdf_page_dims(self, pdf_b64):
        try:
            reader = PdfFileReader(
                BytesIO(base64.b64decode(pdf_b64)), strict=False
            )
            page = reader.getPage(0)
            return float(page.mediaBox.getWidth()), float(page.mediaBox.getHeight())
        except Exception:
            return 595.0, 842.0

    def _get_pdf_bytes_for_request(self, ee_req):
        return (
            ee_req.attachment_ids[:1].datas
            or ee_req.template_id.attachment_id.datas
        )

    def _convert_pos_to_pct(self, pos_x, pos_y, width, height, pdf_w, pdf_h):
        return {
            "position_x": round(pos_x * 100, 2),
            "position_y": round(pos_y * 100, 2),
            "width": round(width * 100, 2),
            "height": round(height * 100, 2),
        }

    @staticmethod
    def _cleanup_signature_value(raw_value):
        if not raw_value:
            return False
        if isinstance(raw_value, str) and raw_value.startswith("data:"):
            return raw_value.split(",", 1)[1]
        return raw_value

    @staticmethod
    def _is_value_compatible(field_type, value):
        if not value:
            return False
        if field_type in ("signature", "initial"):
            return isinstance(value, str) and value.startswith("data:image")
        return not (isinstance(value, str) and value.startswith("data:image"))

    @staticmethod
    def _cleanup_if_signature(field_type, value):
        if field_type in ("signature", "initial"):
            return _Migrator._cleanup_signature_value(value)
        return value

    def _render_signed_pdf(self, oca_req):
        sd = oca_req.signatory_data
        if not sd:
            return oca_req.data

        pdf_bytes = base64.b64decode(oca_req.data)
        reader = PdfFileReader(BytesIO(pdf_bytes), strict=False)
        output = PdfFileWriter()

        pages = {}
        for page_number in range(1, reader.numPages + 1):
            pages[page_number] = reader.getPage(page_number - 1)

        for key, item in sd.items():
            val = item.get("value")
            if not val:
                continue
            field_type = item.get("field_type")
            page = item.get("page")
            if not page:
                continue
            try:
                pg_num = page
                box = pages[pg_num].mediaBox
                pw = float(box.getWidth())
                ph = float(box.getHeight())

                packet = BytesIO()
                can = canvas.Canvas(packet, pagesize=(pw, ph))
                fw = item["width"] / 100 * pw
                fh = item["height"] / 100 * ph
                fx = item["position_x"] / 100 * pw
                fy = (100 - item["position_y"] - item["height"]) / 100 * ph

                if field_type == "signature":
                    img = RlImage(
                        BytesIO(base64.b64decode(val)),
                        width=fw,
                        height=fh,
                    )
                    img.drawOn(can, fx, fy)
                elif field_type == "text":
                    val = val.strip() if isinstance(val, str) else val
                    fs = 12.0
                    while fs >= 4.0:
                        st = ParagraphStyle(name="MigrSt_%d" % int(fs*10), fontSize=fs, leading=fs+2)
                        tmp = Paragraph(val, st)
                        _, ph = tmp.wrap(fw, fh)
                        if ph <= fh:
                            break
                        fs -= 0.5
                    par = Paragraph(val, ParagraphStyle(name="MigrSt_final", fontSize=fs, leading=fs+2))
                    par.wrap(fw, fh)
                    par.drawOn(can, fx, fy)
                elif field_type == "check":
                    from reportlab.graphics.shapes import Drawing, Rect, Line
                    from reportlab.lib.colors import black
                    drawing = Drawing(width=fw, height=fh)
                    drawing.add(Rect(0, 0, fw, fh, strokeWidth=2,
                                     strokeColor=black, fillColor=None))
                    drawing.add(Line(0, 0, fw, fh, strokeColor=black, strokeWidth=2))
                    drawing.add(Line(0, fh, fw, 0, strokeColor=black, strokeWidth=2))
                    drawing.drawOn(can, fx, fy)
                else:
                    continue

                can.save()
                packet.seek(0)

                overlay = PdfFileReader(packet, strict=False)
                pages[pg_num].mergePage(overlay.getPage(0))
            except Exception as exc:
                _logger.warning(
                    "Cannot render [key=%s type=%s page=%s]: %s",
                    key, field_type, item.get("page"), exc,
                )

        for page_number in sorted(pages):
            output.addPage(pages[page_number])

        out_stream = BytesIO()
        output.write(out_stream)
        return base64.b64encode(out_stream.getvalue())

    # ------------------------------------------------------------------
    # Template migration
    # ------------------------------------------------------------------

    def _migrate_templates(self):
        _logger.info("=== Migrating templates ===")
        template_map = {}
        SignOcaTpl = self.env["sign.oca.template"]
        SignOcaTplItem = self.env["sign.oca.template.item"]

        for ee_tpl in self.env["sign.template"].with_context(
            active_test=False
        ).search([]):
            pdf_data = ee_tpl.attachment_id.datas
            if not pdf_data:
                _logger.warning("Template '%s' has no PDF, skipped.", ee_tpl.name)
                continue

            oca_tpl = SignOcaTpl.create({
                "name": ee_tpl.name,
                "data": pdf_data,
                "filename": ee_tpl.attachment_id.name,
                "active": ee_tpl.active,
            })

            pdf_w, pdf_h = self._get_pdf_page_dims(pdf_data)
            tpl_item_vals = []
            for ee_item in ee_tpl.sign_item_ids:
                field = self._get_or_create_field(ee_item.type_id)
                role = self._get_or_create_role(ee_item.responsible_id)
                pos = self._convert_pos_to_pct(
                    ee_item.posX, ee_item.posY,
                    ee_item.width, ee_item.height,
                    pdf_w, pdf_h,
                )
                tpl_item_vals.append({
                    "template_id": oca_tpl.id,
                    "field_id": field.id,
                    "role_id": role.id,
                    "required": ee_item.required,
                    "page": ee_item.page,
                    "position_x": pos["position_x"],
                    "position_y": pos["position_y"],
                    "width": pos["width"],
                    "height": pos["height"],
                    "placeholder": ee_item.name or "",
                })

            if tpl_item_vals:
                SignOcaTplItem.create(tpl_item_vals)

            template_map[ee_tpl.id] = oca_tpl.id
            _logger.info(
                "Migrated template '%s' with %d items.",
                ee_tpl.name, len(tpl_item_vals),
            )

        _logger.info("Templates done: %d.", len(template_map))
        return template_map

    # ------------------------------------------------------------------
    # Request + signer migration
    # ------------------------------------------------------------------

    def _build_signer_vals(self, ee_req):
        signer_vals = []
        for ee_sri in ee_req.request_item_ids:
            signer_vals.append({
                "access_token": self._gen_access_token(),
                "partner_id": _to_id(ee_sri.partner_id),
                "role_id": self._get_or_create_role(ee_sri.role_id).id,
                "signed_on": ee_sri.signing_date or False,
            })
        return signer_vals

    def _migrate_requests(self, template_map):
        _logger.info("=== Migrating requests ===")
        SignOcaReq = self.env["sign.oca.request"]
        SignOcaSigner = self.env["sign.oca.request.signer"]
        SignReqItemVal = self.env["sign.request.item.value"]

        count = 0
        for ee_req in self.env["sign.request"].with_context(
            active_test=False
        ).search([], order="create_date ASC"):
            oca_tpl_id = template_map.get(ee_req.template_id.id)
            if not oca_tpl_id:
                _logger.warning(
                    "Request '%s' - no template, skipped.", ee_req.reference,
                )
                continue

            oca_tpl = self.env["sign.oca.template"].browse(oca_tpl_id)

            # --- Layer 1: skip shared requests ---
            # Shared requests are link-sharing placeholders with partner_id=NULL.
            # The original shared request is never updated; a copy is created
            # when the public user actually signs. So shared requests are not
            # real signed requests and should not be migrated.
            if ee_req.state == "shared":
                _logger.warning(
                    "\n"
                    "================== INVALID SIGN REQUEST ==================\n"
                    "Request\n"
                    "--------\n"
                    "ID : %s\n"
                    "Reference : %s\n"
                    "State : %s\n"
                    "Template : %s (ID=%s)\n"
                    "Signer\n"
                    "--------\n"
                    "RequestItemID : %s\n"
                    "Role : %s (ID=%s)\n"
                    "Partner : %s\n"
                    "Signer Email : %s\n"
                    "State : %s\n"
                    "Signing Date : %s\n"
                    "Created By\n"
                    "----------\n"
                    "User : %s\n"
                    "Create Date : %s\n"
                    "==========================================================\n",
                    ee_req.id,
                    ee_req.reference,
                    ee_req.state,
                    ee_req.template_id.name,
                    ee_req.template_id.id,
                    ee_req.request_item_ids[:1].id,
                    ee_req.request_item_ids[:1].role_id.name,
                    ee_req.request_item_ids[:1].role_id.id,
                    ee_req.request_item_ids[:1].partner_id.name
                    or "NULL",
                    ee_req.request_item_ids[:1].signer_email or "False",
                    ee_req.request_item_ids[:1].state,
                    ee_req.request_item_ids[:1].signing_date
                    or "False",
                    ee_req.create_uid.name,
                    str(ee_req.create_date),
                )
                continue

            # --- Layer 2: defense-in-depth --- skip any request whose signers
            # lack a partner (covers data anomalies, imported/bad data, re-runs) ---
            signers_without_partner = ee_req.request_item_ids.filtered(
                lambda sri: not sri.partner_id
            )
            if signers_without_partner:
                _logger.warning(
                    "\n"
                    "================== INVALID SIGN REQUEST ==================\n"
                    "Request\n"
                    "--------\n"
                    "ID : %s\n"
                    "Reference : %s\n"
                    "State : %s\n"
                    "Template : %s (ID=%s)\n"
                    "Signer (no partner)\n"
                    "--------\n",
                    ee_req.id,
                    ee_req.reference,
                    ee_req.state,
                    ee_req.template_id.name,
                    ee_req.template_id.id,
                )
                for sri in signers_without_partner:
                    _logger.warning(
                        "RequestItemID : %s\n"
                        "Role : %s (ID=%s)\n"
                        "Signer Email : %s\n"
                        "State : %s\n"
                        "Signing Date : %s\n",
                        sri.id,
                        sri.role_id.name,
                        sri.role_id.id,
                        sri.signer_email or "False",
                        sri.state,
                        sri.signing_date or "False",
                    )
                _logger.warning(
                    "Created By\n"
                    "----------\n"
                    "User : %s\n"
                    "Create Date : %s\n"
                    "==========================================================\n",
                    ee_req.create_uid.name,
                    str(ee_req.create_date),
                )
                continue

            # Collect filled values: {sri_id: {sign_item_id: value}}
            values_by_sri = {}
            for v in SignReqItemVal.search(
                [("sign_request_id", "=", ee_req.id)]
            ):
                values_by_sri.setdefault(
                    v.sign_request_item_id.id, {}
                )[v.sign_item_id.id] = v.value

            signatory_data = self._build_signatory_data(oca_tpl, values_by_sri, ee_req)
            pdf_data = self._get_pdf_bytes_for_request(ee_req)
            if not pdf_data:
                _logger.warning(
                    "Request '%s' - no PDF, skipped.", ee_req.reference,
                )
                continue

            signer_vals = self._build_signer_vals(ee_req)

            oca_req = SignOcaReq.create({
                "name": ee_req.reference,
                "template_id": oca_tpl_id,
                "data": pdf_data,
                "filename": ee_req.template_id.attachment_id.name,
                "user_id": ee_req.create_uid.id,
                "state": STATE_MAP.get(ee_req.state, "1_draft"),
                "signed": ee_req.state == "signed",
                "active": ee_req.active,
                "signatory_data": signatory_data,
                "record_ref": False,
                "ask_location": getattr(ee_req, "ask_location", False),
                "company_id": _to_id(ee_req.communication_company_id),
            })

            for sv in signer_vals:
                sv["request_id"] = oca_req.id
            SignOcaSigner.create(signer_vals)

            if oca_req.signed and oca_req.signatory_data:
                try:
                    signed_data = self._render_signed_pdf(oca_req)
                    oca_req.write({"data": signed_data})
                    _logger.info(" Rendered PDF for '%s'.", ee_req.reference)
                except Exception as exc:
                    _logger.warning(" Render failed for '%s': %s", ee_req.reference, exc)

            count += 1
            _logger.info("Migrated request '%s'.", ee_req.reference)

        _logger.info("Requests done: %d migrated.", count)

    def _build_signatory_data(self, oca_tpl, values_by_sri, ee_req):
        """Build signatory_data matching role NAMES and item NAMES.

        Strategy:
        1. Build (ee_role_id, sign_item_id) -> value lookup
        2. Build oca_role_id -> [ee_role_ids] reverse map from name-based matching
        3. For each OCA template item:
           - Match OCA role -> EE roles (by name)
           - Match OCA placeholder -> EE item name
           - Find the value from the matching EE signer
        4. Fallback: scan all values, pick first compatible one
        """
        signatory_data = {}
        next_id = 1

        ee_tpl_id = ee_req.template_id.id
        ee_items = self.env["sign.item"].with_context(
            active_test=False
        ).search([("template_id", "=", ee_tpl_id)])
        ee_items_by_name = {}
        for ei in ee_items:
            ee_items_by_name.setdefault(ei.name, []).append(ei)

        sri_role_map = {}
        for sri in ee_req.request_item_ids.with_context(active_test=False):
            sri_role_map[sri.id] = sri.role_id.id

        role_item_values = {}
        for sri_id, item_values in values_by_sri.items():
            sri_role = sri_role_map.get(sri_id)
            if not sri_role:
                continue
            for sign_item_id, val in item_values.items():
                role_item_values[(sri_role, sign_item_id)] = val

        oca_to_ee = {}
        for ee_role_id, oca_role_id in self._ee_role_id_to_oca_role_id.items():
            oca_to_ee.setdefault(oca_role_id, []).append(ee_role_id)

        ee_roles = self.env["sign.item.role"].sudo().search([])
        ee_role_name_to_id = {}
        for ee_role in ee_roles:
            names = _extract_role_names(ee_role.name)
            rname = names[0] if names else str(ee_role.name)
            ee_role_name_to_id[rname] = ee_role.id

        for tpl_item in oca_tpl.item_ids:
            field_type = tpl_item.field_id.field_type
            target_role_id = tpl_item.role_id.id
            target_role_name = tpl_item.role_id.name
            placeholder = tpl_item.placeholder or ""

            entry = {
                "id": next_id,
                "field_id": tpl_item.field_id.id,
                "field_type": field_type,
                "name": tpl_item.field_id.name,
                "role_id": target_role_id,
                "page": tpl_item.page,
                "position_x": tpl_item.position_x,
                "position_y": tpl_item.position_y,
                "width": tpl_item.width,
                "height": tpl_item.height,
                "required": tpl_item.required,
                "value": False,
                "default_value": False,
                "placeholder": placeholder,
            }

            matched_value = False

            candidate_items = ee_items_by_name.get(placeholder, [])
            candidate_ee_roles = oca_to_ee.get(target_role_id, [])
            if not candidate_ee_roles and target_role_name in ee_role_name_to_id:
                candidate_ee_roles = [ee_role_name_to_id[target_role_name]]

            for ee_role_id in candidate_ee_roles:
                for ee_item in candidate_items:
                    if ee_item.responsible_id.id != ee_role_id:
                        continue
                    val = role_item_values.get((ee_role_id, ee_item.id))
                    if val is None:
                        continue
                    if not self._is_value_compatible(field_type, val):
                        continue
                    matched_value = self._cleanup_if_signature(field_type, val)
                    if matched_value:
                        break
                if matched_value:
                    break

            if not matched_value:
                for ee_item in candidate_items:
                    for (sri_role_id, sid), val in role_item_values.items():
                        if sid != ee_item.id:
                            continue
                        if not self._is_value_compatible(field_type, val):
                            continue
                        matched_value = self._cleanup_if_signature(field_type, val)
                        if matched_value:
                            break
                    if matched_value:
                        break

            if not matched_value and field_type not in ("signature", "initial"):
                for ee_item in candidate_items:
                    for (sri_role_id, sid), val in role_item_values.items():
                        if sid != ee_item.id:
                            continue
                        if val and not str(val).startswith("data:image"):
                            matched_value = val
                            break
                    if matched_value:
                        break

            entry["value"] = matched_value
            signatory_data[next_id] = entry
            next_id += 1

        return signatory_data

    # ------------------------------------------------------------------
    # Log migration
    # ------------------------------------------------------------------

    def _migrate_logs(self):
        _logger.info("=== Migrating request logs ===")
        SignOcaReqLog = self.env["sign.oca.request.log"]
        SignOcaReq = self.env["sign.oca.request"]
        SignOcaSigner = self.env["sign.oca.request.signer"]

        ee_logs = self.env["sign.log"].search([])
        migrated = 0
        skipped = 0

        oca_req_by_name = {}
        for rec in SignOcaReq.search([]):
            oca_req_by_name[rec.name] = rec.id

        oca_signer_by_req = {}
        for s in SignOcaSigner.search([]):
            oca_signer_by_req.setdefault(s.request_id.id, []).append(s.id)

        fallback_user_id = self.env.uid
        fallback_partner_id = (
            self.env.user.partner_id.id
            or self.env.ref("base.partner_root").id
        )

        ee_req_ref_map = {}
        for req in self.env["sign.request"].with_context(active_test=False).search([]):
            ee_req_ref_map[req.id] = req.reference

        for ee_log in ee_logs:
            ee_ref = ee_req_ref_map.get(ee_log.sign_request_id.id)
            oca_req_id = oca_req_by_name.get(ee_ref) if ee_ref else None
            if not oca_req_id:
                skipped += 1
                continue

            signer_id = False
            signers_for_req = oca_signer_by_req.get(oca_req_id, [])
            if ee_log.partner_id:
                oca_signers = SignOcaSigner.browse(signers_for_req)
                match = oca_signers.filtered(
                    lambda s: s.partner_id.id == ee_log.partner_id.id
                )
                if match:
                    signer_id = match[0].id
            if not signer_id and signers_for_req:
                signer_id = signers_for_req[0]

            action = LOG_ACTION_MAP.get(ee_log.action, "create")

            try:
                SignOcaReqLog.create({
                    "uid": ee_log.user_id.id if ee_log.user_id else fallback_user_id,
                    "date": ee_log.log_date or fields.Datetime.now(),
                    "partner_id": ee_log.partner_id.id if ee_log.partner_id else fallback_partner_id,
                    "request_id": oca_req_id,
                    "signer_id": signer_id,
                    "action": action,
                    "access_token": ee_log.token or "",
                    "ip": ee_log.ip or "0.0.0.0",
                })
                migrated += 1
            except Exception as exc:
                _logger.error("Failed to migrate log id=%s: %s", ee_log.id, exc)

        _logger.info("Logs migrated: %d, skipped: %d.", migrated, skipped)

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def run(self):
        self._check_prerequisites()
        _logger.info("=== Starting sign EE -> sign_oca migration ===")

        self._ensure_default_roles()
        template_map = self._migrate_templates()
        if not template_map:
            raise UserError(_("Khong co template nao duoc migrate."))

        self._build_ee_role_id_to_oca_role_id_map()
        self._migrate_requests(template_map)
        self._migrate_logs()

        _logger.info("=== Migration finished ===")
        print("=== Migration finished ===")
        return template_map


def migrate(env):
    m = _Migrator(env)
    m.run()


def _get_shell_env():
    import inspect
    for frame_info in inspect.stack():
        frame = frame_info.frame
        env_ref = frame.f_locals.get("env")
        if env_ref is not None:
            return env_ref
    return None


def _try_auto_run():
    try:
        env_ref = _get_shell_env()
        if env_ref is not None:
            migrate(env_ref)
    except Exception as exc:
        print(f"[migrate] Error: {exc}")


_try_auto_run()
