from typing import Annotated, List
from odoo.http import request
import time
from ..schemas import CRMLeadDatas
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Path, Query
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.exceptions import UserError
import logging
import json
from datetime import date
router = APIRouter(tags=["CRM"])
_logger = logging.getLogger(__name__)

def log_api(env, state, description, input_data, function_name):
    env['th.log.api'].sudo().create({
        'state': state,
        'th_model': 'sale.order',
        'th_description': description,
        'th_input_data': str(input_data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
    })



@router.post("/api/crm/leads")
def create_crm_lead_auto(
    crm_lead_data: CRMLeadDatas,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    background_tasks: BackgroundTasks,
):
    """
    API Endpoint: Tạo cơ hội CRM.
    """
    try:
        env = fastapi.env
        if not crm_lead_data.name or not crm_lead_data.phone or not crm_lead_data.create_uid:
            raise HTTPException(status_code=400, detail="Thiêu thông tin tạo cơ hội")

        if not fastapi:
            return [{"status": "error", "response": "invalid fastapi"}]

        # Tạo partner
        partner = fastapi.env['crm.lead'].get_or_create_partner(
            crm_lead_data.name,
            crm_lead_data.phone,
            crm_lead_data.email,
            crm_lead_data.th_phone2
        )

        # Tạo lead
        result = fastapi.env['crm.lead'].create_crm_lead(crm_lead_data, partner)
        background_tasks.add_task(
            log_api, env, 'success',
            'Tạo cơ hội thành công',
            crm_lead_data,
            'create_crm_lead_auto'
        )
        return {
            "status_code": 200,
            "message": "Tạo cơ hội thành công",
            "lead_ids": result.get("lead_id", []),
            "status_dup": result.get("status_dup", [])
        }

    except Exception as e:
        env.cr.rollback()
        log_api(env, 'error', str(e), crm_lead_data, 'create_crm_lead_auto')
        # Ghi log thất bại
        return {
            "status_code": 400,
            "detail": str(e)
        }
