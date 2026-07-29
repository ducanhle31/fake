# -*- coding: utf-8 -*-

from odoo import models, api, _
import logging
import time

_logger = logging.getLogger(__name__)


class BaseModel(models.AbstractModel):
    _inherit = 'base'

    def export_data(self, fields_to_export):
        """
        Ghi đè xuất khẩu_data để áp dụng các quy tắc mặt nạ dữ liệu khi th_apply_to_exports = true

        : Param List Fields_to_export: Danh sách các trường để xuất
        : return: Dict có dữ liệu
        : rtype: Dict
        """
        
        # Lấy dữ liệu export của base
        start_time = time.time()
        result = super(BaseModel, self).export_data(fields_to_export)
        
        # Kiểm tra xem model hiện tại có rule masking với th_apply_to_exports = True không
        masking_rule = self._get_export_masking_rule()
        
        if not masking_rule:
            return result
        
        # Áp dụng masking cho dữ liệu export
        try:
            masked_result = self._apply_export_masking(result, masking_rule, fields_to_export)
            export_duration = time.time() - start_time
            # Tạo lịch sử export
            self._create_export_history(
                export_type='excel', 
                record_count=len(self),
                field_names=fields_to_export,
                masking_rule=masking_rule,
                export_duration=export_duration,
                status='success'
            )
            return masked_result
        except Exception as e:
            export_duration = time.time() - start_time
            
            # Tạo lịch sử export với trạng thái failed
            self._create_export_history(
                export_type='excel',
                record_count=len(self),
                field_names=fields_to_export,
                masking_rule=masking_rule,
                export_duration=export_duration,
                status='failed',
                error_message=str(e)
            )
            return result
    
    def _get_export_masking_rule(self):
        """
        Tìm masking rule cho model hiện tại với th_apply_to_exports = True
        và xác nhận theo th_scope, th_user_ids, th_group_ids
        :return: masking rule record hoặc False
        """
        try:
            # Tìm ir.model record của model hiện tại
            ir_model = self.sudo().env['ir.model'].search([('model', '=', self._name)], limit=1)
            if not ir_model:
                return False
            
            # Lấy user hiện tại
            current_user = self.sudo().env.user
            
            # Tìm tất cả masking rule với th_apply_to_exports = True
            masking_rules = self.sudo().env['th.data.masking.rule'].search([
                ('model_id', '=', ir_model.id),
                ('th_apply_to_exports', '=', True),
                ('active', '=', True)
            ])
            
            if not masking_rules:
                return False
            
            # Lọc masking rule theo th_scope
            applicable_rules = self.env['th.data.masking.rule']
            
            for rule in masking_rules:
                is_applicable = False
                
                if rule.th_scope == 'all':
                    # Áp dụng cho tất cả người dùng
                    is_applicable = True
                
                elif rule.th_scope == 'user':
                    # Chỉ áp dụng cho người dùng được chỉ định
                    if current_user.id in rule.th_user_ids.ids:
                        is_applicable = True
                
                elif rule.th_scope == 'group':
                    # Chỉ áp dụng cho nhóm người dùng được chỉ định
                    user_groups = current_user.groups_id
                    if any(group.id in rule.th_group_ids.ids for group in user_groups):
                        is_applicable = True
                
                elif rule.th_scope == 'user_in_group':
                    # Áp dụng cho người dùng chỉ định hoặc thuộc nhóm được chỉ định
                    user_in_specified_users = current_user.id in rule.th_user_ids.ids
                    user_groups = current_user.groups_id
                    user_in_specified_groups = any(group.id in rule.th_group_ids.ids for group in user_groups)
                    
                    if user_in_specified_users or user_in_specified_groups:
                        is_applicable = True
                
                if is_applicable:
                    applicable_rules |= rule
            
            if not applicable_rules:
                return False
            
            # Xử lý trường hợp có nhiều rule thỏa mãn điều kiện
            if len(applicable_rules) > 1:
                _logger.info(f"Tìm thấy {len(applicable_rules)} masking rules áp dụng cho user {current_user.name} trên model {self._name}")
                
                # Ưu tiên theo thứ tự: user > user_in_group > group > all
                priority_order = ['user', 'user_in_group', 'group', 'all']
                
                for scope in priority_order:
                    rules_with_scope = applicable_rules.filtered(lambda r: r.th_scope == scope)
                    if rules_with_scope:
                        if len(rules_with_scope) > 1:
                            # Nếu vẫn có nhiều rule cùng scope, chọn rule có id nhỏ nhất (tạo trước)
                            selected_rule = rules_with_scope.sorted('id')[0]
                            _logger.info(f"Chọn masking rule ID {selected_rule.id} (scope: {scope}) cho model {self._name}")
                            return selected_rule
                        else:
                            _logger.info(f"Chọn masking rule ID {rules_with_scope.id} (scope: {scope}) cho model {self._name}")
                            return rules_with_scope
            
            # Nếu chỉ có 1 rule thỏa mãn
            return applicable_rules
            
        except Exception as e:
            _logger.warning(f"Lỗi khi lấy masking rule cho model {self._name}: {str(e)}")
            return False
    
    def _apply_export_masking(self, export_result, masking_rule, fields_to_export):
        """
        Áp dụng masking cho dữ liệu export
        
        :param dict export_result: kết quả export gốc
        :param masking_rule: th.data.masking.rule record
        :param list fields_to_export: danh sách field được export
        :return: kết quả export đã được mask
        """
        datas = export_result.get('datas', [])
        if not datas:
            return export_result
        
        # Lấy danh sách rule lines có strategy
        rule_lines = masking_rule.th_data_masking_rule_line_ids.filtered(
            lambda line: line.th_strategy_id and line.field_id
        )
        
        if not rule_lines:
            return export_result
        
        # Tạo mapping từ field name đến column index trong export
        field_index_map = {}
        for i, field_path in enumerate(fields_to_export):
            if field_path and len(field_path) > 0:
                field_name = field_path[0] if isinstance(field_path, list) else field_path
                # Xử lý trường hợp field_path là string hoặc list
                if isinstance(field_path, str):
                    field_name = field_path
                elif isinstance(field_path, list) and field_path:
                    field_name = field_path[0]
                else:
                    continue
                    
                field_index_map[field_name] = i
        
        # Tạo mapping từ field name đến masking strategy
        field_strategy_map = {}
        for rule_line in rule_lines:
            field_name = rule_line.sudo().field_id.name
            if field_name in field_index_map:
                field_strategy_map[field_name] = rule_line.th_strategy_id

        if not field_strategy_map:
            return export_result
        
        # Apply masking cho từng row
        masked_datas = []
        for row in datas:
            masked_row = list(row)  # Tạo copy của row
            
            for field_name, strategy in field_strategy_map.items():
                column_index = field_index_map[field_name]
                if column_index < len(masked_row):
                    original_value = masked_row[column_index]
                    try:
                        # Sử dụng strategy để mask value
                        masked_value = strategy._mask_value(original_value, rule_lines.filtered(
                            lambda l: l.field_id.name == field_name
                        )[0].field_type)
                        masked_row[column_index] = masked_value
                    except Exception as e:
                        _logger.warning(f"Lỗi khi mask field {field_name} với giá trị {original_value}: {str(e)}")
            
            masked_datas.append(masked_row)
        
        # Return kết quả với dữ liệu đã được mask
        return {'datas': masked_datas}

    def _create_export_history(self, export_type, record_count, field_names=None, 
                              masking_rule=None, export_duration=0, status='success', 
                              error_message=None, **kwargs):
        """
        Tạo lịch sử export
        
        :param export_type: Loại export
        :param record_count: Số lượng bản ghi
        :param field_names: Danh sách tên trường
        :param masking_rule: Thông tin về masking rules
        :param export_duration: Thời gian thực hiện (giây)
        :param status: Trạng thái export
        :param error_message: Thông báo lỗi (nếu có)
        :param kwargs: Các thông tin bổ sung
        """
        if not masking_rule:
            masking_rule = {'masking_required': False, 'applied_rules': []}
        
        # Chuẩn bị dữ liệu cho history
        history_vals = {
            'export_duration': export_duration,
            'error_message': error_message,
            'notes': kwargs.get('notes'),
            'ip_address': self._get_client_ip(),
            'user_agent': self._get_user_agent(),
            'file_size': kwargs.get('file_size', 0),
        }
        
        # Thêm các thông tin bổ sung từ kwargs
        for key, value in kwargs.items():
            if key not in history_vals and hasattr(self.env['th.data.masking.export.history'], key):
                history_vals[key] = value
        
        # Tạo lịch sử export
        self.env['th.data.masking.export.history'].create_export_history(
            model_name=self._name,
            export_type=export_type,
            record_count=record_count,
            field_names=field_names,
            masking_rules=masking_rule.ids,
            status=status,
            **history_vals
        )
    def _get_client_ip(self):
        """Lấy IP address của client"""
        request = self.env.context.get('request')
        if request and hasattr(request, 'httprequest'):
            return request.httprequest.environ.get('REMOTE_ADDR')
        return None
    
    def _get_user_agent(self):
        """Lấy User Agent của client"""
        request = self.env.context.get('request')
        if request and hasattr(request, 'httprequest'):
            return request.httprequest.environ.get('HTTP_USER_AGENT')
        return None