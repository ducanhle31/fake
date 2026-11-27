import logging

from odoo import models, fields, api
from odoo.exceptions import ValidationError
import requests
import datetime
from datetime import timedelta, time
import pytz

_logger = logging.getLogger(__name__)

class ZnsCampaign(models.Model):
    _inherit = "th.zns.campaign"

    start_time_campaign = fields.Datetime(string="Thời gian bắt đầu chiến dịch", store=True, copy=False)
    is_show_manual_campaign = fields.Boolean(
        string="Hiện nút lấy kết quả thủ công", 
        help="Trường để hiện Button lấy kết quả chiến dịch thủ công sau 30 phút kể từ lúc đang triển khai chiến dịch!",
        compute="_compute_show_result_campaign_button")
    th_scheduled_send = fields.Datetime(string="Lên lịch gửi", copy=False)

    # ==============================
    # LOGGING HELPER
    # ==============================
    def write_log(
        self,
        input_data: object,
        state: str,
        # duration: str,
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
                    "th_input_data": str(input_data),
                    "th_function_call": function_name,
                    "is_log_fast_api": True,
                    # "th_fastapi_endpoint_id": self.id,
                    # "th_time_response": duration,
                }
            )
            self.env.cr.commit()
        except Exception as e:
            self.env.cr.rollback()
            _logger.exception('%s', f"[LOG][ERROR] Ghi log thất bại: {str(e)}")

    def action_waiting_internal(self):
        for rec in self:
            # [x] Logic kiểm tra dữ liệu người dùng
            # Bắt đầu xử lý danh sách người nhận
            if not rec.th_recipient_count:
                raise ValidationError("Vui lòng thêm ít nhất 1 người nhận vào chiến dịch!")

            # Lấy các param mà template yêu cầu (bắt buộc phải có)
            required_params = rec.th_zns_template_id.th_template_param_ids.filtered(
                lambda p: not p.th_accept_null
            )

            # Lấy cấu hình mapping của các param này
            config_list = self.env["th.zns.config.param"].search([
                ("th_param_id", "in", required_params.mapped("th_param_id").ids)
            ])
            config_map = {conf.th_param_id.id: conf for conf in config_list}

            missing_info = []

            for recipient in rec.th_recipient_ids:
                # --- Chuẩn hóa số điện thoại ---
                phone = (recipient.th_phone_number or "").strip()
                if not phone:
                    missing_info.append(
                        f"Người nhận {recipient.display_name or recipient.id} thiếu Số điện thoại"
                    )
                    continue

                # --- Kiểm tra người nhận có đủ các param bắt buộc không ---
                missing_params = set()
                for template_param in required_params:
                    param_id = template_param.th_param_id.id
                    mapping = config_map.get(param_id)

                    if not mapping:
                        missing_params.add(template_param.th_key_param)
                        continue

                    field_name = mapping.th_field_id.sudo().name
                    sub_field_name = mapping.th_sub_field_id.name if mapping.th_sub_field_id else None

                    value = getattr(recipient, field_name, False)
                    if mapping.is_many2one and sub_field_name and value:
                        value = getattr(value, sub_field_name, False)

                    if not value:
                        missing_params.add(template_param.th_key_param)

                # Sau khi duyệt hết, nếu có thiếu thì raise lỗi chung
                if missing_params:
                    raise ValidationError(
                        "Danh sách người nhận thiếu dữ liệu cho các tham số bắt buộc: " + ", ".join(sorted(missing_params))
                    )

            # Nếu có người thiếu dữ liệu thì báo lỗi tổng hợp
            if missing_info:
                raise ValidationError("Không thể gửi chiến dịch do thiếu dữ liệu:\n" + "\n".join(missing_info))

            # [x] Logic cảnh báo
            # Nếu chiến dịch mới có lịch gửi và lịch gửi trong hôm nay
            if not rec.th_scheduled_send or (rec.th_scheduled_send and rec.th_scheduled_send.date() == fields.Date.today()):
                Recipient = self.env["th.zns.recipient"].sudo()

                phones = list(set(rec.th_recipient_ids.mapped("th_phone_number")))
                if not phones:
                    return

                today = fields.Date.today()
                tz = pytz.timezone(self.env.user.tz or "Asia/Ho_Chi_Minh")

                start_dt = tz.localize(datetime.datetime.combine(today, time.min)).astimezone(pytz.utc).replace(tzinfo=None)
                end_dt   = tz.localize(datetime.datetime.combine(today, time.max)).astimezone(pytz.utc).replace(tzinfo=None)

                # 1. Đã gửi
                done_map = {
                    r["th_phone_number"]: r["th_phone_number_count"]
                    for r in Recipient.read_group(
                        [
                            ("th_phone_number", "in", phones),
                            ("th_state_message_zns", "=", "1"),
                            ("th_receiving_time", ">=", start_dt),
                            ("th_receiving_time", "<=", end_dt),
                            ("th_campaign_id", "!=", rec.id),
                        ],
                        ["th_phone_number"],
                        ["th_phone_number"],
                    )
                }

                # 2. Chờ triển khai
                waiting_map = {
                    r["th_phone_number"]: r["th_phone_number_count"]
                    for r in Recipient.read_group(
                        [
                            ("th_phone_number", "in", phones),
                            ("th_campaign_id.state", "=", "waiting_inprogress"),
                            ("th_campaign_id.th_scheduled_send", ">=", start_dt),
                            ("th_campaign_id.th_scheduled_send", "<=", end_dt),
                            ("th_campaign_id", "!=", rec.id),
                        ],
                        ["th_phone_number"],
                        ["th_phone_number"],
                    )
                }

                # 3. Đang triển khai
                inprog_map = {
                    r["th_phone_number"]: r["th_phone_number_count"]
                    for r in Recipient.read_group(
                        [
                            ("th_phone_number", "in", phones),
                            ("th_campaign_id.state", "=", "in_progress"),
                            ("th_campaign_id.start_time_campaign", ">=", start_dt),
                            ("th_campaign_id.start_time_campaign", "<=", end_dt),
                            ("th_campaign_id", "!=", rec.id),
                        ],
                        ["th_phone_number"],
                        ["th_phone_number"],
                    )
                }

                # 4. Cộng thêm campaign hiện tại
                current_map = {}
                for r in rec.th_recipient_ids:
                    current_map[r.th_phone_number] = current_map.get(r.th_phone_number, 0) + 1

                # 5. Check
                for phone in phones:
                    total = (
                        done_map.get(phone, 0)
                        + waiting_map.get(phone, 0)
                        + inprog_map.get(phone, 0)
                        + current_map.get(phone, 0)
                    )
                    if total > 2:
                        raise ValidationError(f"Cảnh báo: Số điện thoại {phone} vượt giới hạn 2 tin/ngày")

            # Gọi API sang BE Zalo để tính tiền chiến dịch
            rec._call_api_compute_campaign_price()
        res = super(ZnsCampaign, self).action_waiting_internal()

        return res

    def _call_api_compute_campaign_price(self):
        self.ensure_one()

        # Tìm API Server đang deploy
        api_server = self.env["th.api.server"].search(
            domain=[("state", "=", "deploy"), ("th_type", "=", "zns_campaign")],
            limit=1
        )

        data = {
            "template_sam_id": str(self.th_zns_template_id.id if self.th_zns_template_id else ""),
            "campaign_sam_id": str(self.id),
            "th_recipient_count": str(self.th_recipient_count or 0),
        }

        if not api_server:
            msg = "Lỗi không tìm thấy cấu hình API Server cho tính giá chiến dịch!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="_call_api_compute_campaign_price",
            )
            return

        headers = {
            "X-API-KEY": api_server.th_api_key,
            "username": api_server.th_user_api,
            "Content-Type": "application/json",
        }
        url = f"{api_server.th_url_api}{api_server.th_api_root}/campaign_zns/estimate"

        try:
            response = requests.post(url=url, json=data, headers=headers, timeout=10)

            if response.status_code in (200, 201):
                try:
                    json_resp = response.json()
                except Exception as e:
                    msg = f"Lỗi phản hồi không phải JSON hợp lệ ({str(e)})!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="_call_api_compute_campaign_price",
                    )
                    return

                if json_resp.get("status") == "success":
                    total_expenses = json_resp.get("total_expenses", 0)
                    self.th_expected_costs = total_expenses

                    msg = f"Tính tiền chiến dịch thành công: {total_expenses} VND"
                    self.write_log(
                        state="success",
                        description=msg,
                        input_data=data,
                        function_name="_call_api_compute_campaign_price",
                    )

                    # Gửi thông báo popup
                    self.env["bus.bus"]._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {
                            "title": "Thông báo",
                            "message": msg,
                            "sticky": False,
                            "warning": False,
                        },
                    )
                else:
                    msg = json_resp.get("message", "BE Zalo trả về lỗi!")
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="_call_api_compute_campaign_price",
                    )
            else:
                msg = f"Lỗi {response.status_code}: {response.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=data,
                    function_name="_call_api_compute_campaign_price",
                )

        except requests.exceptions.RequestException as e:
            msg = f"Lỗi hệ thống khi gọi API: {str(e)}!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="_call_api_compute_campaign_price",
            )

    def action_get_status_zns_campaign(self):
        for rec in self:
            rec.get_status_zns_campaign(rec.id)

    # Hàm lấy trạng thái chi tiết chiến dịch gửi tin tin thủ công
    def get_status_zns_campaign(self, campagin_sam_id):
        self.ensure_one()

        # Tìm API Server tương ứng
        api_server = self.env["th.api.server"].search(
            domain=[("state", "=", "deploy"), ("th_type", "=", "zns_campaign")], limit=1
        )
        if not api_server:
            msg = "Lỗi không tìm thấy cấu hình API Server đang hoạt động!"
            self.write_log(
                state="error",
                description=msg,
                input_data=None,
                function_name="get_status_zns_campaign",
            )
            return {"status_code": 500, "message": msg}

        headers = {
            "X-API-KEY": api_server.th_api_key,
            "username": api_server.th_user_api,
            "Content-Type": "application/json",
        }
        # url = "https://webhook.site/d29af658-9fa3-46d1-9571-8e0273a17af5"
        url = f"{api_server.th_url_api}{api_server.th_api_root}/campaign_send_message_zns/{campagin_sam_id}"

        try:
            json_resp = requests.get(url=url, headers=headers, timeout=10)
            if json_resp.status_code == 200:
                try:
                    response = json_resp.json()
                except:
                    msg = f"Lỗi: Phản hồi không phải JSON hợp lệ!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=None,
                        function_name="get_status_zns_campaign",
                    )
                    return {"status_code": 502, "message": msg}

                # Todo: Viết logic

                status = response.get("status")
                data = response.get("data")

                if status == "pending":
                    for item in data:
                        status_message = str(item.get("status_message_zns"))
                        sent_time = datetime.datetime.fromtimestamp(int(item.get("sent_time"))/1000) if item.get("sent_time") else False
                        delivery_time = datetime.datetime.fromtimestamp(int(item.get("delivery_time"))/1000) if item.get("delivery_time") else False
                        ticket_id = int(item.get("tracking_id"))
                        if self.th_tuition_ticket_ids:
                            ticket = self.env["th.tuition.ticket"].sudo().browse(ticket_id)
                            if ticket.exists():
                                ticket.write(
                                    {
                                        "th_state_message_zns": status_message,
                                        "th_sending_time": sent_time,
                                        "th_receiving_time": delivery_time,
                                    }
                                )
                            # Cập nhật kết quả gửi tin cho người nhận bên ZNS
                            zns_recipient = self.env["th.zns.recipient"].sudo().search(
                                [("th_campaign_id", "=", campagin_sam_id), ("th_tuition_ticket_id", "=", ticket_id)],
                                limit=1
                            )
                            if zns_recipient:
                                zns_recipient.write({
                                    "th_state_message_zns": status_message,
                                    "th_sending_time": sent_time,
                                    "th_receiving_time": delivery_time,
                                })
                        elif self.th_learning_ticket_ids:
                            ticket = self.env["th.learning.ticket"].sudo().browse(ticket_id)
                            if ticket.exists():
                                ticket.write(
                                    {
                                        "th_state_message_zns": status_message,
                                        "th_sending_time": sent_time,
                                        "th_receiving_time": delivery_time,
                                    }
                                )
                            # Cập nhật kết quả gửi tin cho người nhận bên ZNS
                            zns_recipient = self.env["th.zns.recipient"].sudo().search(
                                [("th_campaign_id", "=", campagin_sam_id), ("th_learning_ticket_id", "=", ticket_id)],
                                limit=1
                            )
                            if zns_recipient:
                                zns_recipient.write({
                                    "th_state_message_zns": status_message,
                                    "th_sending_time": sent_time,
                                    "th_receiving_time": delivery_time,
                                })
                    # Thông báo thành công và ghi log
                    msg = "Lấy trạng thái chi tiết chiến dịch gửi tin tin thủ công thành công"
                    self.env["bus.bus"]._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {
                            "title": "Thông báo",
                            "message": msg,
                            "sticky": False,
                            "warning": False,
                        },
                    )
                    self.write_log(
                        state="success",
                        description=msg,
                        input_data=None,
                        function_name="get_status_zns_campaign",
                    )
            else:
                msg = f"Lỗi {json_resp.status_code}: {json_resp.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=None,
                    function_name="get_status_zns_campaign",
                )
                return {"status_code": json_resp.status_code, "message": msg}
        except requests.exceptions.RequestException as e:
            msg = f"Lỗi hệ thống khi gọi API: {str(e)}!"
            self.write_log(
                state="error",
                description=msg,
                input_data=None,
                function_name="get_status_zns_campaign",
            )
            return {"status_code": 500, "message": msg}

    # Ghi đè hàm xử lý nút "Duyệt" trên chiến dịch
    def action_in_progress(self):
        for rec in self:
            if rec.state not in ("waiting_internal", "waiting_inprogress"):
                continue

            # Lấy các param mà template yêu cầu (bắt buộc phải có)
            required_params = rec.th_zns_template_id.th_template_param_ids.filtered(
                lambda p: not p.th_accept_null
            )

            # Lấy cấu hình mapping của các param này
            config_list = self.env["th.zns.config.param"].search([
                ("th_param_id", "in", required_params.mapped("th_param_id").ids)
            ])
            config_map = {conf.th_param_id.id: conf for conf in config_list}

            data = []
            missing_info = []

            # Bắt đầu xử lý danh sách người nhận
            if not rec.th_recipient_count:
                raise ValidationError("Vui lòng thêm ít nhất 1 người nhận vào chiến dịch!")

            for recipient in rec.th_recipient_ids:
                # --- Chuẩn hóa số điện thoại ---
                phone = (recipient.th_phone_number or "").strip()
                if not phone:
                    missing_info.append(
                        f"Người nhận {recipient.display_name or recipient.id} thiếu Số điện thoại"
                    )
                    continue
                if phone.startswith("0"):
                    phone = "84" + phone[1:]

                # --- Gom dữ liệu người nhận ---
                template_data = {}

                # Chỉ lấy các thông tin có trong template
                for template_param in required_params:
                    param_id = template_param.th_param_id.id
                    mapping = config_map.get(param_id)

                    if mapping:
                        field_name = mapping.th_field_id.sudo().name
                        sub_field_name = mapping.th_sub_field_id.name if mapping.th_sub_field_id else None
                        field_value = getattr(recipient, field_name, False)

                        if mapping.is_many2one and sub_field_name and field_value:
                            field_value = getattr(field_value, sub_field_name, False)

                        # Nếu có giá trị thì thêm vào template_data
                        if field_value:
                            template_data[template_param.th_key_param] = field_value

                # --- Kiểm tra người nhận có đủ các param bắt buộc không ---
                missing_params = set()
                for template_param in required_params:
                    param_id = template_param.th_param_id.id
                    mapping = config_map.get(param_id)

                    if not mapping:
                        missing_params.add(template_param.th_key_param)
                        continue

                    field_name = mapping.th_field_id.sudo().name
                    sub_field_name = mapping.th_sub_field_id.name if mapping.th_sub_field_id else None

                    value = getattr(recipient, field_name, False)
                    if mapping.is_many2one and sub_field_name and value:
                        value = getattr(value, sub_field_name, False)

                    if not value:
                        missing_params.add(template_param.th_key_param)

                # Sau khi duyệt hết, nếu có thiếu thì raise lỗi chung
                if missing_params:
                    raise ValidationError(
                        "Danh sách người nhận thiếu dữ liệu cho các tham số bắt buộc: " + ", ".join(sorted(missing_params))
                    )

                # Nếu người nhận không bị lỗi, thêm vào danh sách gửi
                if not any(
                        f"Người nhận {recipient.display_name or recipient.id}" in msg
                        for msg in missing_info
                ):
                    tracking_id = (
                            recipient.th_tuition_ticket_id.id
                            or recipient.th_learning_ticket_id.id
                    )

                    data.append(
                        {
                            "phone": phone,
                            "template_data": template_data,
                            "tracking_id": str(tracking_id),
                        }
                    )

            #Nếu có người thiếu dữ liệu thì báo lỗi tổng hợp
            if missing_info:
                raise ValidationError("Không thể gửi chiến dịch do thiếu dữ liệu:\n" + "\n".join(missing_info))

            # Gán logic cập nhật trạng thái khi lên lịch gửi chiến dịch
            if rec.th_scheduled_send and rec.th_scheduled_send > fields.Datetime.now():
                if rec.state != "waiting_inprogress":
                    rec.state = "waiting_inprogress"
                continue

            # Build payload gửi API
            payload = {
                "oa_id": str(rec.th_oa_id.th_oa_zalo),
                "campaign_name": rec.name,
                "template_sam_id": str(rec.th_zns_template_id.id),
                "campaign_sam_id": str(rec.id),
                "data": data,
            }

            # Gửi chiến dịch ZNS qua API
            rec.create_zns_campaign_zalo(payload)

    # Hàm Request tạo chiến dịch gửi tin ZNS
    def create_zns_campaign_zalo(self, data):
        self.ensure_one()

        # Tìm API Server tương ứng
        api_server = self.env["th.api.server"].search(
            domain=[("state", "=", "deploy"), ("th_type", "=", "zns_campaign")], limit=1
        )
        if not api_server:
            msg = "Lỗi không tìm thấy cấu hình API Server đang hoạt động!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="create_zns_campaign_zalo",
            )
            return {"status_code": 500, "message": msg}

        headers = {
            "X-API-KEY": api_server.th_api_key,
            "username": api_server.th_user_api,
            "Content-Type": "application/json",
        }
        url = f"{api_server.th_url_api}{api_server.th_api_root}/campaign_send_message_zns/create"
        # url = "https://webhook.site/e034dfa0-f1a9-4f4b-bf13-65cc98da08bf"

        try:
            json_resp = requests.post(url=url, json=data, headers=headers, timeout=10)

            # Kiểm tra phản hồi
            if json_resp.status_code == 404:
                
                msg = f"Lỗi {json_resp.status_code}: {json_resp.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=data,
                    function_name="create_zns_campaign_zalo",
                )
                self.env["bus.bus"]._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Thông báo",
                        "message": msg,
                        "sticky": False,
                        "warning": False,
                    },
                )
                return {"status_code": json_resp.status_code, "message": msg}

            elif json_resp.status_code in (200,201):

                try:
                    response = json_resp.json()
                except:
                    msg = f"Lỗi: Phản hồi không phải JSON hợp lệ!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="create_zns_campaign_zalo",
                    )
                    return {"status_code": 502, "message": msg}

                if response.get("code") in [200, "200"]:
                    # Cập nhật trạng thái chiến dịch sang đang triển khai
                    self.state = "in_progress"
                    # Thông báo thành công và ghi log
                    msg = response.get("message")

                    self.write_log(
                        state="success",
                        description=msg,
                        input_data=data,
                        function_name="create_zns_campaign_zalo",
                    )
                    self.env["bus.bus"]._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {
                            "title": "Thông báo",
                            "message": msg,
                            "sticky": False,
                            "warning": False,
                        },
                    )
                elif response.get("code") in [404, "404"]:
                    # Thông báo lỗi và ghi log
                    msg = response.get("message")
                    self.env["bus.bus"]._sendone(
                        self.env.user.partner_id,
                        "simple_notification",
                        {
                            "title": "Thông báo",
                            "message": msg,
                            "sticky": False,
                            "warning": True,
                        },
                    )
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="create_zns_campaign_zalo",
                    )
                else:
                    # Thông báo lỗi và ghi log
                    msg = f"Lỗi {json_resp.status_code}: {json_resp.reason}!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="create_zns_campaign_zalo",
                    )
            else:
                # Thông báo lỗi và ghi log
                msg = f"Lỗi {json_resp.status_code}: {json_resp.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=data,
                    function_name="create_zns_campaign_zalo",
                )
                self.env["bus.bus"]._sendone(
                    self.env.user.partner_id,
                    "simple_notification",
                    {
                        "title": "Thông báo",
                        "message": msg,
                        "sticky": False,
                        "warning": False,
                    },
                )
        except requests.exceptions.RequestException as e:
            msg = f"Lỗi hệ thống khi gọi API: {str(e)}!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="create_zns_campaign_zalo",
            )
            return {"status_code": 500, "message": msg}

    # Ghi đè hàm write
    def write(self, values):
        if values.get("state") == "in_progress" and not values.get("start_time_campaign"):
            values["start_time_campaign"] = fields.Datetime.now()
        return super().write(values)

    # Hàm tính toán hiển thị nút kết quả chiến dịch sau 30 phút kẻ từ lúc chiến dịch bắt đầu triển khai
    @api.depends("start_time_campaign")
    def _compute_show_result_campaign_button(self):
        current_time = fields.Datetime.now()
        for rec in self:
            if rec.state == "in_progress" and rec.start_time_campaign:
                delta = current_time - rec.start_time_campaign
                rec.is_show_manual_campaign = delta >= timedelta(minutes=30)
            else:
                rec.is_show_manual_campaign = False

    # Hàm kiểm tra lịch triển khai chiến dịch nếu có
    @api.constrains("th_scheduled_send")
    def _constrain_th_scheduled_send(self):
        for rec in self:
            if rec.th_scheduled_send and rec.th_scheduled_send < fields.Datetime.now():
                raise ValidationError("Thời điểm gửi phải lớn hơn thời điểm hiện tại")

    # Hàm triển khai chiến dịch tự động nếu có đặt lịch
    @api.model
    def cron_run_scheduled_campaign(self):
        # Lấy thời điểm hiện tại
        now = fields.Datetime.now()
        # Lấy danh sách chiến dịch ở trạng thái chờ gửi và đã đến thời gian gửi
        campaigns = self.search([("state", "=", "waiting_inprogress"), ("th_scheduled_send", "<=", now)])
        # Gọi hàm triển khai chiến dịch
        for campaign in campaigns:
            campaign.action_in_progress()

