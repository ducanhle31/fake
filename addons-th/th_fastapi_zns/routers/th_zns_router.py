import logging

from typing import Annotated, List
from ..schemas import ZnsTemplate, StateEnum, OAInfo, ResultZnsCampaign
import time
from odoo.api import Environment
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    status,
    BackgroundTasks,
    Path,
    Query,
)
from ..dependencies import fastapi_endpoint, odoo_env, authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from odoo.exceptions import UserError
from datetime import datetime, date

_logger = logging.getLogger(__name__)

router = APIRouter(tags=["ZNS"])


# ==============================
# LOGGING HELPER
# ==============================
def write_log(
    self,
    data: object,
    state: str,
    duration: str,
    function_name: str = None,
    description: str = None,
):
    """
    Safe logging: ghi log độc lập với transaction chính.
    Luôn commit hoặc rollback để tránh mất log khi request bị rollback.
    """
    try:
        self.env["th.log.api"].create(
            {
                "state": state,
                "th_model": str(self._name),
                "th_description": description,
                "th_input_data": str(data),
                "th_function_call": function_name,
                "is_log_fast_api": True,
                "th_fastapi_endpoint_id": self.id,
                "th_time_response": duration,
            }
        )
        self.env.cr.commit()
    except Exception as e:
        self.env.cr.rollback()
        _logger.exception('%s', f"[LOG][ERROR] Ghi log thất bại: {str(e)}")


@router.post("/template_zns/status")
def update_zns_template_status(
    template: ZnsTemplate,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    background_tasks: BackgroundTasks,
):
    if not fastapi:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập"
        )
    start = time.perf_counter()
    try:
        # Lấy dữ liệu người dùng nhập
        payload = template.model_dump(exclude_unset=True, exclude_none=True)
    
        # Chuyển template_sam_id về đúng kiểu dữ liệu
        try:
            template_sam_id = int(payload["template_sam_id"])
        except:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Không ép được kiểu template_sam_id sang kiểu int")

        # Tìm kiếm mẫu ZNS tương ứng trong DB
        result = fastapi.env["th.zns.template"].sudo().browse(template_sam_id)

        # Kiểm tra mẫu ZNS tồn tại trong DB
        if not result.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mẫu theo template_sam_id")

        # Cập nhật trạng thái mẫu tin
        write_vals = {}
        # Cập nhật trạng thái
        zns_status = payload["status"]
        if zns_status == StateEnum.REJECT:
            write_vals["state"] = "oa_refused"
        elif zns_status == StateEnum.ENABLE:
            write_vals["state"] = "approved"
        elif zns_status == StateEnum.PENDING_REVIEW and result.state == "waiting":
            write_vals["state"] = "oa_waiting"
        elif zns_status == StateEnum.DISABLE:
            write_vals.update({"state": "draft", "active":False, "th_status_from_zalo": "oa_disabled"})
        elif zns_status == StateEnum.DELETE:
            write_vals.update({"state":"draft", "active":False, "th_status_from_zalo": "oa_deleted"})
        elif zns_status == StateEnum.NETWORK:
            write_vals["state"] = "waiting"
        # Cập nhật các trường liên quan
        if "price" in payload:
            write_vals["th_cost_template"] = float(payload["price"])
        if "preview_url" in payload:
            write_vals["th_preview_url"] = payload["preview_url"]
        if "reason" in payload:
            write_vals["reason_refuse"] = payload["reason"]
        # Ghi vào DB
        result.write(write_vals)
        
        # Ghi log
        background_tasks.add_task(
            write_log,
            fastapi,
            payload,
            "success",
            round(time.perf_counter() - start, 4),
            "update_zns_template_status",
        )
        return Response(status_code=200)

    except HTTPException as e:
        write_log(
            fastapi,
            payload,
            "error",
            round(time.perf_counter() - start, 4),
            "update_zns_template_status",
            str(e),
        )
        raise e
    except Exception as e:
        write_log(
            fastapi,
            payload,
            "error",
            round(time.perf_counter() - start, 4),
            "update_zns_template_status",
            str(e),
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.post("/oa-info")
def update_daily_message_limit(
    oa_info: OAInfo,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    background_tasks: BackgroundTasks,
):
    if not fastapi:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập"
        )
    start = time.perf_counter()
    try:
        # Lấy dữ liệu người dùng nhập
        template_data = oa_info.model_dump(exclude_unset=True, exclude_none=True)
        oa_id = template_data.get("oa_id")
        remaining_quota = template_data.get("remainingQuota")
        template_tags = template_data.get("templateTag")

        # Todo: Xử lý logic
        # Tìm OA theo oa_id
        oa = (
            fastapi.env["th.zalo.account"]
            .sudo()
            .search([("th_oa_zalo", "=", int(oa_id))], limit=1)
        )
        if not oa:
            msg = "Không tìm thấy tài khoản OA theo oa_id"
            write_log(
                fastapi,
                template_data,
                "error",
                round(time.perf_counter() - start, 4),
                "update_daily_message_limit",
                msg,
            )
            return {
                "error": 1,
                "message": msg,
            }
        # Cập nhật số tin zns được gửi trong ngày còn lại
        oa.th_daily_message_limit = int(remaining_quota)
        # Cập nhật danh sách Tags
        if "PROMOTION" in template_tags:
            oa.th_tag = "3"
        elif "CUSTOMER_CARE" in template_tags:
            oa.th_tag = "2"
        elif "TRANSACTION" in template_tags:
            oa.th_tag = "1"
        # Ghi log
        background_tasks.add_task(
            write_log,
            fastapi,
            template_data,
            "success",
            round(time.perf_counter() - start, 4),
            "update_daily_message_limit",
        )
        return {
            "error": 0,
            "message": "Success",
        }

    except Exception as e:
        write_log(
            fastapi,
            template_data,
            "error",
            round(time.perf_counter() - start, 4),
            "update_daily_message_limit",
            str(e),
        )
        return {
            "error": 1,
            "message": str(e),
        }


@router.post("/campaign_send_message_zns/final")
def handle_zns_campaign_final_result(
    result_zns_campaign: ResultZnsCampaign,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
    background_tasks: BackgroundTasks,
):
    if not fastapi:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Không có quyền truy cập"
        )
    start = time.perf_counter()
    try:
        # Lấy dữ liệu người dùng nhập
        template_data = result_zns_campaign.model_dump(
            exclude_unset=True, exclude_none=True
        )
        zns_status = template_data.get("status")
        total_expenses = template_data.get("total_expenses")
        campaign_sam_id = template_data.get("campaign_sam_id")
        data = template_data.get("data")

        # Todo: Xử lý logic
        if zns_status  == "success":
            campaign_sam = fastapi.env["th.zns.campaign"].browse(int(campaign_sam_id))

            if not campaign_sam.exists():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Không tìm thấy chiến dịch theo campaign_sam_id",
                )
            
            # Cập nhật số tiền thực tế
            actual_costs = float(total_expenses)
            campaign_sam.write({
                "th_actual_costs": actual_costs
            })

            if campaign_sam.th_expected_costs > actual_costs:
                # Lấy ra số tiền chênh để hoàn vào ví nhóm
                cost = campaign_sam.th_expected_costs - actual_costs
                # Tìm nhóm theo thành viên/ trưởng nhóm tạo trong cùng OA
                team = fastapi.env["th.zns.team"].search([
                    ("th_oa_ids", "in", [campaign_sam.th_oa_id.id]),
                    "|",
                    ("th_member_ids", "in", [campaign_sam.create_uid.id]),
                    ("th_leader_id", "=", campaign_sam.create_uid.id)
                ])
                # Lấy ví nhóm
                wallet = fastapi.env["th.zns.wallet"].search(
                    [("th_oa_id", "=", campaign_sam.th_oa_id.id), ("th_is_wallet_zalo_sam", "=", False), ("th_zns_team_id", "=", team.id)]
                )
                # Cộng tiền vào ví
                wallet_balance = wallet.th_current_balance + cost
                # Ghi lịch sử giao dịch
                fastapi.env["th.wallet.transaction"].with_context({"from_zns_campaign_webhook":True, "content":f"Hoàn chi phí chênh cho chiến dịch {campaign_sam.name}", "uid_create": campaign_sam.create_uid.id}).create({
                    "th_wallet_used_id": wallet.id,
                    "th_transaction_date": date.today(),
                    "th_amount": cost,
                    "th_type": "topup",
                    "th_user_id": campaign_sam.create_uid.id,
                    "th_wallet_balance": wallet_balance,
                    "th_content_transaction": f"Hoàn chi phí chênh cho chiến dịch {campaign_sam.name}"
                })
            elif campaign_sam.th_expected_costs < actual_costs:
                # Lấy ra số tiền chênh để trừ vào ví nhóm
                cost = actual_costs - campaign_sam.th_expected_costs
                # Tìm nhóm theo thành viên/ trưởng nhóm tạo trong cùng OA
                team = fastapi.env["th.zns.team"].search([
                    ("th_oa_ids", "in", [campaign_sam.th_oa_id.id]),
                    "|",
                    ("th_member_ids", "in", [campaign_sam._uid]),
                    ("th_leader_id", "=", campaign_sam._uid)
                ])
                # Lấy ví nhóm
                wallet = fastapi.env["th.zns.wallet"].search(
                    [("th_oa_id", "=", campaign_sam.th_oa_id.id), ("th_is_wallet_zalo_sam", "=", False), ("th_zns_team_id", "=", team.id)]
                )
                # Trừ tiền ví
                wallet_balance = wallet.th_current_balance - cost
                # Ghi lịch sử giao dịch
                fastapi.env["th.wallet.transaction"].with_context({"from_zns_campaign_webhook":True, "content":f"Trừ chi phí chênh cho chiến dịch {campaign_sam.name}", "uid_create": campaign_sam.create_uid.id}).create({
                    "th_wallet_used_id": wallet.id,
                    "th_transaction_date": date.today(),
                    "th_amount": cost,
                    "th_type": "spend",
                    "th_user_id": campaign_sam.create_uid.id,
                    "th_wallet_balance": wallet_balance,
                    "th_content_transaction": f"Trừ chi phí chênh cho chiến dịch {campaign_sam.name}"
                })

            # Lấy danh sách người nhận chiến dịch ZNS
            zns_recipients = campaign_sam.th_recipient_ids

            # Cập nhật kết quả gửi tin vào phiếu chiến dịch
            if campaign_sam.th_tuition_ticket_ids:
                for item in data:
                    status_message = "1" if item.get("status_message_zns") == 1 else "-1"
                    sent_time = datetime.fromtimestamp(int(item.get("sent_time"))/1000) if item.get("sent_time") else False
                    delivery_time = datetime.fromtimestamp(int(item.get("delivery_time"))/1000) if item.get("delivery_time") else False
                    
                    ticket_id = int(item.get("tracking_id"))
                    ticket = campaign_sam.th_tuition_ticket_ids.browse(ticket_id)
                    if ticket.exists():
                        ticket.write({
                            "th_state_message_zns": status_message,
                            "th_sending_time": sent_time,
                            "th_receiving_time": delivery_time,
                        })
                    # Cập nhật kết quả gửi tin cho người nhận bên ZNS
                    zns_recipient = zns_recipients.filtered(
                        lambda recipient: recipient.th_tuition_ticket_id.id == ticket_id
                    )
                    if zns_recipient:
                        zns_recipient.write({
                            "th_state_message_zns": status_message,
                            "th_sending_time": sent_time,
                            "th_receiving_time": delivery_time,
                        })
            elif campaign_sam.th_learning_ticket_ids:
                for item in data:
                    status_message = "1" if item.get("status_message_zns") == 1 else "-1"
                    sent_time = datetime.fromtimestamp(int(item.get("sent_time"))/1000) if item.get("sent_time") else False
                    delivery_time = datetime.fromtimestamp(int(item.get("delivery_time"))/1000) if item.get("delivery_time") else False
                    
                    ticket_id = int(item.get("tracking_id"))
                    ticket = campaign_sam.th_learning_ticket_ids.browse(ticket_id)
                    if ticket.exists():
                        ticket.write({
                            "th_state_message_zns": status_message,
                            "th_sending_time": sent_time,
                            "th_receiving_time": delivery_time,
                        })
                    # Cập nhật kết quả gửi tin cho người nhận bên ZNS
                    zns_recipient = zns_recipients.filtered(
                        lambda recipient: recipient.th_learning_ticket_id.id == ticket_id
                    )
                    if zns_recipient:
                        zns_recipient.write({
                            "th_state_message_zns": status_message,
                            "th_sending_time": sent_time,
                            "th_receiving_time": delivery_time,
                        })

            # Ghi log
            background_tasks.add_task(
                write_log,
                fastapi,
                template_data,
                "success",
                round(time.perf_counter() - start, 4),
                "handle_zns_campaign_final_result",
            )

            # Đổi trạng thái sang hoàn thành
            campaign_sam.state = "done"

            return Response(status_code=200)

    except HTTPException as e:
        write_log(
            fastapi,
            template_data,
            "error",
            round(time.perf_counter() - start, 4),
            "handle_zns_campaign_final_result",
            str(e),
        )
        raise e

    except Exception as e:
        write_log(
            fastapi,
            template_data,
            "error",
            round(time.perf_counter() - start, 4),
            "handle_zns_campaign_final_result",
            str(e),
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))