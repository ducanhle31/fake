# -*- coding: utf-8 -*-
from odoo import fields, models, api
from odoo.exceptions import UserError
import requests
import logging
import time
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)


class CrmLeadAffiliate(models.Model):
    """
    Kế thừa model crm.lead để đồng bộ cơ hội có mã affiliate sang B2B
    """
    _inherit = "crm.lead"

    th_b2b_sync_status = fields.Selection([
        ('pending', 'Chờ đồng bộ'),
        ('synced', 'Đã đồng bộ'),
        ('modified', 'Đã sửa, chờ đồng bộ'),
        ('error', 'Lỗi')
    ], string='Trạng thái đồng bộ B2B', default='pending', copy=False)
    th_b2b_opportunity_id = fields.Integer('ID cơ hội B2B', copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        """
        Kế thừa hàm create: Nếu bản ghi mới có th_affiliate_code,
        thực hiện gửi Request (POST) ngay lập tức sang B2B.
        """
        records = super(CrmLeadAffiliate, self).create(vals_list)
        
        # Xử lý đồng bộ cho các bản ghi có th_affiliate_code
        for record in records:
            if record.th_affiliate_code and not self._context.get('th_sync', False):
                try:
                    record._sync_crm_opportunity_to_b2b(method='POST')
                except Exception as e:
                    _logger.error(f"Lỗi đồng bộ cơ hội CRM sang B2B: {str(e)}")
                    record.write({
                        'th_b2b_sync_status': 'error',
                    })
        
        return records
    
    def write(self, vals):
        """
        Kế thừa hàm write: Theo dõi thay đổi các trường quan trọng
        Nếu có thay đổi, chuyển trạng thái sang 'modified' để cronjob đồng bộ lại
        """
        tracked_fields = [
            'stage_id',
            'th_description',
            'description',
        ]
        
        # Kiểm tra xem có trường nào được theo dõi bị thay đổi không
        fields_changed = any(field in vals for field in tracked_fields)
        
        if fields_changed and not self._context.get('th_sync', False):
            for record in self:
                if record.th_affiliate_code and record.th_b2b_sync_status == 'synced':
                    vals['th_b2b_sync_status'] = 'modified'
        
        return super(CrmLeadAffiliate, self).write(vals)

    def _prepare_b2b_crm_opportunity_data(self):
        """
        Chuẩn bị dữ liệu CRM để gửi sang B2B
        Cấu trúc dữ liệu khớp với API endpoint opportunity_aff_router
        """
        self.ensure_one()
        
        # Tạo tên cơ hội
        name = 'Mới'
        if self.partner_id and self.partner_id.th_customer_code:
            name = self.partner_id.th_customer_code + ' - ' + (self.partner_id.name if self.partner_id else 'N/A')
        elif self.partner_id:
            name = self.partner_id.name
        elif self.contact_name:
            name = self.contact_name
        
        data = {
            'name': name,
            'th_customer_code': self.partner_id.th_customer_code if self.partner_id else '',
            'th_customer': self.partner_id.name if self.partner_id else self.contact_name or '',
            'th_email': self.email_from or '',
            'th_phone': self.phone or '',
            'th_description': self.th_description or self.description or '',
            'th_affiliate_code': self.th_affiliate_code or '',
            'th_status_category': self.th_status_group_id.name if self.th_status_group_id else '',
            'th_status_detail': self.th_status_detail_id.name if self.th_status_detail_id else '',
            'th_stage': self.stage_id.name if self.stage_id else '',
            'th_product_category': '',
            'th_products': '',
            'state': self.state or '',
            
            # Bộ tham số UTM
            'th_source_name': self.th_utm_source or '',
            'th_utm_campaign': self.th_utm_campaign or '',
            
            # Kho cơ hội
            'th_warehouse_lead': 'CRM',
            
            # Đánh dấu cơ hội trùng
            'th_is_a_duplicate_opportunity': False,
        }
        
        return self._sanitize_crm_values(data)

    def _sanitize_crm_values(self, values, default_empty=''):
        """
        Xử lý các giá trị None/False trong dictionary, thay thế bằng giá trị mặc định
        """
        if not values:
            return {}
        
        sanitized = {}
        for key, value in values.items():
            if value is None:
                sanitized[key] = default_empty
            elif isinstance(value, bool):
                sanitized[key] = value
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_crm_values(value, default_empty)
            elif isinstance(value, list):
                sanitized[key] = [
                    self._sanitize_crm_values(item, default_empty) if isinstance(item, dict)
                    else (default_empty if item is None else item)
                    for item in value
                ]
            else:
                sanitized[key] = value
        return sanitized

    def _get_b2b_api_server(self):
        """
        Lấy cấu hình API server B2B
        """
        th_api = self.env['th.api.server'].search([
            ('state', '=', 'deploy'),
            ('th_type', '=', 'b2b')
        ], limit=1, order='id desc')
        
        if not th_api:
            raise UserError("Không tìm thấy cấu hình API server B2B đang hoạt động!")
        
        return th_api

    def _sync_crm_opportunity_to_b2b(self, method='POST'):
        """
        Đồng bộ cơ hội CRM sang hệ thống B2B
        """
        self.ensure_one()
        
        if not self.th_affiliate_code:
            return False
        
        th_api = self._get_b2b_api_server()
        
        headers = {
            "api-key": th_api.th_api_key or th_api.th_password or "",
            "Content-Type": "application/json"
        }
        
        data = self._prepare_b2b_crm_opportunity_data()
        
        # Xác định endpoint và URL
        if method == 'PUT' and self.th_b2b_opportunity_id:
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/opportunity-aff/{self.th_b2b_opportunity_id}"
        else:
            url = f"{th_api.th_url_api}{th_api.th_api_root}/api/opportunity-aff"
            method = 'POST'
        
        start_time = time.perf_counter()
        
        try:
            response = requests.request(
                method=method,
                url=url,
                json=data,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Cập nhật trạng thái đồng bộ
            update_vals = {
                'th_b2b_sync_status': 'synced',
            }
            
            if result.get('id'):
                update_vals['th_b2b_opportunity_id'] = result.get('id')
            
            self.with_context(th_sync=True).write(update_vals)
            
            # Ghi log thành công với thông báo duplicate nếu có
            is_duplicate = result.get('is_duplicate', False)
            duplicate_note = " (Cơ hội đã tồn tại trên B2B)" if is_duplicate else ""
            description = f"Đồng bộ cơ hội CRM sang B2B ({method}) thành công{duplicate_note}. ID B2B: {result.get('id', 'N/A')}"
            self._create_crm_sync_log('success', data, description, time.perf_counter() - start_time, method)
            
            return result
            
        except requests.HTTPError as e:
            error_msg = str(e)
            try:
                error_content = response.json()
                error_msg = f"{e} - Details: {error_content}"
            except (ValueError, UnboundLocalError):
                pass
            
            self.with_context(th_sync=True).write({
                'th_b2b_sync_status': 'error',
            })
            
            self._create_crm_sync_log('error', data, error_msg, time.perf_counter() - start_time, method)
            raise UserError(f"Lỗi đồng bộ sang B2B: {error_msg}")
            
        except Exception as e:
            self.with_context(th_sync=True).write({
                'th_b2b_sync_status': 'error',
            })
            
            self._create_crm_sync_log('error', data, str(e), time.perf_counter() - start_time, method)
            raise

    def _create_crm_sync_log(self, state, input_data, description, duration, method):
        """
        Tạo log đồng bộ CRM
        """
        log_vals = {
            'state': state,
            'th_model': self._name,
            'th_description': description,
            'th_record_id': str(self.id),
            'th_input_data': str(input_data),
            'th_function_call': '_sync_crm_opportunity_to_b2b',
            'th_time_response': str(round(duration, 4)),
        }
        
        self.env['th.log.api'].sudo().create(log_vals)

    @api.model
    def cron_sync_crm_affiliate_opportunities_to_b2b(self):
        """
        Cronjob: Chạy định kỳ 1 ngày/lần để kiểm tra các bản ghi CRM có thay đổi.
        Nếu có cập nhật, gửi Request (Update) sang B2B.
        """
        _logger.info("Bắt đầu cronjob đồng bộ cơ hội CRM affiliate sang B2B...")
        
        time_now = datetime.now()
        
        domain = [
            ('th_affiliate_code', '!=', False),
            ('th_b2b_sync_status', 'in', ['error', 'modified'])
        ]
        
        records = self.search(domain)
        _logger.info(f"Tìm thấy {len(records)} bản ghi cần đồng bộ")
        
        success_count = 0
        error_count = 0
        
        for record in records:
            try:
                # Xác định method dựa trên trạng thái
                method = 'PUT' if record.th_b2b_opportunity_id else 'POST'
                record._sync_crm_opportunity_to_b2b(method=method)
                success_count += 1
                
            except Exception as e:
                _logger.error(f"Lỗi đồng bộ cơ hội CRM {record.id}: {str(e)}")
                error_count += 1
                continue
        
        _logger.info(f"Hoàn thành cronjob CRM: {success_count} thành công, {error_count} lỗi")
        return True
