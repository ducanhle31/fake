import logging

from typing import Annotated
from odoo.http import request
from ..schemas import PartnerData
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["SRM"])


def write_log(message: str):
    _logger.info('%s', message)


@router.get("/{item_id}")
async def get_partners(fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)], env: Annotated[Environment, Depends(odoo_env)], item_id: str):
    if fastapi:
        student = env['th.student'].th_get_student(item_id)
        partner_id = student.th_partner_id
        return {
            'name': partner_id.name,
            'phone': partner_id.phone,
            'email': partner_id.email,
            'birthday': str(partner_id.th_birthday.strftime("%d/%m/%Y") if partner_id.th_birthday else ''),
            'student_code': student.th_student_code,
            'acceptance': student.th_acceptance,
            'major': student.th_major_id.name,
            'class': student.th_class,
            'fee_status': "Chưa hoàn thành" if student.th_fee_status == "undone" else "Hoàn thành",
            'gender': 'Nam' if student.th_gender == 'male' else 'Nữ' if student.th_gender == 'female' else 'Khác' if student.th_gender else '',
            'place_of_birth': partner_id.th_place_of_birth_id.name,
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!"
        )
