# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).
from typing import Annotated, Any, List

from a2wsgi import ASGIMiddleware

from odoo import _, api, fields, models, tools
from odoo.api import Environment
from odoo.exceptions import ValidationError


from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import APIKeyHeader

from ..dependencies import (odoo_env, fastapi_endpoint_impl)
from ..routers import sale_order_router, th_apm_router, th_crm_router
from fastapi.middleware.cors import CORSMiddleware
from .. import dependencies


class FastapiEndpoint(models.Model):
    _name = "fastapi.endpoint"
    _inherit = ["fastapi.endpoint", "th.intermediate.table"]

    app = fields.Selection(selection_add=[('ec_v1', 'EC V1')], ondelete={"ec_v1": "cascade"})

    def _get_fastapi_routers(self) -> List[APIRouter]:
        # Trả về router đã định tuyến theo trường "app" được cấu hình
        if self.app == 'ec_v1':
            return [sale_order_router, th_apm_router, th_crm_router]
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
        # Kiểm tra lại xem router có sử dụng phương thức bảo mật không (api_key)
        if self.app in ['ec_v1']:
            auth_fast_endpoint = (
                th_api_key_based
            )
            app.dependency_overrides[
                fastapi_endpoint_impl
            ] = auth_fast_endpoint
        return app

    def _get_fastapi_app_dependencies(self) -> List[Depends]:
        """Return the dependencies to use for the fastapi app."""
        # Thêm head chứa lang và api key (trong phần hướng dẫn sử dụng)
        return [Depends(dependencies.accept_language), Depends(dependencies.accept_api_key)]


def th_api_key_based(
        api_key: Annotated[
            str, Depends(APIKeyHeader(name="api-key", description="In this demo, you can use a user's login as api key.")),
        ],
        request: Request,
        env: Annotated[Environment, Depends(odoo_env)],
) -> FastapiEndpoint:
    """
    api key của chính api đang được gọi vào đó
    """
    # Get the first part
    parts = [part for part in request.url.path.split('/') if part]
    first_part = '/' + parts[0] if parts else None

    # Kiểm tra xem api và root path có trên cùng 1 endpoint hay không
    th_api_key = (env["fastapi.endpoint"].sudo().search([("th_api_key", "=", api_key), ('root_path', '=', first_part)], limit=1))
    if not th_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect API Key"
        )
    return th_api_key.with_context(th_api_key=api_key)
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

