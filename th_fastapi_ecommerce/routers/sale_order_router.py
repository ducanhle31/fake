from typing import Annotated, List
from ..schemas import SaleOrderDatas, SambalaOrderUpdate, VnpayResult, TemplateAccountCreationData
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, HTTPException, Path, Query
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.exceptions import UserError
import logging
import json
from datetime import date
router = APIRouter(tags=["EC V1"])
_logger = logging.getLogger(__name__)

def action_job_vnpay(env, order, data, account_journal):
    """
    Hàm job tạo phiếu thu VNPay chạy trong background task
    """
    # convert data sang dict
    data_dict = data.dict() if hasattr(data, "dict") else data

    env['th.receipt.expenditure.book'].sudo().with_delay().create_vnpay_receipt(
        order.id, data_dict, account_journal.id
    )

def action_job_sale(sale_order, res_partner, product_ids, fastapi):
    sale_order.with_delay().create_lead_account_move(res_partner, product_ids, fastapi)

def log_api(env, state, description, input_data, function_name):
    env['th.log.api'].sudo().create({
        'state': state,
        'th_model': 'sale.order',
        'th_description': description,
        'th_input_data': str(input_data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
    })


@router.post("/api/saleorders/invoicerequest")
def update_sambala_order(
        data: SambalaOrderUpdate,
        fastapi=Depends(authenticated_fastapi_endpoint)
):
    env = fastapi.env
    try:
        order = env['sale.order'].sudo().search(
            [('th_order_ecm_id', '=', data.th_order_ecm_id), ('ecm_type', '=', data.ecm_type)], limit=1)
        if not order:
            log_api(env, 'error', 'Không tìm thấy đơn hàng', data.dict(), 'update_sambala_order')
            return {"status_code": 404, "message": "Không tìm thấy đơn hàng"}

        order.write({
            'th_payment_method': data.payment_method,
            'th_vat_payment_method': data.payment_method, 
            'th_request_invoice': data.invoice,
            'th_vat_type': 'company' if (data.tax or data.company) else 'personal',
            'th_invoice_email': data.email,
            'th_phone_number': data.phone,
            'th_vat_number': data.tax,
            'th_company_address': data.address,
            'th_personal_address': data.address,
            'th_company_name': data.company,
            'th_buyer_name': data.name,
            'th_mail_invoice': data.invoice,
        })
        if data.invoice and data.email:
            for rec in order.invoice_ids:
                rec.th_action_send_mail_invoice()

        partner = order.partner_id
        srm_module = env.ref('th_setup_parameters.th_srm_module')
        partner_vals = {
            'email': data.email,
            'phone': data.phone,
            'vat': data.tax,
            'th_address_company': data.address,
            'th_company': data.company,
            'name': data.name,
        }

        if srm_module.id in partner.th_module_ids.ids:
            vals_to_write = {}
            for field, value in partner_vals.items():
                if value is None:
                    continue
                if not partner[field]:
                    vals_to_write[field] = value
        else:
            vals_to_write = {k: v for k, v in partner_vals.items() if v is not None}
        partner.sudo().write(vals_to_write)

        log_api(env, 'success', 'Cập nhật thành công', data.dict(), 'update_sambala_order')
        return {"status_code": 200, "message": "Cập nhật thành công"}

    except Exception as e:
        log_api(env, 'error', f"Lỗi khi cập nhật đơn hàng: {str(e)}", data.dict(), 'update_sambala_order')
        return {"status_code": 500, "message": "Lỗi hệ thống khi cập nhật đơn hàng"}

@router.post("/api/vnpay")
def vnpay_result(
    data: VnpayResult,
    background_tasks: BackgroundTasks,
    fastapi=Depends(authenticated_fastapi_endpoint)
):
    env = fastapi.env
    try:
        order = env['sale.order'].sudo().search([
            ('th_order_ecm_id', '=', data.th_order_ecm_id),
            ('ecm_type', '=', data.ecm_type)
        ], limit=1)

        if not order:
            log_api(env, 'error', 'Không tìm thấy đơn hàng', data.dict(), 'vnpay_result')
            return {"status_code": 404, "message": "Không tìm thấy đơn hàng"}

        if data.stage == 'success':
            account_journal = env['account.journal'].sudo().search(
                [('th_payment_auto', '=', data.payment_method)], limit=1)
            if not account_journal:
                log_api(env, 'error', 'Không tìm thấy sổ nhật ký cấu hình VNPay', data.dict(), 'vnpay_result')
                return {"status_code": 400, "message": "Không tìm thấy sổ nhật ký cấu hình VNPay"}

            order.write({
                'th_payment_method': data.payment_method or False
            })
            order.invoice_ids.filtered(lambda inv: inv.state != 'cancel').write({
                'th_payment_method': data.payment_method or False
            })

            # chạy async tạo phiếu thu
            background_tasks.add_task(
                action_job_vnpay,
                env, order, data, account_journal
            )

            log_api(env, 'success', 'Thanh toán thành công', data.dict(), 'vnpay_result')
            return {"status_code": 200, "message": "Thanh toán thành công"}

        log_api(env, 'success', "Không thực hiện giao dịch vì stage != 'success'", data.dict(), 'vnpay_result')
        return {"status_code": 200, "message": "Không thực hiện giao dịch vì stage không phải 'success'"}

    except Exception as e:
        log_api(env, 'error', f"Lỗi khi xử lý VNPay result: {str(e)}", data.dict(), 'vnpay_result')
        _logger.exception("Lỗi khi xử lý VNPay result: %s", str(e))
        return {"status_code": 500, "message": "Lỗi hệ thống khi xử lý thanh toán"}

@router.post("/api/template_account_creation")
def th_template_account_creation(
        data: TemplateAccountCreationData,
        fastapi=Depends(authenticated_fastapi_endpoint)
):
    env = fastapi.env
    try:
        vals = data.model_dump()
        partner = env['sale.order'].sudo().async_data_from_b2b_template(vals)

        if partner:
            log_api(env, 'success', 'Tạo tài khoản thành công', data.dict(), 'th_template_account_creation')
            return {
                "success": True,
                "message": "Tạo tài khoản thành công",
                "data": partner,
            }

        log_api(env, 'error', "Không tạo được tài khoản", data.dict(), 'th_template_account_creation')
        return {
            "success": False,
            "message": "Không tạo được tài khoản",
            "data": None,
        }

    except Exception as e:
        log_api(env, 'error', "Lỗi khi tạo tài khoản", data.dict(), 'th_template_account_creation')
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )







