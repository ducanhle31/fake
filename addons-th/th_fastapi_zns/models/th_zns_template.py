import logging

from odoo import models, api
from odoo.exceptions import ValidationError
import requests, json, base64

_logger = logging.getLogger(__name__)


class ZnsTemplate(models.Model):
    _inherit = "th.zns.template"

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

    def action_internal_waiting(self):
        res = super(ZnsTemplate, self).action_internal_waiting()
        for rec in self:
            # Gọi API tính giá mẫu
            rec._compute_template_price_from_be_zalo()

        return res

    def _compute_template_price_from_be_zalo(self):
        """Gọi API sang BE Zalo để tính giá mẫu"""
        self.ensure_one()

        # Tìm API Server tương ứng
        api_server = self.env["th.api.server"].search(
            domain=[("state", "=", "deploy"), ("th_type", "=", "zns_template")],
            limit=1
        )

        data = {
            "th_template_type": str(self.th_template_type or ""),
            "th_footer_button": []
        }
        for btn in self.th_footer_button:
            data["th_footer_button"].append([0, 0, {"th_type": btn.th_type}])

        if not api_server:
            msg = "Lỗi không tìm thấy cấu hình API Server cho việc tính giá mẫu!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="_compute_template_price_from_be_zalo",
            )
            return

        headers = {
            "X-API-KEY": api_server.th_api_key,
            "username": api_server.th_user_api,
            "Content-Type": "application/json",
        }
        url = f"{api_server.th_url_api}{api_server.th_api_root}/estimate_template_zns"

        try:
            response = requests.post(url=url, json=data, headers=headers, timeout=10)

            if response.status_code in (200, 201):
                try:
                    json_resp = response.json()
                except Exception as e:
                    msg = f"Lỗi: Phản hồi không phải JSON hợp lệ ({str(e)})!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="_compute_template_price_from_be_zalo",
                    )
                    return

                if json_resp.get("error") == 0:
                    total_price = json_resp.get("total_price", 0)
                    self.th_cost_template = total_price

                    msg = f"Tính giá mẫu thành công: {total_price} {json_resp.get('currency', '')}"
                    self.write_log(
                        state="success",
                        description=msg,
                        input_data=data,
                        function_name="_compute_template_price_from_be_zalo",
                    )
                else:
                    msg = json_resp.get("message", "BE Zalo trả về lỗi!")
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="_compute_template_price_from_be_zalo",
                    )
            else:
                msg = f"Lỗi {response.status_code}: {response.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=data,
                    function_name="_compute_template_price_from_be_zalo",
                )

        except requests.exceptions.RequestException as e:
            msg = f"Lỗi hệ thống khi gọi API: {str(e)}!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="_compute_template_price_from_be_zalo",
            )

    def get_params_from_template(self):
        # Lấy danh sách tất cả các params
        th_params = self.env["th.zns.param"].search([]).mapped("th_key")
        #
        rs = set()
        # Lấy danh sách components có thể có param
        th_components = [
            self.th_body_title,
            self.th_body_paragraph_1,
            self.th_body_paragraph_2,
            self.th_body_paragraph_3,
            self.th_body_paragraph_4,
            str(int(self.th_bank_amount)) if self.th_bank_amount else "",
            self.th_bank_transfer_note,
        ]  
        # Nối thành đoạn văn và kiểm tra params trong nó
        p = " ".join(component or "" for component in th_components)
        for param in th_params:
            if f"<{param}>" in p:
                rs.add(param)
        # Lấy biến động trên table line
        rs.update(self.th_body_table_line_ids.mapped("th_param_id.th_key"))
        return list(rs)

    def _get_field_base64(self, field_name):
        """
        Trả về chuỗi base64 (str) của field Binary bất kỳ.
        Hỗ trợ cả 2 trường hợp: lưu cột trực tiếp hoặc lưu ir.attachment.
        """
        self.ensure_one()
        field = self._fields.get(field_name)
        if not field:
            return ""  # hoặc raise

        # Trường hợp dùng attachment
        if getattr(field, "attachment", False):
            att = self.env["ir.attachment"].sudo().search([
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("res_field", "=", field_name),
            ], limit=1, order="id desc")  # lấy bản mới nhất
            b64 = att.datas if att else False
        else:
            # Lưu trực tiếp ở cột
            b64 = getattr(self, field_name, False)

        if not b64:
            return ""
        # ORM có thể trả bytes; chuẩn hoá về str
        return b64.decode("utf-8") if isinstance(b64, (bytes, bytearray)) else b64

    # Ghi đè hàm chuyển trạng thái từ waiting --> oa_waiting
    def action_oa_waiting(self):
        for rec in self:
            # Kiểm tra và cập nhật phê duyệt
            template_approval = rec.th_zns_template_approval_ids.filtered(
                lambda r: r.user_id.id == rec.env.uid
            )
            if template_approval:
                template_approval.write({"th_is_approved": True})
            else:
                raise ValidationError("Chỉ những người có trong danh sách duyệt mới được duyệt!")
            # Kiểm tra tất cả người trong danh sách duyệt
            if all(t.th_is_approved for t in rec.th_zns_template_approval_ids):
                # Chuyển đổi trạng thái
                if rec.state == "waiting":
                    data = {}
                    # Từ Sam gửi request sang BE Zalo để yêu cầu tạo mẫu hoặc sửa mẫu
                    if rec.th_template_type == "3":
                        # Todo: Header
                        """
                            TODO: Những việc cần làm:
                            [ ] Thêm Logo Dark vào request
                        """
                        header = {
                            "components": [
                                {
                                    "LOGO": {
                                        "light": {
                                            "type": "IMAGE",
                                            "media_id": rec._get_field_base64(
                                                "th_header_logo"
                                            ),
                                        },
                                        "dark": {
                                            "type": "IMAGE",
                                            "media_id": rec._get_field_base64(
                                                "th_header_logo_dark"
                                            ),
                                        },
                                    }
                                },
                            ]
                        }
                        # Todo: Body
                        body = {}
                        body_components = [
                            {"TITLE": {"value": rec.th_body_title}},
                        ]
                        # Kiểm tra có paragraph không
                        if rec.th_body_paragraph_1:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_1}}
                            )
                        if rec.th_body_paragraph_2:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_2}}
                            )
                        if rec.th_body_paragraph_3:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_3}}
                            )
                        if rec.th_body_paragraph_4:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_4}}
                            )
                        # Kiểm tra có bảng params không
                        rows = []
                        if rec.th_body_table_line_ids:
                            for table_line in rec.th_body_table_line_ids:
                                rows.append(
                                    {
                                        "value": f"<{table_line.th_param_id.th_key}>",
                                        "title": table_line.name,
                                    }
                                )
                            if rows:
                                body_components.append({"TABLE": {"rows": rows}})
                        # Append payment
                        body_components.append(
                            {
                                "PAYMENT": {
                                    "bank_code": str(rec.th_bank_id.zip),
                                    "account_name": rec.th_bank_account_holder,
                                    "bank_account": rec.th_bank_account_number,
                                    "amount": str(int(rec.th_bank_amount)),
                                    "note": rec.th_bank_transfer_note,
                                }
                            }
                        )
                        body["components"] = body_components

                        # Todo: Footer
                        items = []
                        if rec.th_footer_button:
                            for button in rec.th_footer_button:
                                items.append(
                                    {
                                        "content": button.th_action or "",
                                        "type": int(button.th_type),
                                        "title": button.name or "",
                                    }
                                )

                        layout = {
                            "header": header,
                            "body": body,
                        }

                        if items:
                            layout["footer"] = {
                                "components": [{"BUTTONS": {"items": items}}]
                            }

                        # Todo: Params
                        params = []
                        if rec.th_template_param_ids:
                            for param in rec.th_template_param_ids:
                                params.append(
                                    {
                                        "type": param.th_param_id.name,
                                        "name": param.th_key_param,
                                        "sample_value": param.th_default_value,
                                    }
                                )

                        data = {
                            "oa_id": str(rec.th_oa_id.th_oa_zalo),
                            "template_name": rec.name,
                            "template_type": rec.th_template_type,
                            "tag": rec.th_tag,
                            "layout": layout,
                            "params": params,
                            "template_sam_id": str(rec.id),
                        }
                    else:
                        # Todo: Header
                        header = {}
                        if rec.th_header_image:
                            header = {
                                "components": [
                                    {
                                        "IMAGES": {
                                            "items": [
                                                {"type": "IMAGE", "media_id": rec._get_field_base64("th_header_image")},
                                            ]
                                        }
                                    },
                                ]
                            }
                        elif rec.th_header_logo:
                            header = {
                                "components": [
                                    {
                                        "LOGO": {
                                            "light": {
                                                "type": "IMAGE",
                                                "media_id": rec._get_field_base64("th_header_logo"),
                                            },
                                            "dark": {
                                                "type": "IMAGE",
                                                "media_id": rec._get_field_base64("th_header_logo_dark"),
                                            },
                                        }
                                    },
                                ]
                            }
                        # Todo: Body
                        body = {}
                        body_components = [
                            {"TITLE": {"value": rec.th_body_title}},
                        ]
                        # Kiểm tra có paragraph không
                        if rec.th_body_paragraph_1:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_1}}
                            )
                        if rec.th_body_paragraph_2:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_2}}
                            )
                        if rec.th_body_paragraph_3:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_3}}
                            )
                        if rec.th_body_paragraph_4:
                            body_components.append(
                                {"PARAGRAPH": {"value": rec.th_body_paragraph_4}}
                            )
                        # Kiểm tra có bảng params không
                        rows = []
                        if rec.th_body_table_line_ids:
                            for table_line in rec.th_body_table_line_ids:
                                rows.append(
                                    {
                                        "value": f"<{table_line.th_param_id.th_key}>",
                                        "title": table_line.name,
                                    }
                                )
                            if rows:
                                body_components.append({"TABLE": {"rows": rows}})

                        body["components"] = body_components

                        # Todo: Footer
                        items = []
                        if rec.th_footer_button:
                            for button in rec.th_footer_button:
                                items.append(
                                    {
                                        "content": button.th_action or "",
                                        "type": int(button.th_type),
                                        "title": button.name or "",
                                    }
                                )

                        layout = {
                            "header": header,
                            "body": body,
                        }

                        if items:
                            layout["footer"] = {
                                "components": [{"BUTTONS": {"items": items}}]
                            }

                        # Todo: Params
                        params = []
                        if rec.th_template_param_ids:
                            for param in rec.th_template_param_ids:
                                params.append(
                                    {
                                        "type": param.th_param_id.name,
                                        "name": param.th_key_param,
                                        "sample_value": param.th_default_value,
                                    }
                                )

                        data = {
                            "oa_id": str(rec.th_oa_id.th_oa_zalo),
                            "template_name": rec.name,
                            "template_type": rec.th_template_type,
                            "tag": rec.th_tag,
                            "layout": layout,
                            "params": params,
                            "template_sam_id": str(rec.id),
                        }

                    if rec.th_zalo_template_id:
                        data["template_OA_id"] = str(rec.th_zalo_template_id)

                    # Gọi hàm gửi request tạo chiến dịch
                    rec.send_zns_template_be_zalo(data)

    def write(self, values):
        res = super(ZnsTemplate, self).write(values)

        # Tạo và cập nhật mẫu lên BE Zalo
        for rec in self:
            if rec.state == "draft":
                # Lấy danh sách các biến động trong template
                key_params = rec.get_params_from_template()  
                # if len(key_params) <= 0:
                #     raise ValidationError("Vui lòng vào Preview mẫu để cấu hình mẫu")
                for key in key_params:
                    param = self.env["th.zns.param"].search([("th_key","=",key)], limit=1)
                    if param.th_key not in rec.th_template_param_ids.mapped("th_key_param"):
                        self.env["th.zns.template.param"].create({
                            "th_param_id": param.id,
                            "th_key_param": key,
                            "th_template_id": rec.id
                        })
        
        return res

    def send_zns_template_be_zalo(self, data):
        self.ensure_one()

        # Tìm API Server tương ứng
        api_server = self.env["th.api.server"].search(
            domain=[("state", "=", "deploy"), ("th_type", "=", "zns_template")], limit=1
        )
        if not api_server:
            msg = "Lỗi không tìm thấy cấu hình API Server đang hoạt động!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="action_oa_waiting",
            )
            return {"status_code": 500, "message": msg}
        headers = {
            "X-API-KEY": api_server.th_api_key,
            "username": api_server.th_user_api,
            "Content-Type": "application/json",
        }
        url = f"{api_server.th_url_api}{api_server.th_api_root}/template_zns"
        # url = "https://webhook.site/04b11800-5e49-4694-b5ee-952c0fe48f3f"
        try:
            response = requests.post(url=url, json=data, headers=headers, timeout=10)

            # Kiểm tra phản hồi
            if response.status_code == 404:
            
                msg = f"Lỗi {response.status_code}: {response.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=data,
                    function_name="send_zns_template_be_zalo",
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
                return {"status_code": response.status_code, "message": msg}
            elif response.status_code in (200, 201):
                try:
                    json_resp = response.json()
                except:
                    msg = f"Lỗi: Phản hồi không phải JSON hợp lệ!"
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="send_zns_template_be_zalo",
                    )
                    return {"status_code": 502, "message": msg}   
                # Lấy kết quả phản hồi
                error = json_resp.get("error")  
                if error == 0:
                    # Thành công mới chuyển trạng thái
                    # self.state = "oa_waiting"
                    # Thông báo thành công và ghi log
                    msg = "BE Zalo tiếp nhận mẫu thành công và chờ gửi lên ZCA"
                    self.write_log(
                        state="success",
                        description=msg,
                        input_data=data,
                        function_name="send_zns_template_be_zalo",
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
                else:
                    msg = json_resp.get("message")
                    self.write_log(
                        state="error",
                        description=msg,
                        input_data=data,
                        function_name="send_zns_template_be_zalo",
                    )
                    return {"status_code": 400, "message": msg}
            else:
                msg = f"Lỗi {response.status_code}: {response.reason}!"
                self.write_log(
                    state="error",
                    description=msg,
                    input_data=None,
                    function_name="send_zns_template_be_zalo",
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
                return {"status_code": response.status_code, "message": msg}
        except requests.exceptions.RequestException as e:
            msg = f"Lỗi hệ thống khi gọi API: {str(e)}!"
            self.write_log(
                state="error",
                description=msg,
                input_data=data,
                function_name="send_zns_template_be_zalo",
            )
            return {"status_code": 500, "message": msg}
