# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).


from odoo.api import Environment
from typing import Annotated, Any, List
from fastapi.security import APIKeyHeader, OAuth2, OAuth2PasswordBearer
from odoo import _, api, fields, models, tools
from odoo.exceptions import ValidationError
from ..dependencies import (odoo_env, fastapi_endpoint_impl, basic_auth_user)
from fastapi import APIRouter, Depends, HTTPException, status, Request
from ..routers import srm_b2c_router, crm_router, apm_router, auth_02, prm_router, partner_router,mail_message_router
from .. import dependencies
from ..middleware.th_fastapi_docs import OdooDocsAuthMiddleware


class FastapiEndpoint(models.Model):
    _name = "fastapi.endpoint"
    _inherit = ["fastapi.endpoint"]

    th_log_api_ids = fields.One2many('th.log.api', 'th_fastapi_endpoint_id')
    th_auth_method = fields.Selection([
        ("api_key", "Api Key"),
        ("basic_auth", "Basic Auth"),
        ("auth_02", "Auth 02"),
    ], string="Auth method", default="api_key")
    th_api_key = fields.Char(string="API Key")
    app = fields.Selection(selection_add=[('v1', 'B2B V1'), ('auth', 'Auth')], ondelete={"v1": "cascade", "auth": "cascade"})

    @api.constrains('root_path')
    def th_constraint_root_path(self):
        for rec in self:
            if any(self.search([('root_path', '=', rec.root_path), ('id', '!=', rec.id)]) for rec in self):
                raise ValidationError(_('Đường dẫn gốc (Root Path) đã tồn tại, vui lòng chọn đường dẫn khác.'))

    def _get_fastapi_routers(self) -> List[APIRouter]:
        # Trả về router đã định tuyến theo trường "app" được cấu hình
        if self.app == 'auth':
            return [auth_02]
        if self.app == 'v1':
            return [srm_b2c_router, crm_router, apm_router, prm_router, partner_router,mail_message_router.router]
        return super()._get_fastapi_routers()

    @api.model
    def _fastapi_app_fields(self) -> List[str]:
        field = super()._fastapi_app_fields()
        # Khi thêm 1 trường mới thì phải thêm ở đây(theo hướng dẫn của fastapi)
        field.append("th_auth_method")
        return field

    def _get_app(self):
        # self.clear_caches()
        app = super()._get_app()

        # Chặn tài liệu FastAPI nếu chưa login Odoo
        app.add_middleware(OdooDocsAuthMiddleware)

        # Đọc phương thức bảo mật trong cấu hình FastAPI app
        if self.th_auth_method == 'api_key':
            app.dependency_overrides[fastapi_endpoint_impl] = th_api_key_based
        elif self.th_auth_method == "basic_auth":
            app.dependency_overrides[fastapi_endpoint_impl] = basic_auth_user
        return app

    def _get_fastapi_app_dependencies(self) -> List[Depends]:
        """Return the dependencies to use for the fastapi app."""
        # Thêm head chứa lang và api key (trong phần hướng dẫn sử dụng)
        th_dependencies = []
        if self.th_auth_method == 'api_key':
            th_dependencies.append(Depends(dependencies.accept_api_key))
        return th_dependencies


def th_api_key_based(
    api_key: Annotated[str, Depends(APIKeyHeader(name="api-key", description="api key"))],
    request: Request,
    env: Annotated[Environment, Depends(odoo_env)],
) -> FastapiEndpoint:
    """
    Xác thực api key theo endpoint.
    """
    fastapi_endpoint = env["fastapi.endpoint"].sudo()

    # tách path, ví dụ: /v1/crm1/demo → ["v1","crm1","demo"]
    path_parts = request.url.path.strip("/").split("/")

    # Sinh ra các root path có thể có, từ dài đến ngắn
    possible_paths = ["/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 0, -1)]
    # ví dụ: ['/v1/crm1/demo', '/v1/crm1', '/v1']

    root_path = None
    for path in possible_paths:
        rec = fastapi_endpoint.search([("root_path", "=", path)], limit=1)
        if rec:
            root_path = path
            break

    domain = [("th_api_key", "=", api_key)]
    if root_path:
        domain.append(("root_path", "=", root_path))

    th_api_key = fastapi_endpoint.search(domain, limit=1)

    if not th_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Incorrect API Key or root_path (got root_path={root_path})",
        )

    return th_api_key.with_context(th_api_key=api_key)

