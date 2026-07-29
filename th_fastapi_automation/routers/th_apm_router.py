from typing import Annotated, List
from ..schemas import APMLeadDatas
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Path, Query
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.exceptions import UserError
import logging
import json
from datetime import date

router = APIRouter(tags=["APM"])
_logger = logging.getLogger(__name__)


def action_job_sale(sale_order, res_partner, product_ids, fastapi):
    sale_order.with_delay().create_lead_account_move(res_partner, product_ids, fastapi)


@router.post("/api/apmleadauto")
def create_apm_lead(
    records: APMLeadDatas,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    try:
        if not records.name or not records.phone:
            raise HTTPException(status_code=400, detail="Tên và số điện thoại là bắt buộc")

        if not fastapi:
            return [{"status": "failed", "response": "invalid fastapi"}]

        partner = fastapi.env['th.apm'].get_or_create_partner(records.name, records.phone, records.email)
        lead = fastapi.env['th.apm'].create_apm_lead_record(records, partner)

        return [{"status": "success", "response": "ok"}]

    except UserError as e:
        raise HTTPException(status_code=400, detail=str(e))

