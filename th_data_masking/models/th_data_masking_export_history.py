# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from datetime import datetime
import json

class DataMaskingExportHistory(models.Model):
    _name = 'th.data.masking.export.history'
    _description = 'Lịch sử kiểm tra Export Data với Data Masking'
    _order = 'create_date desc'

    name = fields.Char(string='Tên hiển thị', compute='_compute_name', store=True)
    
    # Thông tin cơ bản
    th_user_id = fields.Many2one('res.users', string='Người thực hiện', required=True, default=lambda self: self.env.user, ondelete='cascade')
    th_export_date = fields.Datetime(string='Thời gian Export', required=True, default=fields.Datetime.now)
    th_model_id = fields.Many2one('ir.model', string='Model được Export', required=True, ondelete='cascade')
    th_model_name = fields.Char(related='th_model_id.model', string='Tên Model', store=True)
    
    # Thông tin về export
    th_export_type = fields.Selection([
        ('excel', 'Excel'),
        ('csv', 'CSV'),
        ('xml', 'XML'),
        ('json', 'JSON'),
        ('other', 'Khác')
    ], string='Loại Export', required=True)
    
    th_record_count = fields.Integer(string='Số lượng bản ghi', required=True)
    th_field_names = fields.Text(string='Danh sách trường', help='Danh sách các trường được export (JSON format)')
    
    # Thông tin về masking
    th_masking_applied = fields.Boolean(string='Đã áp dụng Masking', default=False)
    th_masking_rule_ids = fields.Many2many('th.data.masking.rule', 
                                       relation='export_history_masking_rule_rel',
                                       column1='export_history_id', 
                                       column2='masking_rule_id',
                                       string='Quy tắc Masking được áp dụng')
    th_masked_field_count = fields.Integer(string='Số trường được Mask', compute='_compute_masked_field_count', store=True)
    
    # Chi tiết masking
    th_masking_details = fields.Text(string='Chi tiết Masking', help='Chi tiết về các trường và chiến lược masking được áp dụng (JSON format)')
    
    # Trạng thái và kết quả
    th_status = fields.Selection([
        ('success', 'Thành công'),
        ('failed', 'Thất bại'),
        ('warning', 'Cảnh báo')
    ], string='Trạng thái', required=True, default='success')
    
    th_error_message = fields.Text(string='Thông báo lỗi')
    th_notes = fields.Text(string='Ghi chú')
    
    # Thông tin bổ sung
    th_ip_address = fields.Char(string='Địa chỉ IP')
    th_user_agent = fields.Char(string='User Agent')
    th_file_size = fields.Float(string='Kích thước file (MB)')
    th_export_duration = fields.Float(string='Thời gian thực hiện (giây)')
    
    @api.depends('th_model_id', 'th_export_date', 'th_user_id')
    def _compute_name(self):
        for record in self:
            try:
                if record.th_model_id and record.th_export_date:
                    date_str = record.th_export_date.strftime('%d/%m/%Y %H:%M')
                    model_name = record.th_model_id.name or record.th_model_name or 'Unknown Model'
                    user_name = record.th_user_id.name if record.th_user_id else 'Unknown User'
                    record.name = f"{model_name} - {date_str} - {user_name}"
                else:
                    record.name = _("Export History")
            except Exception:
                record.name = _("Export History")
    
    @api.depends('th_masking_rule_ids')
    def _compute_masked_field_count(self):
        for record in self:
            total_fields = 0
            for rule in record.th_masking_rule_ids:
                total_fields += len(rule.th_data_masking_rule_line_ids)
            record.th_masked_field_count = total_fields
    
    def get_field_names_list(self):
        """Trả về danh sách tên trường từ JSON"""
        if self.th_field_names:
            try:
                return json.loads(self.th_field_names)
            except (json.JSONDecodeError, ValueError):
                return []
        return []
    
    def get_masking_details_dict(self):
        """Trả về chi tiết masking từ JSON"""
        if self.th_masking_details:
            try:
                return json.loads(self.th_masking_details)
            except (json.JSONDecodeError, ValueError):
                return {}
        return {}
    
    def set_field_names_list(self, field_list):
        """Lưu danh sách tên trường vào JSON"""
        self.th_field_names = json.dumps(field_list) if field_list else False
    
    def set_masking_details_dict(self, details_dict):
        """Lưu chi tiết masking vào JSON"""
        self.th_masking_details = json.dumps(details_dict) if details_dict else False
    
    @api.model
    def create_export_history(self, model_name, export_type, record_count, field_names=None, 
                            masking_rules=None, status='success', **kwargs):
        """
        Tạo lịch sử export data
        
        :param model_name: Tên model được export
        :param export_type: Loại export (excel, csv, xml, json, other)
        :param record_count: Số lượng bản ghi
        :param field_names: Danh sách tên trường
        :param masking_rules: Danh sách ID của masking rules được áp dụng
        :param status: Trạng thái (success, failed, warning)
        :param kwargs: Các thông tin bổ sung khác
        :return: Record lịch sử được tạo
        """
        # Tìm model_id
        model_id = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
        if not model_id:
            raise ValueError(f"Không tìm thấy model: {model_name}")
        
        # Chuẩn bị dữ liệu
        vals = {
            'th_model_id': model_id.id,
            'th_export_type': export_type,
            'th_record_count': record_count,
            'th_status': status,
            'th_masking_applied': bool(masking_rules),
        }
        
        # Thêm các thông tin bổ sung
        for key, value in kwargs.items():
            if hasattr(self, key):
                vals[key] = value
        
        # Tạo record
        history = self.create(vals)
        
        # Cập nhật field_names và masking_rules sau khi tạo
        if field_names:
            history.set_field_names_list(field_names)
        
        if masking_rules:
            history.th_masking_rule_ids = [(6, 0, masking_rules)]
            
            # Tạo chi tiết masking
            masking_details = {}
            for rule in history.th_masking_rule_ids:
                rule_details = {
                    'rule_name': rule.name,
                    'scope': rule.th_scope,
                    'fields': []
                }
                
                for line in rule.th_data_masking_rule_line_ids:
                    field_detail = {
                        'field_name': line.field_id.name,
                        'field_label': line.field_id.field_description,
                        'strategy': line.th_strategy_id.name if line.th_strategy_id else None,
                        'is_unique': line.th_is_unique,
                    }
                    rule_details['fields'].append(field_detail)
                
                masking_details[rule.id] = rule_details
            
            history.set_masking_details_dict(masking_details)
        
        return history
    
    def action_view_masking_rules(self):
        """Xem chi tiết các quy tắc masking được áp dụng"""
        if not self.th_masking_rule_ids:
            return {'type': 'ir.actions.act_window_close'}
        
        return {
            'name': _('Quy tắc Masking được áp dụng'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.data.masking.rule',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', self.th_masking_rule_ids.ids)],
            'context': {'create': False, 'edit': False},
        }
    
    def action_view_export_details(self):
        """Xem chi tiết export"""
        return {
            'name': _('Chi tiết Export'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.data.masking.export.history',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    