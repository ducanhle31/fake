# -*- coding: utf-8 -*-
from typing import Any, Dict, Optional
import logging

_logger = logging.getLogger(__name__)


class ThPartnerRouterMixin:
    """Mixin dùng chung để tìm / tạo partner và bind vào payload."""

    def _th_normalize_phone(self, phone: Optional[str]) -> Optional[str]:
        """Giữ nguyên số điện thoại nhận được từ hệ thống nguồn."""
        if phone is None:
            return False
        return phone

    def _th_find_partner_by_uuid(self, env, partner_uuid: Optional[str] = None):
        """Tìm partner theo UUID trước khi dùng các tiêu chí dự phòng."""
        if not partner_uuid:
            return env["res.partner"]
        return env["res.partner"].sudo().search(
            [("th_uuid", "=", partner_uuid)], limit=1
        )

    def _th_get_module_filter(
        self,
        env,
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
    ):
        """Lấy cấu hình filter theo module nếu có truyền tham số."""
        if not module_xmlid or not check_module_param:
            return None, False

        module = env.ref(module_xmlid, raise_if_not_found=False)
        check_module = env["ir.config_parameter"].sudo().get_param(check_module_param)
        return module, bool(check_module)

    def _th_build_partner_phone_domain(
        self,
        phone: Optional[str],
        module=None,
        check_module: bool = False,
    ):
        """Domain tìm partner theo phone / th_phone2."""
        if not phone:
            return []

        domain = ["|", ("phone", "=", phone), ("th_phone2", "=", phone)]
        if check_module and module:
            domain.append(("th_module_ids", "in", module.ids))
        return domain

    def _th_build_partner_email_domain(
        self,
        email: Optional[str],
        module=None,
        check_module: bool = False,
    ):
        """Domain tìm partner theo email."""
        if not email:
            return []

        domain = [("email", "=", email)]
        if check_module and module:
            domain.append(("th_module_ids", "in", module.ids))
        return domain

    def _th_find_partner_by_phone(
        self,
        env,
        phone: Optional[str],
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
    ):
        """Tìm partner theo số điện thoại."""
        phone = self._th_normalize_phone(phone)
        if not phone:
            return env["res.partner"]

        module, check_module = self._th_get_module_filter(
            env, module_xmlid, check_module_param
        )
        domain = self._th_build_partner_phone_domain(phone, module, check_module)
        return env["res.partner"].sudo().search(domain, limit=1)

    def _th_find_partner_by_email(
        self,
        env,
        email: Optional[str],
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
    ):
        """Tìm partner theo email."""
        if not email:
            return env["res.partner"]

        module, check_module = self._th_get_module_filter(
            env, module_xmlid, check_module_param
        )
        domain = self._th_build_partner_email_domain(email, module, check_module)
        return env["res.partner"].sudo().search(domain, limit=1)

    def _th_find_partner(
        self,
        env,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
    ):
        """Ưu tiên tìm theo phone, sau đó email."""
        partner = self._th_find_partner_by_phone(
            env, phone, module_xmlid, check_module_param
        )
        if partner:
            return partner

        return self._th_find_partner_by_email(
            env, email, module_xmlid, check_module_param
        )

    def _th_prepare_partner_vals(
        self,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        extra_vals: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Build vals tạo partner."""
        vals = {
            "name": name or email or phone or "MỚI",
            "phone": self._th_normalize_phone(phone),
            "email": email or False,
            "th_check_module": True,
        }
        if extra_vals:
            vals.update(extra_vals)
        return vals

    def _th_create_partner(
        self,
        env,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        extra_vals: Optional[Dict[str, Any]] = None,
    ):
        """Tạo partner mới."""
        vals = self._th_prepare_partner_vals(
            name=name,
            phone=phone,
            email=email,
            extra_vals=extra_vals,
        )
        return env["res.partner"].with_context(th_sync=True).create(vals)

    def _th_get_or_create_partner(
        self,
        env,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        extra_vals: Optional[Dict[str, Any]] = None,
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
        partner_uuid: Optional[str] = None,
    ):
        """Lấy partner nếu đã tồn tại, chưa có thì tạo mới."""
        partner = self._th_find_partner_by_uuid(env, partner_uuid)
        if not partner:
            partner = self._th_find_partner(
                env=env,
                phone=phone,
                email=email,
                module_xmlid=module_xmlid,
                check_module_param=check_module_param,
            )
        if partner:
            if partner_uuid and not partner.th_uuid:
                partner.with_context(th_sync=True).write({"th_uuid": partner_uuid})
            return partner

        create_vals = extra_vals.copy() if extra_vals else {}
        if partner_uuid:
            create_vals["th_uuid"] = partner_uuid

        return self._th_create_partner(
            env=env,
            name=name,
            phone=phone,
            email=email,
            extra_vals=create_vals,
        )

    def _th_bind_partner_uuid_to_item(
        self,
        env,
        item,
        name_field: str = "name",
        phone_field: str = "phone",
        email_field: str = "email_from",
        partner_field: str = "partner_id",
        partner_uuid_field: Optional[str] = None,
        module_xmlid: Optional[str] = None,
        check_module_param: Optional[str] = None,
        extra_partner_vals: Optional[Dict[str, Any]] = None,
    ):
        """Bind partner_id = partner.th_uuid vào object payload."""
        name = getattr(item, name_field, None)
        phone = getattr(item, phone_field, None)
        email = getattr(item, email_field, None)
        partner_uuid = getattr(item, partner_uuid_field or partner_field, None)

        partner = self._th_get_or_create_partner(
            env=env,
            name=name,
            phone=phone,
            email=email,
            extra_vals=extra_partner_vals,
            module_xmlid=module_xmlid,
            check_module_param=check_module_param,
            partner_uuid=partner_uuid,
        )

        setattr(item, partner_field, partner.th_uuid)
        return item
