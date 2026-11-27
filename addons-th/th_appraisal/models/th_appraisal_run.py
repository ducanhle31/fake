# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import ast



class ThAppraisalRun(models.Model):
    """Chạy đánh giá hàng loạt"""
    _name = 'th.appraisal.run'
    _description = "Appraisal Run"

    name = fields.Char(string="Tên")
    th_rule_employee_domain = fields.Char(string="Domain nhân viên")
    th_dead_line = fields.Date(string="Hạn chót")
    state = fields.Selection([
        ('draft', 'Bản thảo'),
        ('new', 'Cần xác nhận'),
        ('pending', 'Đã xác nhận'),
        ('done', 'Hoàn thành'),
        ('cancel', 'Đã hủy')
    ], default='draft')
    th_appraisal_line_ids = fields.One2many('th.appraisal.appraisal', 'th_appraisal_run_id', string="Bản đánh giá")
    th_appraisal_count = fields.Integer(string="Số đánh giá", compute='th_compute_appraisal_count')
    th_appraisal_type_id = fields.Many2one('th.appraisal.type', string="Loại đánh giá")

    def th_action_generate_appraisal(self):
        """Sinh các bản đánh giá nhân viên và chuyển trạng thái đợt sang New."""
        self.ensure_one()
        self._generate_appraisal()
        self.state = 'new'

    def th_action_confirm(self):
        """Xác nhận tất cả các bản đánh giá trong đợt."""
        self.ensure_one()
        for appraisal in self.th_appraisal_line_ids:
            appraisal.th_action_confirm()
        self.state = 'pending'

    def th_action_done(self):
        """Hoàn thành tất cả các bản đánh giá trong đợt."""
        self.ensure_one()
        for appraisal in self.th_appraisal_line_ids:
            appraisal.th_action_done()
        self.state = 'done'

    def th_action_cancel(self):
        """Hủy tất cả các bản đánh giá trong đợt."""
        self.ensure_one()
        for appraisal in self.th_appraisal_line_ids:
            appraisal.th_action_cancel()
        self.state = 'cancel'

    def _generate_appraisal(self):
        """Tạo các bản ghi th.appraisal.appraisal dựa trên cấu hình domain nhân viên."""
        # Gọi sudo() để bypass phân quyền nhân viên khi truy cập thông tin cấp trên/quản lý
        self = self.sudo()
        appraisal_model = self.env['th.appraisal.appraisal']
        # parse một chuỗi chứa literal Python thành object
        employee_domain = ast.literal_eval(self.th_rule_employee_domain or "[]")
        employee_ids = self.env['hr.employee'].search(employee_domain)
        for employee in employee_ids:
            manager_ids = []
            direct_manager = employee.parent_id.id
            indirect_manager = employee.parent_id.parent_id.id
            if direct_manager:
                manager_ids.append(direct_manager)
            if indirect_manager:
                manager_ids.append(indirect_manager)
            appraisal_model.create({
                'th_employee_id': employee.id,
                'th_manager_ids': [(6, 0, manager_ids)],
                'th_date_close': self.th_dead_line,
                'th_appraisal_type_id': self.th_appraisal_type_id.id,
                'th_appraisal_run_id': self.id,
                'state': 'new'
            })

    @api.depends('th_appraisal_line_ids')
    def th_compute_appraisal_count(self):
        """Tính số lượng bản đánh giá thuộc đợt."""
        for rec in self:
            rec.th_appraisal_count = len(rec.th_appraisal_line_ids)

    def th_action_open_appraisal(self):
        """Mở danh sách các bản đánh giá thuộc đợt này."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Appraisals'),
            'view_mode': 'kanban,tree,form',
            'res_model': 'th.appraisal.appraisal',
            'domain': [('th_appraisal_run_id', '=', self.id)],
        }
