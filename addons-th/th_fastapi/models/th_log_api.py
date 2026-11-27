# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import timedelta, datetime


class ThLogAPI(models.Model):
    _inherit = 'th.log.api'

    th_fastapi_endpoint_id = fields.Many2one("fastapi.endpoint", string='Endpoint')

    th_endpoint = fields.Char('API Endpoint', index=True)
    th_function_call = fields.Char('Hàm gọi', index=True)
    th_method = fields.Selection([
        ('GET', 'GET'),
        ('POST', 'POST'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
        ('CRON', 'CRON'),
    ], string='HTTP Method', index=True)

    th_system_source = fields.Char(string='Hệ thống gửi', index=True)
    th_system_target = fields.Char(string='Hệ thống nhận', index=True)

    th_url = fields.Text('URL đầy đủ')
    th_prepare_time = fields.Float(
        'Thời gian chuẩn bị (ms)', digits=(10, 2),
        help='Thời gian chuẩn bị request')
    th_request_time = fields.Float(
        'Thời gian HTTP request (ms)', digits=(10, 2),
        help='Thời gian gửi và nhận HTTP response')
    th_processing_time = fields.Float(
        'Thời gian xử lý tại đích (ms)', digits=(10, 2),
        help='Thời gian xử lý tại hệ thống đích')
    th_total_time = fields.Float(
        'Tổng thời gian (ms)', digits=(10, 2),
        help='Tổng thời gian end-to-end')

    th_response_size = fields.Integer('Kích thước response (bytes)')
    th_error_details = fields.Text('Chi tiết lỗi')
    th_is_slow = fields.Boolean(
        'Chậm', compute='_compute_performance_flags', store=True)
    th_is_very_slow = fields.Boolean(
        'Rất chậm', compute='_compute_performance_flags', store=True)
    th_performance_level = fields.Selection([
        ('excellent', 'Xuất sắc (< 100ms)'),
        ('good', 'Tốt (100-500ms)'),
        ('average', 'Trung bình (500ms-1s)'),
        ('slow', 'Chậm (1-3s)'),
        ('very_slow', 'Rất chậm (> 3s)'),
    ], string='Mức hiệu suất', compute='_compute_performance_flags', store=True)

    # Response trả về từ endpoint
    th_response_data = fields.Text('Response trả về', help='Nội dung response từ endpoint API')

    @api.depends('th_total_time', 'state')
    def _compute_performance_flags(self):
        THRESHOLDS = [
            (100,  'excellent', False, False),
            (500,  'good',      False, False),
            (1000, 'average',   False, False),
            (3000, 'slow',      True,  False),
            (float('inf'), 'very_slow', True,  True), 
        ]
        for record in self:
            if record.state == 'error':
                record.th_performance_level = False
                record.th_is_slow = False
                record.th_is_very_slow = False
                continue
            
            total_time = record.th_total_time or 0.0
            for limit, level, is_slow, is_very_slow in THRESHOLDS:
                if total_time < limit:
                    record.th_performance_level = level
                    record.th_is_slow = is_slow
                    record.th_is_very_slow = is_very_slow
                    break

    @api.model
    def th_cleanup_old_logs(self, days_to_keep=90, batch_size=500):
        """
        Dọn dẹp các bản ghi log quá 90 ngày.
        Được gọi bởi cronjob tự động.
        """
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        domain = [('create_date', '<', cutoff_date)]

        all_ids = self.search(domain).ids
        if not all_ids:
            return 0

        for i in range(0, len(all_ids), batch_size):
            batch_ids = all_ids[i:i + batch_size]
            self.with_delay(
                description=f"Xóa log API cũ batch {i // batch_size + 1}",
                channel='root.default',
            )._th_delete_log_batch(batch_ids)

        return len(all_ids)

    def _th_delete_log_batch(self, ids):
        """
        Xóa một batch log theo danh sách id.
        """
        records = self.browse(ids).exists()
        records.unlink()
        
