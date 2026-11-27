from typing import List
from odoo import models
from fastapi import APIRouter
from ..routers import onepay_router


class FastapiEndpoint(models.Model):
    _name = "fastapi.endpoint"
    _inherit = ["fastapi.endpoint", "th.intermediate.table"]

    def _get_fastapi_routers(self) -> List[APIRouter]:
        # Trả về router đã định tuyến theo trường "app" được cấu hình
        routers = super()._get_fastapi_routers()
        if self.app == "payment":
            routers.append(onepay_router)
        return routers


