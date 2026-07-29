from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
import logging
import requests
from uuid import uuid4

_logger = logging.getLogger(__name__)


class ThGraduationSystem(models.Model):
    _inherit = "th.graduation.system"
    
    uuid = fields.Char(string="UUID", readonly=True, copy=False, index=True)

    
    def _log_api(self, state, description, input_data, function_name, status_code=None):
        """Ghi log call API"""
        try:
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
            self.env['th.log.api'].sudo().create(log_data)
        except Exception as e:
            _logger.error(f"Lỗi ghi log API: {str(e)}")
    
    def _send_notification(self, title, message, warning=False):
        """Gửi thông báo cho user"""
        notification_type = 'warning' if warning else 'success'
        
        self.env['bus.bus']._sendone(
            self.env.user.partner_id,
            'simple_notification',
            {
                'type': notification_type,
                'title': title,
                'message': message,
                'sticky': warning,
            }
        )
        
        
        
    def _get_api_config(self):
        """Lấy cấu hình API server"""
        th_api = self.env['th.api.server'].search(
            [('state', '=', 'deploy'), ('th_type', '=', 'form')],
            limit=1, order='id desc'
        )
        if not th_api:
            msg = "Không tìm thấy cấu hình API server đang hoạt động."
            _logger.warning(msg)
            self._log_api('error', msg, {}, '_get_api_config')
            raise UserError(msg)
        
        headers = {
            "Authorization": th_api.th_api_key,
            "Content-Type": "application/json"
        }
        return th_api, headers
    
    def _call_api(self, method, url, data, function_name, headers, timeout=10):
        """Xử lý request API"""
        response = None
        try:
            if method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)
            else:
                raise ValueError(f"HTTP method không hợp lệ: {method}")

            response.raise_for_status()
            
            # Validate JSON response
            try:
                response_data = response.json()
            except ValueError:
                raise ValidationError(f"Response không phải JSON hợp lệ: {response.text}")
            
            if response_data.get('status') == 'success':            
                msg = f"Đồng bộ hệ thống tốt nghiệp thành công lên hệ thống form."
                self._log_api('success', msg, data, function_name, response.status_code)
                self._send_notification("Đồng bộ thành công", msg, warning=False)
                
            else:
                msg = f"Lỗi từ API: {response_data.get('message', 'Không rõ lỗi')}"
                self._log_api('error', msg, data, function_name, response.status_code)
                raise UserError(msg)
            
        except requests.exceptions.Timeout:
            msg = "Timeout khi kết nối đến hệ thống form. Vui lòng thử lại."
            self._log_api('error', msg, data, function_name, 408)
            raise UserError(msg)
        
        except requests.exceptions.HTTPError as e:
            status_code = response.status_code if response else 500
            msg = f"Lỗi HTTP {status_code}: {str(e)}"
            self._log_api('error', msg, data, function_name, status_code)
            raise UserError(msg)
        
        except requests.RequestException as e:
            msg = f"Lỗi kết nối API: {str(e)}"
            self._log_api('error', msg, data, function_name)
            raise UserError(msg)

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để đồng bộ lên hệ thống form"""
        # Tạo UUID nếu chưa có
        for vals in vals_list:
            if not vals.get('uuid'):
                vals['uuid'] = str(uuid4())
        
        records = super(ThGraduationSystem, self).create(vals_list)
        
        try:
            th_api, headers = self._get_api_config()
            url = f"{th_api.th_url_api}{th_api.th_api_root}/graduation_systems"
            
            for record in records:
                data = {
                    'name': record.name,
                    'th_description': record.th_description or '',
                    'th_graduation_samp_id': record.uuid,
                }
                
                try:
                    self._call_api('POST', url, data, 'create_graduation_system', headers)
                except UserError as e:
                    _logger.warning(f"Không thể đồng bộ hệ thống tốt nghiệp {record.name}: {str(e)}")
                    
        except Exception as e:
            _logger.error(f"Lỗi đồng bộ hệ thống tốt nghiệp: {str(e)}")
        
        return records
    
    def write(self, vals):
        """Override write để đồng bộ lên hệ thống form"""
        result = super(ThGraduationSystem, self).write(vals)
        
        try:
            th_api, headers = self._get_api_config()
            url = f"{th_api.th_url_api}{th_api.th_api_root}/graduation_systems"
            
            for record in self:
                if not record.uuid:
                    _logger.warning(f"hệ thống tốt nghiệp {record.name} không có UUID, bỏ qua đồng bộ")
                    continue
                    
                data = {
                    "name": record.name,
                    "th_description": record.th_description or '',
                }
                
                try:
                    self._call_api('PUT', f"{url}/{record.uuid}", data, 'update_graduation_system', headers)
                except UserError as e:
                    _logger.warning(f"Không thể đồng bộ hệ thống tốt nghiệp {record.name}: {str(e)}")
                    
        except Exception as e:
            _logger.error(f"Lỗi đồng bộ hệ thống tốt nghiệp: {str(e)}")
        
        return result
    
    def unlink(self):
        """Override unlink để đồng bộ lên hệ thống form"""
        graduation_systems_data = [(rec.uuid, rec.name) for rec in self if rec.uuid]
        
        result = super(ThGraduationSystem, self).unlink()
        
        # Đồng bộ xóa lên API
        try:
            th_api, headers = self._get_api_config()
            url = f"{th_api.th_url_api}{th_api.th_api_root}/graduation_systems"
            
            for uuid, name in graduation_systems_data:
                try:
                    self._call_api('DELETE', f"{url}/{uuid}", {}, 'delete_graduation_system', headers)
                except UserError as e:
                    _logger.warning(f"Không thể xóa hệ thống tốt nghiệp {name} trên form: {str(e)}")
                    
        except Exception as e:
            _logger.error(f"Lỗi đồng bộ xóa hệ thống tốt nghiệp: {str(e)}")
        
        return result