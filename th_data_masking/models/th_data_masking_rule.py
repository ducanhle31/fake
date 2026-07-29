from odoo import api, fields, models, _
import json

class DataMaskingRule(models.Model):
    _name = 'th.data.masking.rule'
    _description = 'Quy tắc mask Dữ liệu'
    _order = 'model_id'

    name = fields.Char(string='Tên', compute='_compute_name', store=True)
    model_id = fields.Many2one('ir.model', string='Mô hình', required=True, ondelete='cascade')
    model_name = fields.Char(related='model_id.model', string='Tên Mô hình', store=True)
    th_db_table = fields.Char(string='Bảng Cơ sở Dữ liệu', compute='_compute_db_info', store=True)
    active = fields.Boolean(default=True)
    th_apply_to_backups = fields.Boolean(string='Áp dụng cho Sao lưu', default=True,
                                     help='Áp dụng quy tắc mask này khi tạo sao lưu cơ sở dữ liệu')
    th_apply_to_exports = fields.Boolean(string='Áp dụng cho export', default=True,
                                     help='Áp dụng quy tắc mask này khi export dữ liệu')
    th_notes = fields.Text(string='Ghi chú')
    th_model_id = fields.Many2one('ir.model', related='model_id', string='Model', store=True)
    
    th_field_ids = fields.Many2many('ir.model.fields', string='Trường dữ liệu', compute = "_compute_field_ids")
    th_data_masking_rule_line_ids = fields.One2many('th.data.masking.rule.line', 'th_data_masking_rule_id', string='Dòng Quy tắc Mask')
    th_scope = fields.Selection(string="Phạm vi áp dụng export", selection=[('all', 'Tất cả'), ('group', 'Nhóm người dùng'), ('user', 'Người dùng chỉ định'),('user_in_group', 'Nhóm người dùng, người dùng chỉ định')], default='all')
    th_domain_user_ids = fields.Many2many('res.users', string="Domain người dùng", compute='_compute_domain_user_ids')
    th_user_ids = fields.Many2many('res.users', string='Người dùng chỉ định')
    th_group_ids = fields.Many2many('res.groups', string='Nhóm người dùng', domain=[('category_id.name', '=', 'Data Masking')])
    
    @api.depends('th_data_masking_rule_line_ids.field_id')
    def _compute_field_ids(self):
        for rule in self:
            rule.th_field_ids = rule.th_data_masking_rule_line_ids.mapped('field_id')
    
    @api.depends('model_id.name', 'th_data_masking_rule_line_ids', 'th_scope', 'th_user_ids', 'th_group_ids')
    def _compute_name(self):
        for rule in self:
            if rule.model_id:
                field_count = len(rule.th_data_masking_rule_line_ids)
                base_name = f"Mask {rule.model_id.name}"
                
                if field_count > 0:
                    base_name += f" ({field_count} trường)"
                
                # Thêm thông tin scope để phân biệt các rule
                if rule.th_scope == 'user' and rule.th_user_ids:
                    user_names = ', '.join(rule.th_user_ids.mapped('name')[:2])  # Chỉ hiển thị 2 user đầu
                    if len(rule.th_user_ids) > 2:
                        user_names += f" +{len(rule.th_user_ids) - 2}"
                    base_name += f" - Users: {user_names}"
                elif rule.th_scope == 'group' and rule.th_group_ids:
                    group_names = ', '.join(rule.th_group_ids.mapped('name')[:2])  # Chỉ hiển thị 2 group đầu
                    if len(rule.th_group_ids) > 2:
                        group_names += f" +{len(rule.th_group_ids) - 2}"
                    base_name += f" - Groups: {group_names}"
                elif rule.th_scope == 'user_in_group':
                    scope_info = []
                    if rule.th_user_ids:
                        user_count = len(rule.th_user_ids)
                        scope_info.append(f"{user_count} users")
                    if rule.th_group_ids:
                        group_count = len(rule.th_group_ids)
                        scope_info.append(f"{group_count} groups")
                    if scope_info:
                        base_name += f" - {', '.join(scope_info)}"
                elif rule.th_scope == 'all':
                    base_name += " - All Users"
                
                rule.name = base_name
            else:
                rule.name = _("Quy tắc mask Mới")
                
    @api.depends('model_id')
    def _compute_db_info(self):
        for rule in self:
            if rule.model_id:
                # Lấy tên bảng cơ sở dữ liệu từ mô hình
                try:
                    model_obj = self.env[rule.model_id.model]
                    rule.th_db_table = model_obj._table
                except:
                    rule.th_db_table = False
            else:
                rule.th_db_table = False
                
    @api.onchange('th_apply_to_exports')
    def _onchange_th_apply_to_exports(self):
        if not self.th_apply_to_exports:
            self.th_scope = 'all'
            self.th_user_ids = False
            self.th_group_ids = False

    @api.depends('th_scope', 'th_group_ids')
    def _compute_domain_user_ids(self):
        for rec in self:
            user_ids = self.env['res.users'].search([]).ids 
            if rec.th_scope == 'user':
                rec.th_group_ids = False
                rec.th_domain_user_ids = user_ids
            elif rec.th_scope == 'user_in_group':
                if not rec.th_group_ids:
                    rec.th_domain_user_ids = user_ids
                else:
                    # Tạo domain để lọc người dùng thuộc các nhóm đã chọn
                    group_ids = rec.th_group_ids.ids
                    if group_ids:
                        rec.th_domain_user_ids = self.env['res.users'].search([('groups_id', 'in', group_ids)]).ids
                    else:
                        rec.th_domain_user_ids = user_ids
            else:
                rec.th_domain_user_ids = user_ids

    def get_sql_mask_statements(self):
        """
        Tạo câu lệnh SQL để mask dữ liệu theo quy tắc cho tất cả các trường trong rule lines
        
        :return: Danh sách câu lệnh SQL để thực thi mask
        """
        self.ensure_one()
        
        if not self.th_db_table or not self.th_data_masking_rule_line_ids:
            return []
        
        sql_statements = []
        
        # Lặp qua tất cả các rule lines
        for rule_line in self.th_data_masking_rule_line_ids:
            if not rule_line.field_id or not rule_line.th_strategy_id:
                continue
            
            try:
                # Lấy tên cột từ field
                model_obj = self.env[self.model_id.model]
                field_info = model_obj._fields.get(rule_line.field_id.name)
                
                if not field_info:
                    continue
                
                db_column = field_info.name
                
                # Lấy loại trường PostgreSQL
                self.env.cr.execute("""
                    SELECT data_type FROM information_schema.columns 
                    WHERE table_name = %s AND column_name = %s
                """, (self.th_db_table, db_column))
                
                result = self.env.cr.fetchone()
                if not result:
                    # Thử tìm kiếm với schema public nếu không tìm thấy
                    self.env.cr.execute("""
                        SELECT data_type FROM information_schema.columns 
                        WHERE table_schema = 'public' AND table_name = %s AND column_name = %s
                    """, (self.th_db_table, db_column))
                    result = self.env.cr.fetchone()
                    
                if not result:
                    # Log warning và tiếp tục với rule line tiếp theo
                    import logging
                    continue
                    
                field_type = result[0]
                
                # Đảm bảo th_strategy_id được load đầy đủ
                strategy = rule_line.th_strategy_id
                if not strategy:
                    continue
                
                if rule_line.th_is_unique:
                    # Kiểm tra xem chiến lược có hỗ trợ unique không
                    sql = strategy.get_sql_unique_update_statement(self.th_db_table, db_column, field_type)
                else:
                    # Lấy câu lệnh SQL mask từ strategy
                    sql = strategy.get_sql_update_statement(self.th_db_table, db_column, field_type)
                
                if sql:
                    sql_statements.append(sql)
                
            except Exception as e:
                import logging
                continue
        
        return sql_statements
    
    def apply_masking(self, values_dict):
        """
        Áp dụng kỹ thuật mask cho các giá trị theo từng rule line
        
        :param values_dict: Dictionary chứa các giá trị cần mask {field_name: value}
        :return: Dictionary chứa các giá trị đã được mask
        """
        masked_values = {}
        
        for rule_line in self.th_data_masking_rule_line_ids:
            field_name = rule_line.field_id.name
            
            if field_name in values_dict and rule_line.th_strategy_id:
                original_value = values_dict[field_name]
                masked_value = rule_line.th_strategy_id._mask_value(original_value, rule_line.field_type)
                masked_values[field_name] = masked_value
            elif field_name in values_dict:
                # Nếu không có strategy, giữ nguyên giá trị
                masked_values[field_name] = values_dict[field_name]
        
        return masked_values
    
    def check_export_permission(self, user_id=None):
        """
        Kiểm tra quyền export data theo quy tắc masking
        
        :param user_id: ID của user cần kiểm tra, mặc định là user hiện tại
        :return: Dict chứa thông tin về quyền export và masking rules áp dụng
        """
        if user_id is None:
            user_id = self.env.user.id
        
        # Kiểm tra nếu rule không áp dụng cho export
        if not self.th_apply_to_exports:
            return {
                'can_export': True,
                'masking_required': False,
                'applied_rules': [],
                'message': 'Không có quy tắc masking nào được áp dụng cho export'
            }
        
        # Kiểm tra scope của rule
        if self.th_scope == 'all':
            return {
                'can_export': True,
                'masking_required': True,
                'applied_rules': [self.id],
                'message': f'Quy tắc masking "{self.name}" sẽ được áp dụng cho tất cả user'
            }
        
        elif self.th_scope == 'user':
            if user_id in self.th_user_ids.ids:
                return {
                    'can_export': True,
                    'masking_required': True,
                    'applied_rules': [self.id],
                    'message': f'Quy tắc masking "{self.name}" sẽ được áp dụng cho user này'
                }
            else:
                return {
                    'can_export': True,
                    'masking_required': False,
                    'applied_rules': [],
                    'message': 'User không thuộc danh sách áp dụng masking'
                }
        
        elif self.th_scope == 'group':
            user = self.env['res.users'].browse(user_id)
            user_groups = user.groups_id.ids
            if any(group_id in user_groups for group_id in self.th_group_ids.ids):
                return {
                    'can_export': True,
                    'masking_required': True,
                    'applied_rules': [self.id],
                    'message': f'Quy tắc masking "{self.name}" sẽ được áp dụng cho user thuộc nhóm'
                }
            else:
                return {
                    'can_export': True,
                    'masking_required': False,
                    'applied_rules': [],
                    'message': 'User không thuộc nhóm áp dụng masking'
                }
        
        elif self.th_scope == 'user_in_group':
            user = self.env['res.users'].browse(user_id)
            user_groups = user.groups_id.ids
            
            # Kiểm tra user có trong danh sách chỉ định hoặc thuộc nhóm
            is_specified_user = user_id in self.th_user_ids.ids
            is_in_group = any(group_id in user_groups for group_id in self.th_group_ids.ids)
            
            if is_specified_user or is_in_group:
                return {
                    'can_export': True,
                    'masking_required': True,
                    'applied_rules': [self.id],
                    'message': f'Quy tắc masking "{self.name}" sẽ được áp dụng'
                }
            else:
                return {
                    'can_export': True,
                    'masking_required': False,
                    'applied_rules': [],
                    'message': 'User không thuộc danh sách hoặc nhóm áp dụng masking'
                }
        
        return {
            'can_export': True,
            'masking_required': False,
            'applied_rules': [],
            'message': 'Không xác định được quy tắc áp dụng'
        }
    
    @api.model
    def get_export_masking_rules(self, model_name, user_id=None):
        """
        Lấy tất cả quy tắc masking áp dụng cho việc export một model
        
        :param model_name: Tên model cần export
        :param user_id: ID của user, mặc định là user hiện tại
        :return: Dict chứa thông tin về masking rules và quyền export
        """
        if user_id is None:
            user_id = self.env.user.id
        
        # Tìm model
        model = self.env['ir.model'].search([('model', '=', model_name)], limit=1)
        if not model:
            return {
                'can_export': True,
                'masking_required': False,
                'applied_rules': [],
                'message': f'Không tìm thấy model {model_name}'
            }
        
        # Tìm tất cả rules áp dụng cho model này và export
        rules = self.search([
            ('model_id', '=', model.id),
            ('th_apply_to_exports', '=', True),
            ('active', '=', True)
        ])
        
        if not rules:
            return {
                'can_export': True,
                'masking_required': False,
                'applied_rules': [],
                'message': f'Không có quy tắc masking nào cho model {model.name}'
            }
        
        applied_rules = []
        messages = []
        
        for rule in rules:
            permission_info = rule.check_export_permission(user_id)
            if permission_info['masking_required']:
                applied_rules.extend(permission_info['applied_rules'])
                messages.append(permission_info['message'])
        
        return {
            'can_export': True,
            'masking_required': bool(applied_rules),
            'applied_rules': list(set(applied_rules)),  # Remove duplicates
            'message': '; '.join(messages) if messages else 'Không có quy tắc masking nào được áp dụng',
            'rules_count': len(applied_rules)
        }
    
    def action_apply_masking_to_database(self):
        """
        Action server để thực hiện mask dữ liệu trực tiếp trên database
        CẢNH BÁO: Hành động này sẽ thay đổi vĩnh viễn dữ liệu trên database!
        """
        # Kiểm tra quyền thực thi
        if not self.env.user.has_group('th_data_masking.group_data_masking_admin'):
            raise models.AccessError("Chỉ Data Masking Admin mới có quyền thực hiện hành động này!")
        
        # Kiểm tra rule có hợp lệ không
        if not self.active:
            raise models.UserError("Không thể thực thi rule không hoạt động!")
        
        if not self.th_data_masking_rule_line_ids:
            raise models.UserError("Rule không có dòng quy tắc nào để thực thi!")
        
        # Lấy số lượng bản ghi sẽ bị ảnh hưởng
        try:
            record_count_query = f"SELECT COUNT(*) FROM {self.th_db_table}"
            self.env.cr.execute(record_count_query)
            total_records = self.env.cr.fetchone()[0]
            
        except Exception as e:
            raise models.UserError(f"Lỗi khi đếm bản ghi: {str(e)}")
        
        # Tạo backup timestamp cho log
        from datetime import datetime
        backup_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        success_count = 0
        error_count = 0
        error_messages = []
        
        try:
            # Bắt đầu transaction
            savepoint_name = f"masking_rule_{self.id}_{backup_timestamp}"
            self.env.cr.execute(f"SAVEPOINT {savepoint_name}")
            
            # Lấy danh sách câu lệnh SQL
            sql_statements = self.get_sql_mask_statements()
            
            if not sql_statements:
                raise models.UserError("Không có câu lệnh SQL nào được tạo từ rule lines!")
            
            # Thực thi từng câu lệnh
            for i, sql_statement in enumerate(sql_statements, 1):
                try:
                    
                    self.env.cr.execute(sql_statement)
                    affected_rows = self.env.cr.rowcount
                    
                    success_count += affected_rows
                    
                except Exception as sql_error:
                    error_msg = f"Lỗi câu lệnh {i}: {str(sql_error)}"
                    error_messages.append(error_msg)
                    error_count += 1
                    
                    # Rollback về savepoint và raise error
                    self.env.cr.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
                    raise models.UserError(f"Lỗi khi thực thi mask: {str(sql_error)}")
            
            # Commit thay đổi
            self.env.cr.commit()
            # Tạo log history
            self.create_export_history(
                export_type='other',
                record_count=success_count,
                field_names=[line.field_id.name for line in self.th_data_masking_rule_line_ids],
                status='success',
                notes=f"Mask trực tiếp database - {len(sql_statements)} câu lệnh thành công"
            )
            
            # Thông báo thành công
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Mask Dữ liệu Thành công!',
                    'message': f'Đã mask thành công {success_count} bản ghi trong bảng {self.th_db_table}. Kiểm tra log để biết chi tiết.',
                    'type': 'success',
                    'sticky': True,
                }
            }
        except Exception as e:
            # Rollback trong trường hợp lỗi
            try:
                self.env.cr.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
            except:
                pass
            error_msg = f"Lỗi nghiêm trọng khi mask dữ liệu: {str(e)}"
            # Tạo log lỗi
            self.create_export_history(
                export_type='other',
                record_count=0,
                field_names=[line.field_id.name for line in self.th_data_masking_rule_line_ids],
                status='error',
                notes=f"Lỗi khi mask: {str(e)}"
            )
            raise models.UserError(error_msg)

    def create_export_history(self, export_type, record_count, field_names=None, status='success', **kwargs):
        """
        Tạo lịch sử export cho rule này
        
        :param export_type: Loại export
        :param record_count: Số lượng bản ghi
        :param field_names: Danh sách tên trường
        :param status: Trạng thái export
        :param kwargs: Các thông tin bổ sung
        :return: Record lịch sử export
        """
        return self.env['th.data.masking.export.history'].create_export_history(
            model_name=self.model_id.model,
            export_type=export_type,
            record_count=record_count,
            field_names=field_names,
            masking_rules=[self.id],
            status=status,
            **kwargs
        )
    
    def action_view_export_history(self):
        """Xem lịch sử export của rule này"""
        action = self.env.ref('th_data_masking.action_th_data_masking_export_history').read()[0]
        action['domain'] = [('th_masking_rule_ids', 'in', self.ids)]
        action['context'] = {
            'default_model_id': self.model_id.id,
        }
        return action