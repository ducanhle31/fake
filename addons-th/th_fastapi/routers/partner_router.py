# -*- coding: utf-8 -*-
from typing import Annotated
import time

from fastapi import APIRouter, Depends, HTTPException, Path
from odoo.exceptions import UserError

from ..dependencies import authenticated_fastapi_endpoint
from .th_sync_router_mixin import ThSyncRouterMixin
from ..schemas import ResponseEndpoint, ThPartnerSync
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi

router = APIRouter(tags=["Partner sync"])
_th_sync_mixin = ThSyncRouterMixin()


def _th_build_partner_vals(values: dict, env) -> dict:
    """Map mã địa chỉ mới sang Many2one trước khi ghi res.partner."""
    if 'th_new_wardname_code' in values:
        ward_code = values.pop('th_new_wardname_code')
        if ward_code:
            ward = env['th.new.wardname'].search([('th_code', '=', ward_code)], limit=1)
            if not ward:
                raise UserError(f"Không tìm thấy xã/phường mới theo mã: {ward_code}")
            values['th_new_wardname_id'] = ward.id
            values['th_new_province_id'] = ward.th_new_province_id.id
        else:
            values['th_new_wardname_id'] = False

    if 'th_new_province_code' in values:
        province_code = values.pop('th_new_province_code')
        if province_code:
            province = env['res.country.state'].search([('code', '=', province_code)], limit=1)
            if not province:
                raise UserError(f"Không tìm thấy tỉnh/thành mới theo mã: {province_code}")
            values['th_new_province_id'] = province.id
            values['country_id'] = province.country_id.id
        else:
            values['th_new_province_id'] = False
            values['country_id'] = False

    if 'th_permanent_new_wardname_code' in values:
        ward_code = values.pop('th_permanent_new_wardname_code')
        if ward_code:
            ward = env['th.new.wardname'].search([('th_code', '=', ward_code)], limit=1)
            if not ward:
                raise UserError(f"Không tìm thấy xã/phường thường trú mới theo mã: {ward_code}")
            values['th_permanent_new_wardname_id'] = ward.id
            values['th_permanent_new_province_id'] = ward.th_new_province_id.id
            values['th_permanent_country_id'] = ward.th_new_province_id.country_id.id
        else:
            values['th_permanent_new_wardname_id'] = False

    if 'th_permanent_new_province_code' in values:
        province_code = values.pop('th_permanent_new_province_code')
        if province_code:
            province = env['res.country.state'].search([('code', '=', province_code)], limit=1)
            if not province:
                raise UserError(f"Không tìm thấy tỉnh/thành thường trú mới theo mã: {province_code}")
            values['th_permanent_new_province_id'] = province.id
            values['th_permanent_country_id'] = province.country_id.id
        else:
            values['th_permanent_new_province_id'] = False
            values['th_permanent_country_id'] = False

    return values


@router.put("/api/partner/{th_uuid}", response_model=ResponseEndpoint)
def th_update_partner(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    th_uuid: str = Path(..., description="th_uuid của partner cần cập nhật"),
    partner_data: ThPartnerSync = None,
):
    """Endpoint cập nhật partner theo partner.th_uuid."""
    _th_sync_mixin._th_check_auth(fastapi)
    if not partner_data:
        raise HTTPException(
            status_code=400,
            detail={"status": "error", "message": "Dữ liệu partner trống", "error_code": "400"},
        )

    return _th_sync_mixin._th_execute_update(
        fastapi,
        th_uuid,
        partner_data.model_dump(exclude_unset=True),
        'res.partner',
        'th_update_partner',
        "thông tin partner",
        time.perf_counter(),
        '/api/partner/{th_uuid}',
        build_vals_fn=_th_build_partner_vals,
    )
