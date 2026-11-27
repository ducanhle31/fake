import json
from datetime import date, datetime
from typing import Annotated, List, Optional
import base64

from ..schemas import (
    ProductResponse, CategoryProductResponse, SaleOrderResponse, LoyaltyProgramRequest,
    ReplyQueue, Queuedlq, SaleOrderDatas, InvoiceUpdateStatusRequest, SaleOrderStateRequest,
    ChangeTicketRequest, CitizenIdentityCardRequest
)
from fastapi.encoders import jsonable_encoder
from odoo.api import Environment
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Path, Query, File, UploadFile, Form
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import logging

router = APIRouter(tags=["E2"])
_logger = logging.getLogger(__name__)

def action_job_sale(sale_order, res_partner, product_ids, fastapi, is_invoice=False, invoice_info=None):
    sale_order.with_delay().create_lead_account_move_e2(res_partner, product_ids, fastapi, is_invoice, invoice_info)
    
def _log_api(env, state, description, input_data, function_name, response_data):
    env['th.log.api'].sudo().create({
        'state': state,
        'th_model': 'sale.order',
        'th_description': description,
        'th_input_data': str(input_data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
        'th_response_data': str(response_data),
    })


@router.post("/api/products")
def get_products_template(
        product_body: ProductResponse,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
    ):
    """
    Lấy danh sách sản phẩm theo loại sản phẩm từ Odoo.
    """

    if not fastapi:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!")

    if product_body:
        if product_body.product_type.lower() == "vmc":
            product_type = fastapi.env.ref('th_setup_parameters.th_origin_vmc').id
        if product_body.product_type.lower() == "vstep":
            product_type = fastapi.env.ref('th_setup_parameters.th_origin_vstep').id
        if product_body.product_type.lower() == "ielts":
            product_type = fastapi.env.ref('th_setup_parameters.th_origin_ielts').id
        if product_body.product_type.lower() == "hsk":
            product_type = fastapi.env.ref('th_setup_parameters.th_origin_hsk').id
        if product_body.product_type.lower() == "ejlpt":
            product_type = fastapi.env.ref('th_apm_jlpt.th_origin_jlpt').id
    else:
        product_type = False
    products = fastapi.env['product.template'].search([('th_origin_id', '=', product_type)])
    result = []
    for product in products:
        result.append({
            "product_sambala_id": product.id,
            "product_type": product.categ_id.name,
            "type": product.detailed_type,
            "name": product.name,
            "price": product.list_price,
            "default_code": product.default_code or "",
            "sale_ok": product.sale_ok,
            "is_combo": product.is_combo,
            "categ_id_sambala": product.categ_id.id,
            "combo_type": product.th_type_product_vstep if getattr(product, 'th_type_product_vstep', None) == "combo_service" else "",
            "course_display_name": product.th_marketing_display_name or "",
            "create_time": product.create_date.strftime("%Y-%m-%d %H:%M:%S") if product.create_date else None,
            "update_recent": product.write_date.strftime("%Y-%m-%d %H:%M:%S") if product.write_date else None
        })

    return result


@router.post("/api/categories")
def get_categories(
        cate_body: CategoryProductResponse,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
    ):
    """
    Lấy danh mục sản phẩm từ Sambala dựa trên loại danh mục (VMC, VSTEP, ...)
    """
    if not fastapi:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!")

    categories = fastapi.env['product.category'].search([('categ_type', '=', cate_body.categ_type)])

    result = []
    for category in categories:
        result.append({
            "categ_sambala_id": category.id,
            "categ_name_sambala": category.name,
            "categ_parent_id_sambala": category.parent_id.id if category.parent_id else None,
            "type_of_categ": category.categ_type
        })

    return result

@router.post("/api/saleorders/query")
def get_saleorders(
        sale_body: SaleOrderResponse,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
    ):
        """
        API lấy danh sách đơn hàng từ Sambala theo khoảng thời gian và loại đơn hàng.
        """
        if not fastapi:
            return {"status_code": 403, "message": "Token không hợp lệ"}

        try:
            # Convert thời gian từ string sang datetime nếu có
            start_date = sale_body.time_start if sale_body.time_start else None
            end_date = sale_body.time_end if sale_body.time_end else None
            if sale_body.order_type:
                if sale_body.order_type.lower() == "vmc":
                    sale_type = fastapi.env.ref('th_setup_parameters.th_origin_vmc').id
                if sale_body.order_type.lower() == "vstep":
                    sale_type = fastapi.env.ref('th_setup_parameters.th_origin_vstep').id
                if sale_body.order_type.lower() == "ielts":
                    sale_type = fastapi.env.ref('th_setup_parameters.th_origin_ielts').id
                if sale_body.order_type.lower() == "hsk":
                    sale_type = fastapi.env.ref('th_setup_parameters.th_origin_hsk').id
                if sale_body.order_type.lower() == "ejlpt":
                    sale_type = fastapi.env.ref('th_apm_jlpt.th_origin_jlpt').id
            else:
                sale_type = False
            domain = [
                ("create_date", ">=", start_date),
                ("create_date", "<=", end_date),
                ("th_origin_id", "=", sale_type)
            ]
            orders = fastapi.env['sale.order'].search(domain)
            # Chuẩn bị dữ liệu trả về
            result = []
            for order in orders:
                items = []
                reward_id = False
                discount_code = False
                for line in order.order_line:
                    if line.reward_id:
                        discount_code = fastapi.env['loyalty.program'].search([('reward_ids','=',line.reward_id.id),('program_type','=','promo_code')])
                        reward_id= line.reward_id.id
                    else:
                        item_data = {
                            "default_code": line.product_id.default_code,
                            "quantity": line.product_uom_qty,
                            "discount": line.discount,
                            "is_service": line.product_id.type == 'service',
                            "reward_sambala_id": getattr(line, 'reward_sambala_id', None),
                            "subtotal": line.price_subtotal
                        }
                        items.append(item_data)
                order_data = {
                    "userinfo": {
                        "name": order.partner_id.name,
                        "phone": order.partner_id.phone,
                        "username": order.th_username,
                        "crm_code": order.partner_id.th_customer_code,
                        "email": order.partner_id.email,
                        "dob": order.partner_id.dob if hasattr(order.partner_id, 'dob') else "",
                        "institution": order.partner_id.institution if hasattr(order.partner_id, 'institution') else "",
                        "student_code": order.partner_id.student_code if hasattr(order.partner_id,
                                                                                 'student_code') else "",
                        "class_name": order.partner_id.class_name if hasattr(order.partner_id, 'class_name') else "",
                    },
                    "order_detail": {
                        "order_type": order.th_origin_id.name,
                        "status": order.state,
                        "pricelist_ee_id": order.pricelist_id.id,
                        "order_sambala_id": order.id,
                        "cohort_sambala_id": order.cohort_sambala_id.id if hasattr(order,
                                                                                   'cohort_sambala_id') else None,
                        "ecm_source": order.ecm_source if hasattr(order, 'ecm_source') else "",
                        "items":items,
                        "discount_code": [rule.code for rule in discount_code.rule_ids] if discount_code else None,
                        "reward_id": reward_id if reward_id else None,
                    }
                }
                result.append(order_data)

            return result

        except Exception as e:
            return {"status_code": 500, "message": f"Lỗi khi lấy đơn hàng: {str(e)}"}


@router.post("/api/loyaltyprograms")
def get_loyalty_programs(
        loyalty_body: LoyaltyProgramRequest,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
    ):
    """
    API lấy danh sách tất cả chương trình khuyến mãi từ Odoo theo loại (VMC, VSTEP,...).
    """

    # Kiểm tra xác thực
    if not fastapi:
        raise HTTPException(status_code=403, detail="Token không hợp lệ!")

    try:
        # Tạo domain tìm kiếm
        domain = []
        if loyalty_body:
            if loyalty_body.loyal_type.lower() == "vmc":
                loyal_type = fastapi.env.ref('th_setup_parameters.th_origin_vmc').id
            if loyalty_body.loyal_type.lower() == "vstep":
                loyal_type = fastapi.env.ref('th_setup_parameters.th_origin_vstep').id
            if loyalty_body.loyal_type.lower() == "ielts":
                loyal_type = fastapi.env.ref('th_setup_parameters.th_origin_ielts').id
            if loyalty_body.loyal_type.lower() == "hsk":
                loyal_type = fastapi.env.ref('th_setup_parameters.th_origin_hsk').id
            if loyalty_body.loyal_type.lower() == "ejlpt":
                loyal_type = fastapi.env.ref('th_apm_jlpt.th_origin_jlpt').id
        else:
            loyal_type = False
        domain.append(('th_origin_id', '=', loyal_type))

        # Lấy danh sách chương trình khuyến mãi từ Odoo
        loyalty_programs = fastapi.env['loyalty.program'].search(domain)

        result = []
        for program in loyalty_programs:
            # Lấy danh sách quy tắc khuyến mãi
            loyalty_rules = []
            for rule in program.rule_ids:
                loyalty_rules.append({
                    "rule_sambala_id": rule.id,
                    "product_category_id": rule.product_category_id.id,
                    "product_ids": [p.default_code for p in rule.product_ids],
                    "minimum_qty": rule.minimum_qty,
                    "minimum_amount": rule.minimum_amount,
                    "product_domain": rule.product_domain,
                    "reward_point_mode": rule.reward_point_mode,
                    "mode": rule.mode,
                    "code": rule.code if rule.code else None,
                    "reward_point_split": rule.reward_point_split,
                    "reward_point_amount": rule.reward_point_amount
                })

            # Lấy danh sách phần thưởng
            loyalty_rewards = []
            for reward in program.reward_ids:
                loyalty_rewards.append({
                    "reward_sambala_id": reward.id,
                    "reward_type": reward.reward_type,
                    "discount_mode": reward.discount_mode if reward.discount_mode else None,
                    "discount": reward.discount if reward.discount else None,
                    "discount_max_amount": reward.discount_max_amount if reward.discount_max_amount else None,
                    "discount_applicability": reward.discount_applicability if reward.discount_applicability else None,
                    "discount_product_domain": reward.discount_product_domain if reward.discount_product_domain else None,
                    "reward_product_id": reward.reward_product_id.id if reward.reward_product_id else None,
                    "reward_product_qty": reward.reward_product_qty if reward.reward_product_qty else None,
                    "required_points": reward.required_points if reward.required_points else None,
                    "description": reward.description if reward.description else None
                })

            # Thêm vào kết quả
            result.append({
                "loyal_sambala_id": program.id,
                "name": program.name,
                "program_type": program.program_type,
                "start_date": program.start_date,
                "date_to": program.date_to,
                "sale_ok": program.sale_ok,
                "trigger": program.trigger,
                "limit_usage": program.limit_usage,
                "is_preorder": program.is_preorder,
                "thc_date_to": program.thc_date_to,
                "loyalty_rules": loyalty_rules,
                "loyalty_rewards": loyalty_rewards
            })

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi lấy danh sách khuyến mãi: {str(e)}")


def _update_logs(env, data_reply, message, record_id):
    """Cập nhật logs vào bảng th.log.api"""
    logs = env['th.log.api'].search([('id', '=', data_reply.id_log)])
    if logs:
        logs.write({
            'th_model': data_reply.model,
            'th_description': data_reply.data_reply_categ[0].message if data_reply.model == "product.category" else  data_reply.data_reply_product[0].message,
            'th_function_call': 'th_replyqueue_processing',
            'th_input_data': data_reply,
        })

    return {"status": "success", "message": "Đã xử lý reply queue"}







def log_api(env, state, description, input_data, function_name):
    env['th.log.api'].sudo().create({
        'state': state,
        'th_model': 'sale.order',
        'th_description': description,
        'th_input_data': str(input_data),
        'th_function_call': function_name,
        'is_log_fast_api': True,
    })

@router.post("/api/saleorders")
def create_sale_orders_ecm(
        sale_order_data: SaleOrderDatas,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
        background_tasks: BackgroundTasks  # Thêm BackgroundTasks làm tham số
):
    """
    API Endpoint: Tạo đơn hàng từ trang E-Commerce.
    """
    try:
        if not fastapi:
            return {"status_code": 400, "message": "FastAPI instance is required"}

        env = fastapi.env
        data = sale_order_data.model_dump(exclude_none=True, exclude_unset=True)
        partner_info = data.pop('partner_info', None)
        order_line_data = data.pop('order_lines', [])

        is_invoice = data.pop('invoice', None)
        invoice_info = data.pop('invoice_info', None)
        ecm_type = data.get('ecm_type')
        ecm_state = data.pop('ecm_state', None)
        valid_states = {
            'pending_confirm', 'waiting_pickup', 'shipping', 'delivered',
            'returned', 'cancelled', 'pending_payment', 'paid'
        }

        if ecm_state and ecm_state not in valid_states:
            fastapi.env['th.log.api'].create({
                'state': 'error',
                'th_model': str(fastapi._name),
                'th_description': "Trạng thái đơn hàng sàn TMĐT không hợp lệ",
                'th_input_data': str(sale_order_data),
                'th_function_call': "create_sale_orders_ecm",
                'is_log_fast_api': True,
                'th_fastapi_endpoint_id': fastapi.id,
            })
            return {
                "status_code": 400,
                "message": f"Trạng thái đơn hàng sàn TMĐT không hợp lệ."
            }
        if ecm_type == 'ome' or ecm_type == 'ecm_ome':
            origin_id = env.ref('th_setup_parameters.th_origin_vmc').id 
        elif ecm_type == 'vstep':
            origin_id = env.ref('th_setup_parameters.th_origin_vstep').id
        elif ecm_type == 'eielts':
            origin_id = env.ref('th_setup_parameters.th_origin_ielts').id
        elif ecm_type == 'hsk':
            origin_id = env.ref('th_setup_parameters.th_origin_hsk').id
        elif ecm_type == 'ejlpt':
            origin_id = env.ref('th_apm_jlpt.th_origin_jlpt').id
        else:
            return {"status_code": 400, "message": "Loại đơn hàng không hợp lệ hoặc thiếu ecm_type"}
        # Tìm hoặc tạo khách hàng
        res_partner = env['res.partner'].search([('phone', '=', partner_info['phone'])], limit=1) or \
                      env['res.partner'].sudo().create({
                          'name': partner_info['name'],
                          'phone': partner_info['phone'],
                          'email': partner_info.get('email', ''),
                          'th_module_ids': [(4, env.ref('th_setup_parameters.th_apm_module').id)]
                      })
        data['partner_id'] = res_partner.id
        data['th_origin_id'] = origin_id
        data['th_is_sale_vstep'] = True if data['ecm_type'] in ['vstep','eielts','hsk','ejlpt'] else False
        data['th_username'] = partner_info['phone'] if data['ecm_type'] in ['ome', 'ecm_ome'] else False
        data['th_ecm_state'] = ecm_state if data['ecm_type'] == 'ecm_ome' else False
        # Tạo đơn hàng
        sale_order = env['sale.order'].sudo().with_context(th_sync=True).create(data)
        if data['th_order_ecm_id'] and data['ecm_type'] == 'ecm_ome':
            sale_order.th_order_vmc_id = data['th_order_ecm_id']
        # Tạo các dòng sản phẩm trong đơn hàng
        product_ids = []
        for order_line in order_line_data:
            order_line['order_id'] = sale_order.id
            if order_line.get('is_reward_line'):
                reward = env['loyalty.reward'].search([('id', '=', order_line['reward_id_sam'])], limit=1)
                if not reward:
                    return {"status_code": 400, "message": f"Reward ID {order_line['reward_id_sam']} không hợp lệ."}
                order_line['product_id'] = reward.discount_line_product_id.id

            ol = env['sale.order.line'].sudo().with_context(th_sync=True).create(order_line)
            product_ids.append(ol.product_id.id)

        # Gọi hàm tạo Lead và xác nhận đơn hàng trong nền (background task)
        background_tasks.add_task(action_job_sale, sale_order, res_partner, product_ids, fastapi, is_invoice, invoice_info)
        fastapi.env['th.log.api'].create({
            'state': 'success',
            'th_model': str(fastapi._name),
            'th_description': "Tạo đơn hàng thành công",
            'is_log_fast_api': True,
            'th_input_data': str(sale_order_data)
        })
        return {
            "status_code": 200,
            "message": "Tạo đơn hàng thành công",
            "th_crm_code": res_partner.th_customer_code,
            "order_sam_id": sale_order.id
        }
    except Exception as e:
        env.cr.rollback()
        _logger.exception('%s', e)
        fastapi.env['th.log.api'].create({
            'state': 'error',
            'th_model': str(fastapi._name),
            'th_description': f"Lỗi trong quá trình xử lý: {str(e)}",
            'th_input_data': str(sale_order_data),
            'th_function_call': str('create_sale_orders_ecm'),
            'is_log_fast_api': True,
        })
        return {"status_code": 500, "message": f"Lỗi trong quá trình xử lý: {str(e)}"}
    except Exception as e:
        env.cr.rollback()
        _logger.exception('%s', e)
        fastapi.env['th.log.api'].create({
            'state': 'error',
            'th_model': str(fastapi._name),
            'th_description': f"Lỗi trong quá trình xử lý: {str(e)}",
            'th_input_data': str(sale_order_data),
            'th_function_call': str('create_sale_orders'),
            'is_log_fast_api': True,
            'th_fastapi_endpoint_id': fastapi.id,
        })
        return {"status_code": 500, "message": f"Lỗi trong quá trình xử lý: {str(e)}"}


@router.post("/api/sale_order_state")
def update_sale_order_state(
        state_data: SaleOrderStateRequest,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    """
    API Endpoint: Cập nhật trạng thái đơn hàng từ E2 về Sambala.
    Endpoint: POST /api/sale_order_state}
    """
    env = fastapi.env
    try:
        if not state_data:
            raise HTTPException(status_code=400, detail="Dữ liệu cập nhật không được cung cấp!")

        # Tìm đơn hàng theo ID
        sale_order = env['sale.order'].search([('id', '=', state_data.order_sambala_id), ('ecm_type', '=', state_data.order_type)], limit=1)

        if not sale_order:
            # Log API call khi không tìm thấy đơn hàng
            _log_api(env, 'error', 'Không tìm thấy đơn hàng', state_data.model_dump(), 'update_sale_order_state', '')
            return {"status_code": 400, "message": "Không tìm thấy đơn hàng"}
        # Gọi method update state trên model SaleOrder
        result = sale_order.th_update_sale_order_state(state_data)

        return result

    except Exception as e:
        _log_api(env, 'error', f"Lỗi trong quá trình cập nhật: {str(e)}", state_data.model_dump(), 'update_sale_order_state', '')
        return {"status_code": 500, "message": "Lỗi trong quá trình cập nhật"}

@router.post("/api/invoice/update_status")
def update_invoice_status(
        invoice_data: InvoiceUpdateStatusRequest,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    """
    API Endpoint: Cập nhật trạng thái xuất hóa đơn từ Sambala.

    - Khi E2 xuất hóa đơn GTGT xong, gửi request này về E1 (Sambala).
    - E1 nhận request, tìm hóa đơn tương ứng, cập nhật trạng thái.
    - Gửi thông báo về E2 (hoặc Cổng thanh toán AUM) rằng đã cập nhật thành công.
    """
    try:
        if not fastapi:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!")

        env = fastapi.env
        data = invoice_data.model_dump()

        order_sambala_id = data.get('order_sambala_id')
        status_val = data.get('status', '').strip().lower()

        if not order_sambala_id:
            raise HTTPException(status_code=400, detail="Thiếu order_sambala_id")

        # Tìm đơn hàng theo ID
        sale_order = env['sale.order'].browse(order_sambala_id)
        if not sale_order.exists():
            raise HTTPException(status_code=404, detail=f"Không tìm thấy đơn hàng với ID: {order_sambala_id}")

        # Chỉ xử lý đơn hàng từ sàn TMĐT (ecm_type có giá trị)
        if not sale_order.ecm_type:
            raise HTTPException(
                status_code=400,
                detail="Đơn hàng không phải từ sàn TMĐT, không cần đồng bộ xuất hóa đơn."
            )

        # Cập nhật trạng thái xuất hóa đơn trên hóa đơn (account.move)
        # Tìm invoice của đơn hàng
        invoices = sale_order.invoice_ids
        if not invoices:
            raise HTTPException(
                status_code=404,
                detail=f"Không tìm thấy hóa đơn nào cho đơn hàng {order_sambala_id}"
            )

        # Cập nhật trạng thái và lý do từ chối trên từng hóa đơn
        updated_invoices = []
        write_vals = {
            'th_invoice_sync_status': status_val,
        }
        if invoice_data.reject_note:
            write_vals['th_rejection_reason'] = invoice_data.reject_note

        for inv in invoices:
            inv.sudo().with_context(th_sync=True).write(write_vals)
            updated_invoices.append({
                'invoice_id': inv.id,
                'invoice_name': inv.name,
                'th_invoice_sync_status': status_val,
                'th_rejection_reason': invoice_data.reject_note or None,
            })

        # Gửi thông báo cho E2 (Cổng thanh toán AUM)
        # goi_api_update_status_ve_e2(sale_order, status_val)

        # Ghi log
        fastapi.env['th.log.api'].create({
            'state': 'success',
            'th_model': 'sale.order',
            'th_description': f"Cập nhật trạng thái xuất hóa đơn thành công - order_id: {order_sambala_id}, status: {status_val}",
            'is_log_fast_api': True,
            'th_input_data': str(data),
            'th_function_call': str('update_invoice_status'),
            'th_fastapi_endpoint_id': fastapi.id,
            'th_record_id': sale_order.id,
        })

        return {
            "status_code": 200,
            "message": "Cập nhật trạng thái xuất hóa đơn thành công",
            "order_sambala_id": order_sambala_id,
            "status": status_val,
            "invoices": updated_invoices,
        }

    except HTTPException:
        raise
    except Exception as e:
        env.cr.rollback()
        fastapi.env['th.log.api'].create({
            'state': 'error',
            'th_model': 'sale.order',
            'th_description': f"Lỗi cập nhật trạng thái xuất hóa đơn: {str(e)}",
            'is_log_fast_api': True,
            'th_input_data': str(invoice_data),
            'th_function_call': str('update_invoice_status'),
            'th_fastapi_endpoint_id': fastapi.id,
        })
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


# ===== ENDPOINTS CHO CHANGE TICKET (ĐỔI HÀNG) =====
@router.post("/api/change_ticket")
def create_change_ticket(
        ticket_data: ChangeTicketRequest,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    """
       API Endpoint: Tạo phiếu yêu cầu đổi hàng từ E2 và đồng bộ qua Sam.
    """
    try:
        if not fastapi:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!")

        env = fastapi.env
        data = ticket_data.model_dump()

        # Kiểm tra đơn hàng tồn tại
        sale_order = env['sale.order'].browse(data['order_id'])
        if not sale_order.exists():
            _log_api(env, 'error', f"Không tìm thấy đơn hàng với ID: {data['order_id']}", data, 'create_change_ticket', '')
            raise HTTPException(status_code=404, detail=f"Không tìm thấy đơn hàng với ID: {data['order_id']}")

        # Kiểm tra sản phẩm tồn tại
        products = env['product.product'].browse(data['new_product_ids'])
        if len(products.exists()) != len(data['new_product_ids']):
            _log_api(env, 'error', "Một hoặc nhiều sản phẩm không tồn tại", data, 'create_change_ticket', '')
            raise HTTPException(status_code=400, detail="Một hoặc nhiều sản phẩm không tồn tại")

        # Tạo change ticket record
        ticket_vals = {
            'sale_order_id': sale_order.id,
            'th_refund_code': data['refund_code'],
            'th_new_product_ids': [(6, 0, [product.id for product in products])],
            'th_reason': data.get('reason', ''),
            'th_request_date': data.get('request_date'),
        }

        # Tìm partner
        partner = sale_order.partner_id
        if partner:
            ticket_vals['partner_id'] = partner.id
        else:
            _log_api(env, 'error', "Không tồn tại mã khách hàng", data, 'create_change_ticket', '')
            raise HTTPException(status_code=400, detail="Không tồn tại mã khách hàng")

        # Tạo change ticket
        change_ticket = env['th.change.ticket'].sudo().create(ticket_vals)

        # Xử lý attachments (images)
        image_attachment_ids = []
        video_attachment_ids = []

        # Xử lý Images
        if data.get('image'):
            for img_data in data['image']:
                try:
                    file_content = img_data['data']

                    # Validate base64
                    if isinstance(file_content, str):
                        base64.b64decode(file_content, validate=True)

                    attachment = env['ir.attachment'].sudo().create({
                        'name': img_data['filename'],
                        'type': 'binary',
                        'datas': img_data['data'],
                        'mimetype': img_data.get('mimetype'),
                        'res_model': 'th.change.ticket',
                        'res_id': change_ticket.id,
                    })

                    image_attachment_ids.append(attachment.id)

                except Exception as e:
                    img_data['data'] = True if img_data.get("data") else False

                    _log_api(
                        env,
                        'error',
                        f"Không tạo được ảnh: {str(e)}",
                        img_data,
                        'create_change_ticket',
                        f"filename={img_data.get('filename')}"
                    )

        # Xử lý Videos
        if data.get('video'):
            for video_data in data['video']:
                try:
                    file_content = video_data['data']

                    # Validate base64
                    if isinstance(file_content, str):
                        base64.b64decode(file_content, validate=True)

                    attachment = env['ir.attachment'].sudo().create({
                        'name': video_data['filename'],
                        'type': 'binary',
                        'datas': video_data['data'],
                        'mimetype': video_data.get('mimetype'),
                        'res_model': 'th.change.ticket',
                        'res_id': change_ticket.id,
                    })

                    video_attachment_ids.append(attachment.id)

                except Exception as e:
                    video_data['data'] = True if video_data.get("data") else False

                    _log_api(
                        env,
                        'error',
                        f"Không tạo được video: {str(e)}",
                        video_data,
                        'create_change_ticket',
                        f"filename={video_data.get('filename')}"
                    )

        # Gán một lần duy nhất (rất quan trọng)
        if image_attachment_ids:
            change_ticket.th_image_attachment_ids = [(6, 0, image_attachment_ids)]

        if video_attachment_ids:
            change_ticket.th_video_attachment_ids = [(6, 0, video_attachment_ids)]

        data["image"] = True if data.get("image") else False
        data["video"] = True if data.get("video") else False
        # Ghi log thành công
        _log_api(env, 'success', "Tạo phiếu yêu cầu đổi hàng thành công", data,
                 'create_change_ticket', f"ID của ticket ở Sambala: {change_ticket.id}")

        return {
            "status_code": 200,
            "message": "Tạo phiếu yêu cầu đổi hàng thành công"
        }

    except HTTPException:
        raise

    except Exception as e:
        env.cr.rollback()
        ticket_data["image"] = True if ticket_data.get("image") else False
        ticket_data["video"] = True if ticket_data.get("video") else False
        _log_api(env, 'error', f"Lỗi tạo phiếu yêu cầu đổi hàng: {str(e)}", ticket_data.model_dump(),
                 'create_change_ticket', '')
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


@router.post("/api/partner/citizen_identity_card")
def receive_citizen_identity_card(
    ticket_data: CitizenIdentityCardRequest,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
):
    """
    API tiếp nhận thông tin và hình ảnh CCCD từ Sàn OM'E gửi về Sambala (APM-03).
    Dữ liệu nhận vào dạng JSON (ảnh được mã hoá base64).
    """
    try:
        if not fastapi:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập!")

        env = fastapi.env
        data = ticket_data.model_dump()

        # Helper bóc tách chuỗi base64 sạch
        def _get_base64_str(img_val):
            if isinstance(img_val, dict):
                raw = img_val.get('data', '')
            elif hasattr(img_val, 'data'):
                raw = img_val.data
            elif isinstance(img_val, str):
                raw = img_val
            else:
                return ''
            if raw and ',' in raw and raw.startswith('data:'):
                raw = raw.split(',', 1)[1]
            return raw.strip() if raw else ''

        front_b64 = _get_base64_str(data.get('front_image'))
        back_b64 = _get_base64_str(data.get('back_image'))

        if not front_b64:
            raise HTTPException(status_code=400, detail="Ảnh mặt trước CCCD không hợp lệ hoặc rỗng!")
        if not back_b64:
            raise HTTPException(status_code=400, detail="Ảnh mặt sau CCCD không hợp lệ hoặc rỗng!")

        # Validate Base64
        try:
            base64.b64decode(front_b64, validate=True)
        except Exception:
            raise HTTPException(status_code=400, detail="Ảnh mặt trước CCCD không phải định dạng base64 hợp lệ!")
        try:
            base64.b64decode(back_b64, validate=True)
        except Exception:
            raise HTTPException(status_code=400, detail="Ảnh mặt sau CCCD không phải định dạng base64 hợp lệ!")

        # Chuẩn hóa ngày sinh (kiểm tra định dạng YYYY-MM-DD)
        dob = data.get('date_of_birth')
        if isinstance(dob, (date, datetime)):
            dob_val = dob if isinstance(dob, date) else dob.date()
        else:
            try:
                dob_val = datetime.strptime(str(dob).strip(), "%Y-%m-%d").date()
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="Định dạng ngày sinh không hợp lệ! Vui lòng gửi theo định dạng YYYY-MM-DD (ví dụ: 1990-12-31)."
                )

        # Chuẩn hóa giới tính
        sex_lower = str(data.get('sex', '')).strip().lower()
        if sex_lower in ('nam', 'male'):
            gender_val = 'male'
        elif sex_lower in ('nữ', 'nu', 'female'):
            gender_val = 'female'
        else:
            gender_val = 'other'

        cccd_clean = str(data.get('cccd_id', '')).strip()
        phone_clean = str(data.get('phone', '')).strip() if data.get('phone') else None
        email_clean = str(data.get('email', '')).strip() if data.get('email') else None

        # 4. Kiểm tra bắt buộc phải có ít nhất Phone hoặc Email
        if not phone_clean and not email_clean:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cần cung cấp ít nhất Số điện thoại hoặc Email để định danh khách hàng!"
            )

        # 5. Tìm kiếm khách hàng: Ưu tiên Phone trước, nếu không thấy thì tìm theo Email
        partner = None
        if phone_clean:
            partner = env['res.partner'].sudo().search([
                '|', ('phone', '=', phone_clean), ('mobile', '=', phone_clean)
            ], limit=1)

        if not partner and email_clean:
            partner = env['res.partner'].sudo().search([
                ('email', '=', email_clean)
            ], limit=1)

        partner_vals = {
            'name': str(data.get('full_name', '')).strip(),
            'th_citizen_identification': cccd_clean,
            'th_cccd_front_img': front_b64,
            'th_cccd_back_img': back_b64,
            'th_cccd_status': 'pending',
            'th_cccd_reject_reason': False,
            'th_birthday': dob_val,
            'th_gender': gender_val,
        }
        if phone_clean:
            partner_vals['phone'] = phone_clean
        if email_clean:
            partner_vals['email'] = email_clean

        if partner:
            partner.sudo().write(partner_vals)
        else:
            apm_module = env.ref('th_setup_parameters.th_apm_module', raise_if_not_found=False)
            if apm_module:
                partner_vals['th_module_ids'] = [(4, apm_module.id)]
            partner = env['res.partner'].sudo().create(partner_vals)

        # Chuẩn bị log payload rút gọn (không ghi base64 dài vào log db)
        log_payload = data.copy()
        log_payload['front_image'] = True if front_b64 else False
        log_payload['back_image'] = True if back_b64 else False

        # 5. Ghi log thành công
        fastapi.env['th.log.api'].sudo().create({
            'state': 'success',
            'th_model': 'res.partner',
            'th_description': "Tiếp nhận thông tin CCCD từ sàn OM'E thành công",
            'th_input_data': str(log_payload),
            'th_function_call': 'receive_citizen_identity_card',
            'is_log_fast_api': True,
            'th_record_id': partner.id,
            'th_fastapi_endpoint_id': fastapi.id,
        })

        return {
            "status_code": 200,
            "message": "Đã tiếp nhận thông tin CCCD và tạo bản ghi đối chiếu thành công",
            "crm_code": partner.th_customer_code or ""
        }

    except HTTPException as http_exc:
        log_payload = ticket_data.model_dump() if 'ticket_data' in locals() and hasattr(ticket_data, 'model_dump') else {}
        log_payload['front_image'] = True if log_payload.get('front_image') else False
        log_payload['back_image'] = True if log_payload.get('back_image') else False
        if 'fastapi' in locals() and fastapi:
            fastapi.env['th.log.api'].sudo().create({
                'state': 'error',
                'th_model': 'res.partner',
                'th_description': f"Lỗi tham số đầu vào: {http_exc.detail}",
                'th_input_data': str(log_payload),
                'th_function_call': 'receive_citizen_identity_card',
                'is_log_fast_api': True,
                'th_fastapi_endpoint_id': fastapi.id,
            })
        raise

    except Exception as e:
        if 'env' in locals() and env:
            env.cr.rollback()
        _logger.error(f"[CCCD Inbound] Lỗi xử lý tiếp nhận CCCD: {str(e)}", exc_info=True)
        log_payload = ticket_data.model_dump() if 'ticket_data' in locals() and hasattr(ticket_data, 'model_dump') else {}
        log_payload['front_image'] = True if log_payload.get('front_image') else False
        log_payload['back_image'] = True if log_payload.get('back_image') else False
        if 'fastapi' in locals() and fastapi:
            fastapi.env['th.log.api'].sudo().create({
                'state': 'error',
                'th_model': 'res.partner',
                'th_description': f"Lỗi tiếp nhận CCCD: {str(e)}",
                'th_input_data': str(log_payload),
                'th_function_call': 'receive_citizen_identity_card',
                'is_log_fast_api': True,
                'th_fastapi_endpoint_id': fastapi.id,
            })
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


