import re

from fastapi import APIRouter
from fastapi import Depends, Header, HTTPException, Query, status, Request

from typing import Annotated

from unidecode import unidecode

from ..dependencies import odoo_env
from ..schemas import (
    BillInfoRsType,
    PayloadBillinfoRs,
    BillType,
    AddnlFieldType,
    BillInfoRqType,
    ContextRsType,
    PayloadBillPaymentRq,
    BillPaymentRqType,
    BillPaymentRsType,
    BillTypeRs,
    PayloadBillPaymentRs,
)

from odoo.addons.fastapi.models import FastapiEndpoint as ThFastAPI
from odoo.api import Environment

from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import json
import uuid
import traceback
import time
from datetime import datetime, timedelta, timezone

from ..utils.logging import log_api_result
from ..utils.va_number import get_th_reference_invoice
from ..services.signature import rsa_sign, rsa_verify
from ..utils.vcb_timeout import set_vcb_db_timeout, reset_db_after_timeout
from ..utils.sanitize import sanitize_for_log
import psycopg2

router = APIRouter(tags=["vcb_payment_router"])

# Hàm làm sạch tên, loại bỏ ký tự đặc biệt để tránh lỗi khi xử lý
def sanitize_name(name):
    return re.sub(r'[^A-Za-z0-9 ]+', '', unidecode(name or '')).strip() or "Unknown"

# Hàm tạo data để ký trong trường hợp request
def build_data_signature_request(
    channel_id: str, channel_rel_number: str, secret_key: str
) -> str:
    return f"{channel_id}|{channel_rel_number}|{secret_key}"


# Hàm tạo data để ký trong trường hợp response
def build_data_signature_response(
    channel_id: str, channel_rel_number: str, response_msg_id: str, secret_key: str
) -> str:
    return f"{channel_id}|{channel_rel_number}|{response_msg_id}|{secret_key}"


# Endpoint truy vấn tài khoản định danh
@router.post("/api/VCBPayment/Inquiry", response_model=BillInfoRsType)
async def vcb_payment_inquiry(
    authorization: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    env: Annotated[Environment, Depends(odoo_env)],
    request: Request,
    bill_info_type: BillInfoRqType,
):
    function_name = "vcb_payment_inquiry"
    start = time.perf_counter()
    dbname = env.cr.dbname

    # Lưu để except vẫn dùng được (tránh UnboundLocalError)
    fastapi = None
    data = {}
    context_rs = None
    signature_rs = None
    payload_rs = None
    response_result = None

    # ---- Log helper: an toàn khi fastapi=None ----
    def _log(fastapi_rec, payload, ok: bool, message: str):
        log_api_result(
            dbname,
            fastapi_rec.id if fastapi_rec else False,
            fastapi_rec.name if fastapi_rec else False,
            payload or {},
            ok,
            message,
            function_name,
            time.perf_counter() - start,
        )

    try:
        # Timeout DB cho Inquiry: 5s
        set_vcb_db_timeout(env, 5000)
        # ==========================
        # 1) LẤY CONFIG PGW TRƯỚC
        # ==========================
        # Lý do: cần private key và secret key để ký signature_rs cho mọi response_result phía sau.
        pgw_vcb = (
            env["th.payment.gateway"]
            .sudo()
            .search([("th_payment_gateway", "=", "vcb")], limit=1)
        )
        if not pgw_vcb:
            _log(
                fastapi_rec=fastapi,
                payload=data,
                ok=False,
                message="Lỗi hệ thống: Không tìm thấy cổng thanh toán Vietcombank!",
            )
            # Không có secret key để tạo chữ ký => phải raise 500
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": "server_error",
                    "error_description": "Đã xảy ra lỗi không mong muốn. Vui lòng liên hệ với Admin!",
                },
            )

        # ===================
        # 2) PARSE REQUEST
        # ===================
        data = bill_info_type.model_dump() or {}
        context_rq = data.get("context") or {}
        payload_rq = data.get("payload") or {}

        # Lấy các thông tin sử dụng trong context response
        channelId = context_rq.get("channelId")
        channelRefNumber = context_rq.get("channelRefNumber")
        requestDateTime = context_rq.get("requestDateTime")
        responseMsgId = uuid.uuid4().hex
        secret_key_vcb = pgw_vcb.th_secret_key_vcb or ""
        va_number = payload_rq.get("customerCode")

        # Context response dùng chung
        context_rs = ContextRsType(
            channelId=channelId,
            channelRefNumber=channelRefNumber,
            requestDateTime=requestDateTime,
            responseMsgId=responseMsgId,
            status="FAILURE",
            errorCode=0,
        )

        # Chữ ký response dùng chung
        data_signature_rs = build_data_signature_response(
            channelId, channelRefNumber, responseMsgId, secret_key_vcb
        )
        signature_rs = rsa_sign(pgw_vcb.th_private_key or "", data_signature_rs)

        # Payload response dùng chung
        payload_rs = PayloadBillinfoRs(customerCode=va_number)

        # Hàm trả về kết quả dùng chung
        def response_result(
            err_code: int,
            status: str,
            *,
            partner_msg: str | None = None,
            log_msg: str | None = None,
        ):
            # Ghi log
            is_ok = err_code == 0
            _log(
                fastapi_rec=fastapi,
                payload=data,
                ok=is_ok,
                message=log_msg or partner_msg or "",
            )

            # Cập nhật lại context response
            context_rs.status = status
            context_rs.errorCode = err_code
            if err_code != 0:
                context_rs.errorMessage = partner_msg
            else:
                context_rs.errorMessage = None

            # Trả về kết quả
            return JSONResponse(
                status_code=200,
                content=BillInfoRsType(
                    context=context_rs, payload=payload_rs, signature=signature_rs
                ).model_dump(exclude_none=True),
            )

        # ==========================
        # 3) TÌM FASTAPI ENDPOINT
        # ==========================
        fastapi_endpoint = env["fastapi.endpoint"].sudo()

        path_parts = request.url.path.strip("/").split("/")
        possible_paths = [
            "/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 0, -1)
        ]

        for path in possible_paths:
            fastapi = fastapi_endpoint.search([("root_path", "=", path)], limit=1)
            if fastapi:
                break

        if not fastapi:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg="Lỗi hệ thống: Không tìm thấy FastAPI theo root_path cấu hình!",
            )

        # ========================
        # 4) KIỂM TRA OAUTH 2.0
        # ========================
        access = (
            env["th.access.auth"]
            .sudo()
            .search([("th_fastapi_ids", "=", fastapi.id)], limit=1)
        )
        if not access:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg="Lỗi hệ thống: Không tìm thấy cấu hình Oauth 2.0!",
            )

        # ==============================
        # 5) VERIFY SIGNATURE REQUEST
        # ==============================
        signature_rq = data.get("signature")
        data_signature_rq = build_data_signature_request(
            channelId, channelRefNumber, secret_key_vcb
        )
        public_key_vcb = pgw_vcb.th_public_key_vcb or ""

        if not rsa_verify(public_key_vcb, data_signature_rq, signature_rq):
            return response_result(
                err_code=15,
                status="FAILURE",
                partner_msg="INVALID_SIGNATURE_PARTNER (Chữ ký đối tác không hợp lệ)",
                log_msg="INVALID_SIGNATURE_PARTNER (Chữ ký đối tác không hợp lệ)",
            )

        # ==================
        # 6) VERIFY TOKEN
        # ==================
        access_token = (
            authorization.credentials
        )  # HTTPBearer đảm bảo có header (nếu thiếu sẽ 403 trước khi vào endpoint)
        if access.th_token != access_token:
            return response_result(
                err_code=16,
                status="FAILURE",
                partner_msg="INVALID_TOKEN (Mã Token không hợp lệ)",
                log_msg="INVALID_TOKEN (Mã Token không hợp lệ)",
            )

        # Nếu th_expires_at là naive UTC (thường trong Odoo), dùng utcnow() để so
        if (
            access.th_expires_at
            and datetime.now(timezone.utc).replace(tzinfo=None) > access.th_expires_at
        ):
            return response_result(
                err_code=19,
                status="FAILURE",
                partner_msg="TOKEN_EXPIRED (Mã Token hết hạn)",
                log_msg="TOKEN_EXPIRED (Mã Token hết hạn)",
            )

        # =================================
        # 7) VALIDATE CÁC TRƯỜNG REQUEST
        # =================================
        providerId_rq = payload_rq.get("providerId")
        serviceId_rq = payload_rq.get("serviceId")
        th_provider_id = pgw_vcb.th_provider_id or ""
        th_service_id = pgw_vcb.th_service_id or ""
        # Kiểm tra mã nhà cung cấp và mã dịch vụ
        if providerId_rq != th_provider_id:
            return response_result(
                err_code=21,
                status="FAILURE",
                partner_msg="FIELD_VALUE_ERROR (Sai mã nhà cung cấp)",
                log_msg="FIELD_VALUE_ERROR (Sai mã nhà cung cấp)",
            )
        if serviceId_rq != th_service_id:
            return response_result(
                err_code=21,
                status="FAILURE",
                partner_msg="FIELD_VALUE_ERROR (Sai mã dịch vụ)",
                log_msg="FIELD_VALUE_ERROR (Sai mã dịch vụ)",
            )

        # Kiểm tra ngày gửi request từ kênh
        try:
            datetime.strptime(requestDateTime, "%d-%m-%Y %H:%M:%S")
        except:
            return response_result(
                err_code=20,
                status="FAILURE",
                partner_msg="FIELD_FORMAT_ERROR (Định dạng ngày giờ không hợp lệ)",
                log_msg="FIELD_FORMAT_ERROR (Định dạng ngày giờ không hợp lệ)",
            )

        # =======================
        # 8) NGHIỆP VỤ INQUIRY
        # =======================

        # Lấy mã tham chiếu hóa đơn từ mã định danh hóa đơn
        vcb_va_config = env["th.vcb.va.config"].sudo()
        th_reference_invoice = get_th_reference_invoice(
            va_number,
            va_prefix=vcb_va_config._get_va_prefix(),
        )
        invoice = (
            env["account.move"]
            .sudo()
            .search(
                [("th_reference_invoice", "=", th_reference_invoice)],
                limit=1,
            )
        )
        if not invoice:
            return response_result(
                err_code=17,
                status="FAILURE",
                partner_msg="INVALID_USER (Mã QR không hợp lệ/ không tồn tại)",
                log_msg="Mã QR không hợp lệ/ không tồn tại",
            )

        if va_number != vcb_va_config.create_va_number_for_invoice(invoice):
            return response_result(
                err_code=17,
                status="FAILURE",
                partner_msg="INVALID_USER (Ma QR khong hop le/ khong ton tai)",
                log_msg="Ma QR khong khop cau hinh VA cua truong",
            )

        if invoice.state in ("cancel", "draft"):
            return response_result(
                err_code=17,
                status="FAILURE",
                partner_msg="INVALID_USER (Mã QR không hợp lệ/ không tồn tại)",
                log_msg="Hóa đơn đã bị hủy hoặc chưa được xác nhận",
            )

        if invoice.th_payment_status in ("paid", "over_payment"):
            return response_result(
                err_code=1,
                status="FAILURE",
                partner_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
                log_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
            )

        # Tính số tiền còn lại 
        remaining_amount = invoice.currency_id.round(invoice.amount_residual)

        if remaining_amount <= 0:
            return response_result(
                err_code=1,
                status="FAILURE",
                partner_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
                log_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
            )

        # Xây dựng payload success
        addnl_field_type = [
            AddnlFieldType(fieldId="CustName", fieldValue=sanitize_name(invoice.partner_id.name or ""))
        ]
        bill_type = [
            BillType(
                billId=va_number,
                amount=str(remaining_amount),
                addnlFields=addnl_field_type,
            )
        ]
        payload_rs.bills = bill_type

        # Trả về kết quả truy vấn thành công
        return response_result(
            err_code=0,
            status="SUCCESS",
            partner_msg="SUCCESSFUL (Truy vấn thành công)",
            log_msg="SUCCESSFUL (Truy vấn thành công)",
        )

    except HTTPException:
        # 500 config pgw_vcb, FastAPI/HTTPBearer tự ném
        raise

    except psycopg2.errors.QueryCanceled as e:
        reset_db_after_timeout(env)
        # DB timeout
        if callable(response_result) and context_rs and payload_rs and signature_rs:
            return response_result(
                err_code=999,
                status="FAILURE",
                partner_msg="TIMEOUT (Kết nối giữa các hệ thống bị Timed Out)",
                log_msg=f"DB TIMEOUT: {str(e)}",
            )

        # Chưa ký được → bắt buộc trả 500
        raise HTTPException(
            status_code=500,
            detail={
                "error": "server_error",
                "error_description": "Database timeout",
            },
        )

    except Exception as e:
        # Lỗi kỹ thuật: ưu tiên trả protocol response nếu đã ký được signature_rs
        trace = traceback.format_exc()
        msg = f"Đã xảy ra lỗi không mong muốn: {str(e)} | Cụ thể: {trace}"

        # Nếu đã có signature_rs => trả 200 + error code chuẩn (không leak trace ra ngoài)
        if callable(response_result) and context_rs and payload_rs and signature_rs:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg=msg,
            )

        # Ghi log lỗi
        _log(fastapi_rec=fastapi, payload=data, ok=False, message=msg)

        # Nếu chưa ký được => bắt buộc raise 500
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "server_error",
                "error_description": "Đã xảy ra lỗi không mong muốn. Vui lòng liên hệ với Admin!",
            },
        )


# Endpoint báo có giao dịch
@router.post("/api/VCBPayment/Payment")
async def vcb_payment_transaction(
    authorization: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    env: Annotated[Environment, Depends(odoo_env)],
    request: Request,
    bill_payment_type: BillPaymentRqType,
):
    function_name = "vcb_payment_transaction"
    start = time.perf_counter()
    dbname = env.cr.dbname

    # Lưu để except vẫn dùng được (tránh UnboundLocalError)
    fastapi = None
    data = {}
    context_rs = None
    signature_rs = None
    payload_rs = None
    response_result = None

    # ---- Log helper: an toàn khi fastapi=None ----
    def _log(fastapi_rec, payload, ok: bool, message: str):
        log_api_result(
            dbname,
            fastapi_rec.id if fastapi_rec else False,
            fastapi_rec.name if fastapi_rec else False,
            payload or {},
            ok,
            message,
            function_name,
            time.perf_counter() - start,
        )

    try:
        # Timeout DB cho Payment: 5s
        set_vcb_db_timeout(env, 5000)

        # ==========================
        # 1) LẤY CONFIG PGW TRƯỚC
        # ==========================
        # Lý do: cần private key và secret key để ký signature_rs cho mọi response_result phía sau.
        pgw_vcb = (
            env["th.payment.gateway"]
            .sudo()
            .search([("th_payment_gateway", "=", "vcb")], limit=1)
        )
        if not pgw_vcb:
            _log(
                fastapi_rec=fastapi,
                payload=data,
                ok=False,
                message="Lỗi hệ thống: Không tìm thấy cổng thanh toán Vietcombank!",
            )
            # Không có secret key để tạo chữ ký => phải raise 500
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "error": "server_error",
                    "error_description": "Đã xảy ra lỗi không mong muốn. Vui lòng liên hệ với Admin!",
                },
            )

        # ===================
        # 2) PARSE REQUEST
        # ===================
        data = bill_payment_type.model_dump() or {}
        context_rq = data.get("context") or {}
        payload_rq = data.get("payload") or {}

        # Lấy các thông tin sử dụng trong context response
        channelId = context_rq.get("channelId")
        channelRefNumber = context_rq.get("channelRefNumber")
        requestDateTime = context_rq.get("requestDateTime")
        responseMsgId = uuid.uuid4().hex
        secret_key_vcb = pgw_vcb.th_secret_key_vcb or ""
        va_number = payload_rq.get("customerCode")

        # Context response dùng chung
        context_rs = ContextRsType(
            channelId=channelId,
            channelRefNumber=channelRefNumber,
            requestDateTime=requestDateTime,
            responseMsgId=responseMsgId,
            status="FAILURE",
            errorCode=0,
        )

        # Chữ ký response dùng chung
        data_signature_rs = build_data_signature_response(
            channelId, channelRefNumber, responseMsgId, secret_key_vcb
        )
        signature_rs = rsa_sign(pgw_vcb.th_private_key or "", data_signature_rs)

        # Payload response dùng chung
        providerId_rq = payload_rq.get("providerId")
        serviceId_rq = payload_rq.get("serviceId")
        payload_rs = PayloadBillPaymentRs(
            providerId=providerId_rq, serviceId=serviceId_rq
        )

        # Hàm trả về kết quả dùng chung
        def response_result(
            err_code: int,
            status: str,
            *,
            partner_msg: str | None = None,
            log_msg: str | None = None,
        ):
            # Ghi log
            is_ok = err_code == 0
            _log(
                fastapi_rec=fastapi,
                payload=data,
                ok=is_ok,
                message=log_msg or partner_msg or "",
            )

            # Cập nhật lại context response
            context_rs.status = status
            context_rs.errorCode = err_code
            if err_code != 0:
                context_rs.errorMessage = partner_msg
            else:
                context_rs.errorMessage = None

            # Trả về kết quả
            return JSONResponse(
                status_code=200,
                content=BillPaymentRsType(
                    context=context_rs, payload=payload_rs, signature=signature_rs
                ).model_dump(exclude_none=True),
            )

        # ==========================
        # 3) TÌM FASTAPI ENDPOINT
        # ==========================
        fastapi_endpoint = env["fastapi.endpoint"].sudo()

        path_parts = request.url.path.strip("/").split("/")
        possible_paths = [
            "/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 0, -1)
        ]

        for path in possible_paths:
            fastapi = fastapi_endpoint.search([("root_path", "=", path)], limit=1)
            if fastapi:
                break

        if not fastapi:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg="Lỗi hệ thống: Không tìm thấy FastAPI theo root_path cấu hình!",
            )

        # ========================
        # 4) KIỂM TRA OAUTH 2.0
        # ========================
        access = (
            env["th.access.auth"]
            .sudo()
            .search([("th_fastapi_ids", "=", fastapi.id)], limit=1)
        )
        if not access:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg="Lỗi hệ thống: Không tìm thấy cấu hình Oauth 2.0!",
            )

        # ==============================
        # 5) VERIFY SIGNATURE REQUEST
        # ==============================
        signature_rq = data.get("signature")
        data_signature_rq = build_data_signature_request(
            channelId, channelRefNumber, secret_key_vcb
        )
        public_key_vcb = pgw_vcb.th_public_key_vcb or ""

        if not rsa_verify(public_key_vcb, data_signature_rq, signature_rq):
            return response_result(
                err_code=15,
                status="FAILURE",
                partner_msg="INVALID_SIGNATURE_PARTNER (Chữ ký đối tác không hợp lệ)",
                log_msg="INVALID_SIGNATURE_PARTNER (Chữ ký đối tác không hợp lệ)",
            )

        # ==================
        # 6) VERIFY TOKEN
        # ==================
        access_token = (
            authorization.credentials
        )  # HTTPBearer đảm bảo có header (nếu thiếu sẽ 403 trước khi vào endpoint)
        if access.th_token != access_token:
            return response_result(
                err_code=16,
                status="FAILURE",
                partner_msg="INVALID_TOKEN (Mã Token không hợp lệ)",
                log_msg="INVALID_TOKEN (Mã Token không hợp lệ)",
            )

        # Nếu th_expires_at là naive UTC (thường trong Odoo), dùng utcnow() để so
        if (
            access.th_expires_at
            and datetime.now(timezone.utc).replace(tzinfo=None) > access.th_expires_at
        ):
            return response_result(
                err_code=19,
                status="FAILURE",
                partner_msg="TOKEN_EXPIRED (Mã Token hết hạn)",
                log_msg="TOKEN_EXPIRED (Mã Token hết hạn)",
            )

        # =================================
        # 7) VALIDATE CÁC TRƯỜNG REQUEST
        # =================================
        th_provider_id = pgw_vcb.th_provider_id or ""
        th_service_id = pgw_vcb.th_service_id or ""

        # Kiểm tra mã nhà cung cấp và mã dịch vụ
        if providerId_rq != th_provider_id:
            return response_result(
                err_code=21,
                status="FAILURE",
                partner_msg="FIELD_VALUE_ERROR (Sai mã nhà cung cấp)",
                log_msg="FIELD_VALUE_ERROR (Sai mã nhà cung cấp)",
            )
        if serviceId_rq != th_service_id:
            return response_result(
                err_code=21,
                status="FAILURE",
                partner_msg="FIELD_VALUE_ERROR (Sai mã dịch vụ)",
                log_msg="FIELD_VALUE_ERROR (Sai mã dịch vụ)",
            )

        # Kiểm tra ngày gửi request từ kênh
        try:
            datetime.strptime(requestDateTime, "%d-%m-%Y %H:%M:%S")
        except:
            return response_result(
                err_code=20,
                status="FAILURE",
                partner_msg="FIELD_FORMAT_ERROR (Định dạng ngày giờ không hợp lệ)",
                log_msg="FIELD_FORMAT_ERROR (Định dạng ngày giờ không hợp lệ)",
            )

        # Kiểm tra cấu trúc hóa đơn trong request
        payload_rq_bills = payload_rq.get("bills")
        if not isinstance(payload_rq_bills, list) or not payload_rq_bills:
            return response_result(
                err_code=10,
                status="FAILURE",
                partner_msg="MISSING_FIELD (Sai cấu trúc Message truyền/nhận. Không tìm thấy trường hóa đơn trong request)",
                log_msg="MISSING_FIELD (Sai cấu trúc Message truyền/nhận. Không tìm thấy trường hóa đơn trong request)",
            )
        payload_rq_bill = payload_rq_bills[0] or {}
        billId = payload_rq_bill.get("billId")
        amount = payload_rq_bill.get("amount")
        addnlFields = payload_rq_bill.get("addnlFields") or []
        custName = addnlFields[0].get("fieldValue") if addnlFields else None

        if not billId or not amount:
            return response_result(
                err_code=10,
                status="FAILURE",
                partner_msg="MISSING_FIELD (Sai cấu trúc Message truyền/nhận. Không tìm thấy trường mã hóa đơn và số tiền trong request)",
                log_msg="MISSING_FIELD (Sai cấu trúc Message truyền/nhận. Không tìm thấy trường mã hóa đơn và số tiền trong request)",
            )

        # Kiểm tra định dạng tiền
        try:
            payload_rq_totalAmount = float(payload_rq.get("totalPaymentAmount"))
            format_amount = float(amount)
        except:
            return response_result(
                err_code=20,
                status="FAILURE",
                partner_msg="FIELD_FORMAT_ERROR (Định dạng tiền không hợp lệ)",
                log_msg="FIELD_FORMAT_ERROR (Định dạng tiền không hợp lệ)",
            )

        # Kiểm tra số tiền hóa đơn = tổng tiền
        if payload_rq_totalAmount != format_amount:
            return response_result(
                err_code=3,
                status="FAILURE",
                partner_msg="INVALID_AMOUNT (Số tiền gạch nợ không hợp lệ)",
                log_msg="INVALID_AMOUNT (Số tiền gạch nợ không hợp lệ)",
            )

        if va_number != billId:
            return response_result(
                err_code=21,
                status="FAILURE",
                partner_msg="FIELD_VALUE_ERROR (customerCode != billId)",
                log_msg=f"FIELD_VALUE_ERROR: customerCode={va_number} billId={billId}",
            )

        # =======================
        # 8) NGHIỆP VỤ PAYMENT
        # =======================

        bill_type = BillTypeRs(
            billId=billId,
            amount=amount,
            billErrCode="0",
        )

        def response_result_with_bill_type(
            *, billErrCode: str, billErrDesc: str | None = None
        ):
            # Cập nhật hóa đơn trả về
            bill_type.billErrCode = billErrCode
            if billErrCode != "0":
                bill_type.billErrDesc = billErrDesc
            else:
                bill_type.billErrDesc = None
            payload_rs.bills = [bill_type]

            # Trả về kết quả
            return response_result(
                err_code=0,
                status="SUCCESS",
                log_msg=f"Internal bill processing exception: {billErrDesc or 'Success'}",
            )

        # Lấy mã tham chiếu hóa đơn từ mã định danh hóa đơn
        vcb_va_config = env["th.vcb.va.config"].sudo()
        th_reference_invoice = get_th_reference_invoice(
            billId,
            va_prefix=vcb_va_config._get_va_prefix(),
        )
        invoice = (
            env["account.move"]
            .sudo()
            .search(
                [("th_reference_invoice", "=", th_reference_invoice)],
                limit=1,
            )
        )

        # Kiểm tra hóa đơn có tồn tại
        if invoice and billId != vcb_va_config.create_va_number_for_invoice(invoice):
            return response_result_with_bill_type(
                billErrCode="1", billErrDesc="INVALID_USER (Ma QR khong khop cau hinh VA cua truong)"
            )

        if not invoice:
            return response_result_with_bill_type(
                billErrCode="1", billErrDesc="INVALID_USER (Mã QR không hợp lệ/ không tồn tại)"
            )

        # Kiểm tra hóa đơn đã thanh toán trước đó chưa
        if invoice.th_payment_status in ("paid", "over_payment"):
            return response_result_with_bill_type(
                billErrCode="1", billErrDesc="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)"
            )

        # Tính số tiền còn lại 
        remaining_amount = invoice.currency_id.round(invoice.amount_residual)

        if remaining_amount <= 0:
            return response_result(
                err_code=1,
                status="FAILURE",
                partner_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
                log_msg="PAID (Khách hàng/Hóa đơn tồn tại nhưng đã hết nợ)",
            )

        # Kiểm tra số tiền hóa đơn
        if remaining_amount != format_amount:
            return response_result_with_bill_type(
                billErrCode="1", billErrDesc="INVALID_AMOUNT (Số tiền gạch nợ không hợp lệ)"
            )

        # Kiểm tra tên khách hàng nếu có
        # partner_name = (invoice.partner_id.name or "").strip()
        # if custName and custName.strip() != partner_name:
        #     return response_result_with_bill_type(
        #         billErrCode="1", billErrDesc="FIELD_VALUE_ERROR (Giá trị trường CustName không hợp lệ)"
        #     )

        # --- Đoạn mã xử lý sau khi nhận thanh toán thành công ---
        # Tạo result payload
        result_payload = {
            "payment_gateway": "vcb",
            "th_order_ecm_id": "",
            "ecm_type": "invoice",
            "stage": "success",
            "amount": str(remaining_amount),
            "reference_id": th_reference_invoice,
            "payment_date": requestDateTime,
            "message": billId,
            "raw_data": sanitize_for_log(data),
        }

        # Lấy instance của Model để gọi phương thức
        payment_handler = fastapi.env["payment.transaction.handler"].sudo()
        payment_handler.with_delay().send_result_to_odoo(result_payload)

        # Trả về kết quả
        return response_result_with_bill_type(
            billErrCode="0",
        )

    except HTTPException:
        # 500 config pgw_vcb, FastAPI/HTTPBearer tự ném
        raise

    except psycopg2.errors.QueryCanceled as e:
        reset_db_after_timeout(env)
        # DB timeout
        if callable(response_result) and context_rs and payload_rs and signature_rs:
            return response_result(
                err_code=999,
                status="FAILURE",
                partner_msg="TIMEOUT (Kết nối giữa các hệ thống bị Timed Out)",
                log_msg=f"DB TIMEOUT: {str(e)}",
            )

        # Chưa ký được → bắt buộc trả 500
        raise HTTPException(
            status_code=500,
            detail={
                "error": "server_error",
                "error_description": "Database timeout",
            },
        )

    except Exception as e:
        # Lỗi kỹ thuật: ưu tiên trả protocol response nếu đã ký được signature_rs
        trace = traceback.format_exc()
        msg = f"Đã xảy ra lỗi không mong muốn: {str(e)} | Cụ thể: {trace}"

        # Nếu đã có signature_rs => trả 200 + error code chuẩn (không leak trace ra ngoài)
        if callable(response_result) and context_rs and payload_rs and signature_rs:
            return response_result(
                err_code=99,
                status="FAILURE",
                partner_msg="EXCEPTION (Lỗi về kỹ thuật)",
                log_msg=msg,
            )

        # Ghi log lỗi
        _log(fastapi_rec=fastapi, payload=data, ok=False, message=msg)

        # Nếu chưa ký được => bắt buộc raise 500
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "server_error",
                "error_description": "Đã xảy ra lỗi không mong muốn. Vui lòng liên hệ với Admin!",
            },
        )
