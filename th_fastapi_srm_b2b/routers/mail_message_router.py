# -*- coding: utf-8 -*-
from typing import Annotated, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Path
from ..dependencies import authenticated_fastapi_endpoint
from ..schemas import ResponseEndpoint, MailMessageDatas
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time
import logging

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["Mail Message"])


def _write_log(fastapi, data: object, state: str, duration: str, function_name: str = None, description: str = None):
    """
    Ghi log đồng bộ vào th.log.api
    """
    fastapi.env['th.log.api'].create({
        'state': state,
        'th_model': 'mail.message',
        'th_description': description,
        'th_input_data': str(data),
        'th_function_call': function_name,
    })


def _check_id_exists(env, model_name: str, record_id: Optional[int]) -> bool:
    """
    Kiểm tra ID có tồn tại trên model đích hay không.
    """
    if not record_id:
        return False
    # sudo browse kiểm tra id của bản ghi tồn tại không
    return bool(env[model_name].sudo().browse(record_id))


def _build_mail_message_vals(values: dict, env) -> dict:
    """
    Chuẩn bị dữ liệu mail.message + tự động resolve res_id từ th_uuid.
    """
    foreign_mapping = {
        'author_id': 'res.users',
    }

    for field_name, model_name in foreign_mapping.items():
        if field_name not in values:
            continue
        incoming_id = values.get(field_name)
        if _check_id_exists(env, model_name, incoming_id):
            values[field_name] = incoming_id
        else:
            values[field_name] = False

    # === PHẦN MỚI: ƯU TIÊN DÙNG th_uuid ===
    th_uuid = values.pop('th_uuid', None)  # lấy ra để xử lý
    if th_uuid:
        # sudo tìm sinh viên qua uuid
        student = env['th.student'].sudo().search([('th_uuid', '=', th_uuid)], limit=1)
        if student:
            values['model'] = 'th.student'
            values['res_id'] = student.id
        else:
            values['res_id'] = False
            values['model'] = 'th.student'  # vẫn ghi để biết

    # Nếu không có th_uuid thì giữ nguyên res_id/model như cũ
    elif 'res_id' in values and 'model' not in values:
        values['model'] = 'th.student'  # mặc định cho sinh viên

    return values
@router.post("/api/mail_messages", response_model=List[ResponseEndpoint])
def sync_mail_messages(
    mail_messages: List[MailMessageDatas],
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    POST: Tạo mới mail message (ưu tiên th_student_uuid → tự resolve res_id)
    """

    results: List[ResponseEndpoint] = []

    if not fastapi:
        raise HTTPException(status_code=401, detail={"status": "error", "message": "Xác thực không thành công", "error_code": "AUTHENTICATION_FAILED"})

    if not mail_messages:
        raise HTTPException(status_code=400, detail={"status": "error", "message": "Danh sách mail message trống", "error_code": "EMPTY_REQUEST_DATA"})

    for mail_msg in mail_messages:
        start_time = time.perf_counter()
        values = mail_msg.model_dump(exclude_none=True, exclude_unset=True)
        try:
            vals = _build_mail_message_vals(values, fastapi.env)

            # sudo để tạo mail mesage từ api ngoài
            message_rec = fastapi.env['mail.message'].with_context(th_sync=True).sudo().create(vals)

            duration = str(round(time.perf_counter() - start_time, 4))
            action_msg = f"Tạo mail message cho sinh viên th_uuid={values.get('th_student_uuid')} (id={message_rec.id}) thành công"
            _write_log(fastapi, values, 'success', duration, 'sync_mail_messages', action_msg)

            results.append(ResponseEndpoint(
                status='success',
                message=action_msg,
                data={'id': message_rec.id, 'th_student_uuid': values.get('th_student_uuid'), 'processing_time': duration}
            ))

        except Exception as e:
            duration = str(round(time.perf_counter() - start_time, 4))
            _logger.error("Lỗi tạo mail message: %s", str(e))
            _write_log(fastapi, values, 'error', duration, 'sync_mail_messages', f"Lỗi hệ thống: {str(e)}")
            fastapi.env.cr.rollback()
            results.append(ResponseEndpoint(status='error', message=f"Lỗi hệ thống: {str(e)}", error_code='SYSTEM_ERROR'))

    return results


@router.put("/api/mail_messages/{message_id}", response_model=ResponseEndpoint)
def update_mail_message(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    message_id: int = Path(..., description="ID của mail.message trong Odoo (lấy từ POST trước đó)"),
    mail_data: MailMessageDatas = None,
):
    """
    PUT: Cập nhật mail message theo ID Odoo
    - Có thể gửi th_student_uuid để đổi sang sinh viên khác
    """
    start_time = time.perf_counter()
    if not fastapi or not mail_data:
        raise HTTPException(status_code=400, detail={"status": "error", "message": "Dữ liệu trống", "error_code": "EMPTY_REQUEST_DATA"})

    values = mail_data.model_dump(exclude_none=True, exclude_unset=True)
    try:
        vals = _build_mail_message_vals(values, fastapi.env)

        # sudo để lấy id mail message sửa
        message = fastapi.env['mail.message'].sudo().browse(message_id)
        if not message:
            raise HTTPException(status_code=404, detail={"status": "error", "message": f"Không tìm thấy mail message ID {message_id}", "error_code": "MAIL_MESSAGE_NOT_FOUND"})

        #sửa mail message
        message.with_context(th_sync=True).sudo().write(vals)

        duration = str(round(time.perf_counter() - start_time, 4))
        _write_log(fastapi, values, 'success', duration, 'update_mail_message', f"Cập nhật mail message ID {message_id} thành công")
        return ResponseEndpoint(status='success', message="Cập nhật mail message thành công", data={'id': message_id, 'processing_time': duration})

    except HTTPException:
        raise
    except Exception as e:
        duration = str(round(time.perf_counter() - start_time, 4))
        _write_log(fastapi, values, 'error', duration, 'update_mail_message', f"Lỗi hệ thống: {str(e)}")
        fastapi.env.cr.rollback()
        raise HTTPException(status_code=500, detail={"status": "error", "message": f"Lỗi hệ thống: {str(e)}", "error_code": "SYSTEM_ERROR"})


@router.delete("/api/mail_messages/{message_id}", response_model=ResponseEndpoint)
def delete_mail_message(
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    message_id: int = Path(..., description="ID của mail.message trong Odoo"),
):
    """
    DELETE: Xóa mail message theo ID Odoo
    """
    start_time = time.perf_counter()
    if not fastapi:
        raise HTTPException(status_code=401, detail={"status": "error", "message": "Xác thực không thành công", "error_code": "AUTHENTICATION_FAILED"})

    try:
        # sudo để lấy id mail message
        message = fastapi.env['mail.message'].sudo().browse(message_id)
        if not message:
            raise HTTPException(status_code=404, detail={"status": "error", "message": f"Không tìm thấy mail message ID {message_id}", "error_code": "MAIL_MESSAGE_NOT_FOUND"})

        # xóa mail message
        message.with_context(th_sync=True).sudo().unlink()

        duration = str(round(time.perf_counter() - start_time, 4))
        _write_log(fastapi, {'message_id': message_id}, 'success', duration, 'delete_mail_message', f"Xóa mail message ID {message_id} thành công")
        return ResponseEndpoint(status='success', message=f"Xóa mail message ID {message_id} thành công", data={'id': message_id, 'processing_time': duration})

    except Exception as e:
        duration = str(round(time.perf_counter() - start_time, 4))
        _write_log(fastapi, {'message_id': message_id}, 'error', duration, 'delete_mail_message', f"Lỗi hệ thống: {str(e)}")
        fastapi.env.cr.rollback()
        raise HTTPException(status_code=500, detail={"status": "error", "message": f"Lỗi hệ thống: {str(e)}", "error_code": "SYSTEM_ERROR"})
