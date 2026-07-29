import os
import re
import time
import pytz
import odoo
import psycopg2
import tempfile
import logging
import subprocess
from datetime import datetime, timedelta
from odoo import api, fields, models, tools, _
from odoo.exceptions import UserError
from odoo.service import db


_logger = logging.getLogger(__name__)


class DatabaseMaskedBackup(models.Model):
    _name = 'th.database.masked.backup'
    _description = 'Sao lưu Cơ sở Dữ liệu đã mask'
    _rec_name = 'th_filename'
    _order = 'create_date desc'

    th_filename = fields.Char(string='Tên tệp', readonly=True)
    th_file_size = fields.Integer(string='Kích thước Tệp (KB)', readonly=True)
    th_backup_format = fields.Selection([
        ('zip', 'ZIP (bao gồm filestore)'),
        ('dump', 'Chỉ SQL')
    ], string='Định dạng', default='zip', required=True)
    th_status = fields.Selection([
        ('draft', 'Nháp'),
        ('running', 'Đang chạy'),
        ('done', 'Hoàn thành'),
        ('failed', 'Thất bại')
    ], string='Trạng thái', default='draft', readonly=True)
    th_backup_path = fields.Char(string='Đường dẫn Sao lưu', readonly=True)
    th_masked_field_count = fields.Integer(string='Số model đã mask', readonly=True)
    th_duration = fields.Float(string='Thời gian (phút)', readonly=True)
    th_note = fields.Text(string='Ghi chú')
    create_date = fields.Datetime(string='Được tạo', readonly=True)
    th_masked_rules_ids = fields.Many2many('th.data.masking.rule', string='Quy tắc mask đã Áp dụng', readonly=True)
    th_log = fields.Html(string='Nhật ký Thực thi')
    
    def action_download_backup(self):
        """Tải xuống tệp sao lưu"""
        self.ensure_one()
        
        if not self.th_backup_path or not os.path.exists(self.th_backup_path):
            raise UserError(_("Không tìm thấy tệp sao lưu. Có thể đã bị xóa."))
            
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/th_database.masked.backup/{self.id}/backup_file?download=true',
            'target': 'self',
        }
    
    @api.model
    def cleanup_old_backups(self, days=7):
        """Dọn dẹp các bản sao lưu cũ hơn số ngày đã chỉ định"""
        cutoff_date = fields.Datetime.now() - timedelta(days=days)
        old_backups = self.search([
            ('create_date', '<', cutoff_date),
            ('th_status', 'in', ['done', 'failed'])
        ])
        
        for backup in old_backups:
            if backup.th_backup_path and os.path.exists(backup.th_backup_path):
                try:
                    os.unlink(backup.th_backup_path)
                    _logger.info(f"Đã xóa tệp sao lưu cũ: {backup.th_backup_path}")
                except OSError as e:
                    _logger.error(f"Lỗi xóa tệp sao lưu {backup.th_backup_path}: {e}")
                    
        old_backups.write({'th_backup_path': False})
        
    def add_to_log(self, message):
        """Thêm thông điệp vào nhật ký sao lưu với dấu thời gian"""
        timestamp = fields.Datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {message}\n"
        
        current_log = self.th_log or ""
        self.write({'th_log': current_log + log_entry})
        _logger.info(f"Sao lưu {self.id}: {message}")