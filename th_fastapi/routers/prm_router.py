from typing import Annotated
import time

from odoo.exceptions import UserError, ValidationError
from ..schemas import PrmAffiliateDatas
from fastapi import APIRouter, Depends, HTTPException, status
from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi

router = APIRouter(tags=["PRM"])


def write_log(fastapi_obj, data: object,record_id: object ,state: str, duration: str, function_name: str = None, description: str = None):
    """Ghi log API call"""
    fastapi_obj.env['th.log.api'].create({
        'state': state,
        'th_model': 'prm.lead',
        'th_description': description,
        'th_input_data': str(data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
        'th_fastapi_endpoint_id': fastapi_obj.id,
        'th_time_response': duration,
        'th_record_id': record_id,
    })


@router.post("/api/prmlead/register")
def register_affiliate_prm_lead(
    request_data: PrmAffiliateDatas,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    """
    Endpoint tạo PRM Lead cho đăng ký affiliate
    """
    start = time.perf_counter()
    request_data = request_data.model_dump(exclude_none=True, exclude_unset=True)
    try:
        if not fastapi:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Không xác thực được endpoint")
        
        #Tìm ownership unit theo mã cooperate
        ownership = fastapi.env['th.ownership.unit'].sudo().search([('th_code', '=', request_data['cooperate'])], limit=1)
        if not ownership:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy đơn vị sở hữu"
            )
        
        #Tìm hoặc tạo partner
        partner = fastapi.env['res.partner'].sudo().search([
            ('phone', '=', request_data['phone'].strip())
        ], limit=1)
        
        if not partner:
            partner_vals = {
                'name': request_data['username'].strip(),
                'email': request_data['email'].strip(),
                'phone': request_data['phone'].strip(),
                'th_module_ids': [(4, fastapi.env.ref('th_setup_parameters.th_prm_module').id)]
            }
            partner = fastapi.env['res.partner'].sudo().create(partner_vals)
        
        # Kiểm tra PRM Lead đã tồn tại
        existing_lead = fastapi.env['prm.lead'].sudo().search([
            ('th_ownership_unit_id', '=', ownership.id),
            ('th_partner_id', '=', partner.id)
        ], limit=1)
        
        if existing_lead:
            duration = str(round(time.perf_counter() - start, 4))
            write_log(
                fastapi, 
                request_data, 
                'error', 
                duration, 
                'api/prmlead/register',
                'Lead đã tồn tại'
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bạn đã đăng ký làm cộng tác viên rồi!"
            )
        
        # Tạo PRM Lead mới
        prm_lead_vals = {
            'th_partner_id': partner.id,
            'th_ownership_unit_id': ownership.id,
        }
        
        # Gọi hàm create của model prm.lead
        prm_lead = fastapi.env['prm.lead'].sudo().create(prm_lead_vals)
        
        # Log thành công
        duration = str(round(time.perf_counter() - start, 4))
        write_log(
            fastapi,
            request_data,
            prm_lead.id,
            'success',
            duration,
            'api/prmlead/register',
            f'Tạo PRM Lead thành công - ID: {prm_lead.id}'
        )
        
        return {
            "status": "success",
            "message": "Đăng ký cộng tác viên thành công!",
            "prm_lead_id": prm_lead.id,
            "partner_id": partner.id
        }
        
    except HTTPException:
        raise
    except (ValidationError, UserError) as e:
        duration = str(round(time.perf_counter() - start, 4))
        error_type = type(e).__name__
        write_log(
            fastapi,
            request_data,
            None,
            'error',
            duration,
            'api/prmlead/register',
            f'{error_type}: {str(e)}'
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        duration = str(round(time.perf_counter() - start, 4))
        write_log(
            fastapi,
            request_data if request_data else {},
            'error',
            duration,
            'api/prmlead/register',
            f'Exception: {str(e)}'
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Lỗi hệ thống: {str(e)}"
        )
