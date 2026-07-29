import os
import functools
import werkzeug.utils
from odoo import http, tools
from odoo.http import request
from odoo.tools import config
from odoo.addons.web.controllers.main import Binary


class DatabaseMaskController(http.Controller):
    
    # @http.route('/web/database/manager', type='http', auth='user', methods=['GET', 'POST'])
    # def database_mask_manager(self, **kw):
    #     """Route để thực hiện mask database"""
    #     try:
    #         # Kiểm tra quyền truy cập
    #         # if not request.env.user.has_group('base.group_system'):
    #         #     return request.render('http_routing.http_error', {
    #         #         'status_code': 403,
    #         #         'status_message': "Forbidden - Bạn không có quyền truy cập chức năng này"
    #         #     })
            
    #         if request.httprequest.method == 'POST':
    #             # Thực hiện mask database
    #             return self._execute_database_masking(**kw)
    #         else:
    #             # Hiển thị form để cấu hình masking
    #             return self._show_masking_form(**kw)
                
    #     except Exception as e:
    #         return request.render('http_routing.http_error', {
    #             'status_code': 500,
    #             'status_message': f"Lỗi hệ thống: {str(e)}"
    #         })
    
    def _show_masking_form(self, **kw):
        """Hiển thị form cấu hình masking"""
        # Lấy danh sách quy tắc masking
        masking_rules = request.env['th.data.masking.rule'].search([
            ('active', '=', True),
            ('th_apply_to_backups', '=', True)
        ])
        
        # Lấy danh sách backup đã tạo
        existing_backups = request.env['th.database.masked.backup'].search([], 
                                                                           order='create_date desc', 
                                                                           limit=10)
        
        values = {
            'masking_rules': masking_rules,
            'existing_backups': existing_backups,
            'current_db': request.env.cr.dbname,
        }
        
        return request.render('th_data_masking.database_mask_manager_template', values)
    
    def _execute_database_masking(self, **kw):
        """Thực hiện quá trình mask database"""
        try:
            # Lấy tham số từ form
            backup_format = kw.get('backup_format', 'zip')
            include_all_rules = kw.get('include_all_rules') == 'on'
            selected_rule_ids = kw.get('masking_rule_ids', [])
            
            # Xử lý danh sách rule IDs
            if isinstance(selected_rule_ids, str):
                selected_rule_ids = [int(selected_rule_ids)] if selected_rule_ids.isdigit() else []
            elif isinstance(selected_rule_ids, list):
                selected_rule_ids = [int(id) for id in selected_rule_ids if str(id).isdigit()]
            else:
                selected_rule_ids = []
            
            # Tạo wizard để thực hiện masking
            wizard_vals = {
                'th_backup_format': backup_format,
                'th_include_all_masking_rules': include_all_rules,
            }
            
            if not include_all_rules and selected_rule_ids:
                wizard_vals['th_masking_rule_ids'] = [(6, 0, selected_rule_ids)]
            
            wizard = request.env['th.masked.backup.wizard'].create(wizard_vals)
            
            # Thực hiện tạo masked backup
            result = wizard.action_create_masked_backup()
            
            # Redirect về trang hiện tại với thông báo thành công
            return werkzeug.utils.redirect('/web/database/manager?success=1')
                
        except Exception as e:
            import traceback
            error_msg = str(e)
            # Log lỗi chi tiết
            request.env.cr.rollback()  # Rollback transaction nếu có lỗi
            return werkzeug.utils.redirect(f'/web/database/manager?error={error_msg}')

    @http.route('/web/database/manager/<int:id>/backup_file', type='http', auth='user')
    def download_backup(self, id, **kw):
        """Download a database backup file"""
        backup = request.env['th.database.masked.backup'].browse(id)
        
        # Check if file exists
        if not backup or not backup.th_backup_path or not os.path.exists(backup.th_backup_path):
            return request.not_found()
            
        # Stream file to browser
        return http.send_file(backup.th_backup_path, as_attachment=True, 
                            filename=backup.th_filename)

    @http.route('/web/content/th_database.masked.backup/<int:backup_id>/backup_file', type='http', auth='user')
    def download_backup_content(self, backup_id, download=None, **kw):
        """Download backup file theo định dạng URL content chuẩn của Odoo"""
        backup = request.env['th.database.masked.backup'].browse(backup_id)
        
        # Kiểm tra quyền truy cập
        if not request.env.user.has_group('base.group_system'):
            return request.render('http_routing.http_error', {
                'status_code': 403,
                'status_message': "Forbidden - Bạn không có quyền truy cập"
            })
        
        # Kiểm tra backup record và file tồn tại
        if not backup.exists():
            return request.render('http_routing.http_error', {
                'status_code': 404,
                'status_message': "Backup record không tồn tại"
            })
            
        if not backup.th_backup_path or not os.path.exists(backup.th_backup_path):
            return request.render('http_routing.http_error', {
                'status_code': 404,
                'status_message': "Backup file không tồn tại hoặc đã bị xóa"
            })
        
        # Kiểm tra trạng thái backup
        if backup.th_status != 'done':
            return request.render('http_routing.http_error', {
                'status_code': 400,
                'status_message': f"Backup chưa hoàn thành. Trạng thái hiện tại: {backup.th_status}"
            })
            
        # Stream file to browser
        return http.send_file(
            backup.th_backup_path, 
            as_attachment=bool(download), 
            filename=backup.th_filename,
            mimetype='application/octet-stream'
        )

    @http.route('/web/database/manager/test', type='http', auth='user')
    def test_masking_page(self, **kw):
        """Test route để kiểm tra kết nối"""
        return request.make_response("""
        <html>
        <head><title>Database Mask Test</title></head>
        <body>
            <h1>Database Masking Test Page</h1>
            <p>Current database: {}</p>
            <p>Time: {}</p>
            <a href="/web/database/manager">Go to Database Manager</a>
        </body>
        </html>
        """.format(request.env.cr.dbname, request.env.context.get('tz')))