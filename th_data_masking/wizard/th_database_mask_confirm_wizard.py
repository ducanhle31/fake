from odoo import api, fields, models, _
from odoo.exceptions import UserError

class DatabaseMaskConfirmWizard(models.TransientModel):
    _name = 'th.database.mask.confirm.wizard'
    _description = 'Wizard Xác nhận Mask Database'

    th_rule_id = fields.Many2one('th.data.masking.rule', string='Quy tắc Mask', required=True, readonly=True)
    th_model_name = fields.Char(string='Tên Model', readonly=True)
    th_table_name = fields.Char(string='Tên Bảng Database', readonly=True)
    
    # Các checkbox xác nhận
    th_confirm_backup = fields.Boolean(string='Tôi xác nhận đã có backup đầy đủ của database')
    th_confirm_understand = fields.Boolean(string='Tôi hiểu rằng dữ liệu sẽ bị thay đổi vĩnh viễn và không thể hoàn tác')
    th_confirm_responsibility = fields.Boolean(string='Tôi chịu trách nhiệm về hành động này')
    
    # Thông tin cảnh báo
    th_warning_message = fields.Html(string='Cảnh báo', readonly=True, default='''
        <div style="background-color: #f8d7da; border: 1px solid #f5c6cb; color: #721c24; padding: 15px; border-radius: 5px; margin: 10px 0;">
            <h4 style="color: #721c24; margin-top: 0;">
                <i class="fa fa-exclamation-triangle"></i> CẢNH BÁO NGHIÊM TRỌNG
            </h4>
            <ul style="margin-bottom: 0;">
                <li><strong>Hành động này sẽ thay đổi vĩnh viễn dữ liệu trong database!</strong></li>
                <li><strong>Không thể hoàn tác sau khi thực hiện!</strong></li>
                <li><strong>Phải có backup đầy đủ trước khi thực hiện!</strong></li>
                <li><strong>Chỉ thực hiện trên môi trường test hoặc có sự đồng ý của quản lý!</strong></li>
            </ul>
        </div>
    ''')
    
    th_estimated_records = fields.Integer(string='Số bản ghi ước tính', compute='_compute_estimated_records')
    th_rule_lines_count = fields.Integer(string='Số trường sẽ bị mask', compute='_compute_rule_info')
    
    @api.depends('th_rule_id')
    def _compute_estimated_records(self):
        for wizard in self:
            if wizard.th_rule_id and wizard.th_table_name:
                try:
                    query = f"SELECT COUNT(*) FROM {wizard.th_table_name}"
                    self.env.cr.execute(query)
                    wizard.th_estimated_records = self.env.cr.fetchone()[0]
                except:
                    wizard.th_estimated_records = 0
            else:
                wizard.th_estimated_records = 0
    
    @api.depends('th_rule_id')
    def _compute_rule_info(self):
        for wizard in self:
            if wizard.th_rule_id:
                wizard.th_rule_lines_count = len(wizard.th_rule_id.th_data_masking_rule_line_ids)
            else:
                wizard.th_rule_lines_count = 0
    
    def action_confirm_and_execute(self):
        """Xác nhận và thực hiện mask dữ liệu"""
        self.ensure_one()
        
        # Kiểm tra các checkbox xác nhận
        if not all([self.th_confirm_backup, self.th_confirm_understand, self.th_confirm_responsibility]):
            raise UserError("Bạn phải xác nhận tất cả các điều kiện để tiếp tục!")
        
        # Thực hiện mask với context xác nhận
        return self.th_rule_id.with_context(confirm_database_masking=True).action_apply_masking_to_database()
    
    def action_cancel(self):
        """Hủy bỏ thao tác"""
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Đã hủy',
                'message': 'Thao tác mask dữ liệu đã được hủy bỏ.',
                'type': 'info',
            }
        }
