# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).

from typing import List, Annotated
from odoo import fields, models
from fastapi import APIRouter, Request, Depends, HTTPException, status
from ..routers import vcb_payment_oauth02_router, vcb_payment_router
from ..dependencies import fastapi_endpoint_impl, odoo_env
from odoo.api import Environment
from ..utils.logging import log_api_result

class FastapiEndpoint(models.Model):
    _name = "fastapi.endpoint"
    _inherit = ["fastapi.endpoint"]

    # th_auth_method = fields.Selection([("api_key", "Api Key"), ("auth", "Auth 02")], string="Loại bảo mật")
    # th_api_key = fields.Char(string="API Key")
    app = fields.Selection(
        selection_add=[("payment_vcb", "Payment Vietcombank")],
        ondelete={"payment_vcb": "cascade"},
    )

    def _get_fastapi_routers(self) -> List[APIRouter]:
        # Trả về router đã định tuyến theo trường "app" được cấu hình
        if self.app == "payment_vcb":
            return [vcb_payment_oauth02_router, vcb_payment_router]
        return super()._get_fastapi_routers()

    def _get_app(self):
        # self.clear_caches()
        app = super()._get_app()
        # Gán FastAPI Endpoint hiện tại
        if self.app in ["payment_vcb"]:
            app.dependency_overrides[fastapi_endpoint_impl] = resolve_fastapi_endpoint
        return app


def resolve_fastapi_endpoint(
    request: Request,
    env: Annotated[Environment, Depends(odoo_env)],
) -> FastapiEndpoint:

    fastapi_endpoint = env["fastapi.endpoint"].sudo()

    # Tách path, ví dụ: /v1/crm1/demo → ["v1","crm1","demo"]
    path_parts = request.url.path.strip("/").split("/")

    # Sinh ra các root path có thể có, từ dài đến ngắn
    # Ví dụ: ['/v1/crm1/demo', '/v1/crm1', '/v1']
    possible_paths = [
        "/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 0, -1)
    ]

    rs = None
    for path in possible_paths:
        rs = fastapi_endpoint.search([("root_path", "=", path)], limit=1)
        if rs:
            return rs

    # Ghi log lỗi
    log_api_result(
        db_name=env.cr.dbname,
        success=False,
        message="Lỗi hệ thống: Không tìm thấy FastAPI theo đường dẫn Root Path đã cấu hình!",
        function_call="resolve_fastapi_endpoint",
    )
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={
            "error": "server_error",
            "error_description": "Đã xảy ra lỗi không mong muốn. Vui lòng liên hệ với Admin!",
        }
    )
