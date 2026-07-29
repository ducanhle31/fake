import logging
from ..schemas import CandidateRequest
from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from fastapi import APIRouter, Depends, HTTPException
from typing import Annotated, Optional

import base64
from datetime import datetime

router = APIRouter(tags=["RCM"])
logger = logging.getLogger(__name__)





@router.post("/api/form/applicant")
def create_candidate(
        candidate_body: CandidateRequest,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    API tiếp nhận dữ liệu ứng viên từ website https://chieubinh.aum.edu.vn/
    Tự động xử lý mapping khu vực, vị trí, kênh ứng tuyển và lưu tài liệu đính kèm.
    """
    # Kiểm tra xác thực
    if not fastapi:
        raise HTTPException(status_code=403, detail="API key không hợp lệ!")
    try:
        if not candidate_body.partner_name or not candidate_body.partner_phone:
            raise HTTPException(status_code=400, detail="Thiếu thông tin bắt buộc: họ tên, số điện thoại, email")
        # Chuẩn bị dữ liệu ứng viên
        if candidate_body.job_id:
            job = fastapi.env['hr.job'].search([('id', '=', candidate_body.job_id)])
        candidate_data = {
            'partner_name': candidate_body.partner_name,
            'partner_phone': candidate_body.partner_phone,
            'email_from': candidate_body.email_from,
            'th_date_of_birth': datetime.strptime(candidate_body.th_date_of_birth,
                                                  "%d/%m/%Y").date() if candidate_body.th_date_of_birth else False,
            'th_area_id': candidate_body.th_area_id if candidate_body.th_area_id else False,
            'job_id': candidate_body.job_id if candidate_body.job_id else False,
            'th_channel_id': candidate_body.th_channel_id if candidate_body.th_channel_id else False,
            'th_cv_attachment': candidate_body.th_cv_attachment if candidate_body.th_cv_attachment else False,
            'department_id': job.department_id.id if job.department_id else False
        }

        # Tạo bản ghi ứng viên
        applicant = fastapi.env['hr.applicant'].with_context(th_from_form_api=True).create(candidate_data)
        if applicant:
            fastapi.env['th.log.api'].create({
                'state': "success",
                'th_model': 'hr.applicant',
                'th_description': "Ứng viên được tiếp nhận thành công",
                'th_input_data': str(candidate_body),
                'th_function_call': 'create_candidate',
                'is_log_fast_api': True,
            })
        return {
            "status_code": 200,
            "status": "success",
            "message": "Ứng viên được tiếp nhận thành công",
            "id_sam": applicant.id
        }
    except Exception as e:
        fastapi.env['th.log.api'].create({
            'state': "error",
            'th_model': 'hr.applicant',
            'th_description': f"Lỗi khi tiếp nhận ứng viên: {str(e)}",
            'th_input_data': str(candidate_body),
            'th_function_call': 'create_candidate',
            'is_log_fast_api': True,
        })
        return {
            "status_code": 404,
            "status": "error",
            "message": f"Lỗi khi tiếp nhận ứng viên: {str(e)}"
        }


@router.get("/api/form/areas")
def get_areas(
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    API lấy danh sách khu vực ứng tuyển
    """
    if not fastapi:
        raise HTTPException(status_code=403, detail="API key không hợp lệ!")
    
    try:
        areas = fastapi.env['th.area'].search([])
        
        data = []
        for area in areas:
            data.append({
                "id_sam": area.id,
                "name": area.name,
                "code": area.th_area_code
            })
        
        return {
            "status": "success",
            "data": data
        }
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách khu vực: {str(e)}")
        return {
            "status": "error",
            "message": f"Lỗi khi lấy danh sách khu vực: {str(e)}"
        }


@router.get("/api/form/jobs")
def get_jobs(
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    API lấy danh sách vị trí ứng tuyển
    """
    if not fastapi:
        raise HTTPException(status_code=403, detail="API key không hợp lệ!")
    
    try:
        jobs = fastapi.env['hr.job'].search([])
        
        data = []
        for job in jobs:
            data.append({
                "id_sam": job.id,
                "name": job.name,
                "department_name": job.department_id.name if job.department_id else ""
            })
        
        return {
            "status": "success",
            "data": data
        }
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách vị trí ứng tuyển: {str(e)}")
        return {
            "status": "error",
            "message": f"Lỗi khi lấy danh sách vị trí ứng tuyển: {str(e)}"
        }


@router.get("/api/form/channels")
def get_channels(
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    API lấy danh sách kênh ứng tuyển
    """
    if not fastapi:
        raise HTTPException(status_code=403, detail="API key không hợp lệ!")
    
    try:
        channels = fastapi.env['th.channel.conf'].search([])
        
        data = []
        for channel in channels:
            data.append({
                "id_sam": channel.id,
                "name": channel.name,
                "code": channel.th_channel_code
            })
        
        return {
            "status": "success",
            "data": data
        }
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách kênh ứng tuyển: {str(e)}")
        return {
            "status": "error",
            "message": f"Lỗi khi lấy danh sách kênh ứng tuyển: {str(e)}"
        }
