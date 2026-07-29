from odoo import models, api
from odoo.exceptions import ValidationError, UserError
import requests
import logging

_logger = logging.getLogger(__name__)


class ThArea(models.Model):
    _inherit = "th.area"

    def _log_api(self, state, description, input_data, function_name, status_code=None):
        """Ghi log call API"""
        log_data = {
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_input_data': str(input_data),
            'th_function_call': function_name,
            'is_log_fast_api': True,
        }
        if status_code:
            log_data['th_description'] = f"{description} (Status: {status_code})"
        self.env['th.log.api'].create(log_data)

    def _send_notification(self, title, message, warning=False):
        """Gửi notification cho user"""
        try:
            self.env['bus.bus']._sendone(
                self.env.user.partner_id,
                "simple_notification",
                {
                    "title": title,
                    "message": message,
                    "sticky": warning if warning else 'info',
                    "warning": warning if warning else 'info'
                }
            )
        except Exception as e:
            _logger.error(f"Lỗi khi gửi notification: {str(e)}")

    def _connect_server_api(self):
        """Kết nối đến server API"""
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )
        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            self._log_api('error', msg, {}, '_connect_server_api')
            self._send_notification("Lỗi", msg, warning=True)
            return None, None
        headers = {
            'Content-Type': 'application/json',
            'api-key': th_api.th_api_key or ''
        }
        return th_api, headers

    def _handle_api_request(self, method, url, data, function_name, headers, timeout=10):
        """
        Xử lý API request và exception handling
        """
        response = None

        try:
            if method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            response.raise_for_status()

            response_data = response.json()
            if response_data.get('status') == 'success':            
                msg = f"Thao tác thành công khu vực ứng tuyển trên hệ thống form."
                self._send_notification("Thông báo", msg)
                self._log_api('success', msg, data, function_name, response_data.get('status'))
                return {"status_code": response.status_code, "message": msg}
            else:
                msg = f"Lỗi từ API: {response_data.get('message', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, function_name, response_data.get('status'))
                self._send_notification("Lỗi API", msg, warning=True)
                return {"status_code": response.status_code, "message": msg}

        except requests.exceptions.Timeout:
            msg = "Timeout khi kết nối đến hệ thống form. Vui lòng thử lại."
            self._log_api('error', msg, data, function_name)
            self._send_notification("Lỗi Timeout", msg, warning=True)
            return {"status_code": 408, "message": msg}

        except requests.exceptions.HTTPError as e:
            status_code = response.status_code if response else 500
            msg = f"Lỗi HTTP {status_code} Area: {str(e)}"
            self._log_api('error', msg, data, function_name, status_code)
            self._send_notification("Lỗi API", msg, warning=True)
            return {"status_code": status_code, "message": msg}

        except requests.exceptions.RequestException as e:
            msg = f"Lỗi kết nối Area: {str(e)}"
            status_code = response.status_code if response else 500
            self._log_api('error', msg, data, function_name, status_code)
            self._send_notification("Lỗi Kết Nối", msg, warning=True)
            return {"status_code": status_code, "message": msg}

        except Exception as e:
            msg = f"Lỗi không xác định Area: {str(e)}"
            self._log_api('error', msg, data, function_name)
            self._send_notification("Lỗi", msg, warning=True)
            _logger.exception(f"Lỗi không xác định trong {function_name}")
            return {"status_code": 500, "message": msg}

    @api.model
    def create(self, values):
        rec = super(ThArea, self).create(values)
        for res in rec:
            if not self._context.get('th_test_import', False):
                data = {
                    "id_sam": res.id,
                    "name": res.name or "",
                    "code": res.th_area_code or "",
                }
                res.create_area(data)
        return rec

    def write(self, values):
        rec = super(ThArea, self).write(values)
        for res in self:
            data = {
                "name": res.name or "",
                "code": res.th_area_code or "",
            }
            if not self._context.get('th_test_import', False):
                res.update_area(data, res.id)
        return rec

    def unlink(self):
        for rec in self:
            self.delete_area(rec.id)
        return super(ThArea, self).unlink()

    def create_area(self, data):
        """
        Tạo khu vực đến hệ thống form thông qua API.
        """
        th_api, headers = self._connect_server_api()
        if not th_api or not headers:
            return {"status_code": 500, "message": "Không thể kết nối đến API server"}
        url = f"{th_api.th_url_api}{th_api.th_api_root}/areas"
        return self._handle_api_request('POST', url, data, 'create_area', headers)

    def update_area(self, data, area_id):
        """
        Cập nhật khu vực đến hệ thống form thông qua API.
        """
        th_api, headers = self._connect_server_api()
        if not th_api or not headers:
            return {"status_code": 500, "message": "Không thể kết nối đến API server"}
        url = f"{th_api.th_url_api}{th_api.th_api_root}/areas/{area_id}"
        return self._handle_api_request('PUT', url, data, 'update_area', headers)

    def delete_area(self, area_id):
        """
        Xóa khu vực trên hệ thống form thông qua API.
        """
        th_api, headers = self._connect_server_api()
        if not th_api or not headers:
            return {"status_code": 500, "message": "Không thể kết nối đến API server"}
        url = f"{th_api.th_url_api}{th_api.th_api_root}/areas/{area_id}"
        return self._handle_api_request('DELETE', url, {'area_id': area_id}, 'delete_area', headers)