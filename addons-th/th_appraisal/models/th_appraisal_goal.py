# -*- coding: utf-8 -*-
from odoo import fields, api, models, _

class ThAppraisalGoal(models.Model):
    """Mục tiêu đánh giá nhân viên"""
    _name = "th.appraisal.goal"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Appraisal Goal"

    name = fields.Char(string="Mục tiêu")
    description = fields.Html(string="Mô tả")
    th_employee_id = fields.Many2one('hr.employee', string="Nhân viên", default=lambda self: self.env.user.employee_id)
    th_employee_autocomplete_ids = fields.Many2many('hr.employee', compute='th_compute_is_manager')
    th_is_implicit_manager = fields.Boolean(compute='th_compute_is_manager', search='_search_is_implicit_manager')
    th_manager_id = fields.Many2one('hr.employee', string="Người quản lý", compute="th_compute_manager_id", store=True, readonly=False)
    th_manager_user_id = fields.Many2one('res.users', related='th_manager_id.user_id')
    th_progression = fields.Selection([
        ('000', '0%'),
        ('025', '25%'),
        ('050', '50%'),
        ('075', '75%'),
        ('100', '100%')
    ], string="Tiến độ", default="000", tracking=True)
    th_deadline = fields.Date(string="Hạn chót", tracking=True)
    th_is_manager = fields.Boolean(compute='th_compute_is_manager')

    @api.depends_context('uid')
    @api.depends('th_employee_id')
    def th_compute_is_manager(self):
        """Tính toán quyền hạn quản lý mục tiêu của người dùng hiện tại."""
        is_manager = self.env.user.has_group('th_appraisal.group_th_appraisal_user')
        self.th_is_manager = is_manager
        for goal in self:
            if is_manager:
                goal.th_is_implicit_manager = False
                goal.th_employee_autocomplete_ids = self.env['hr.employee'].search([])
            else:
                if not self.env.user.employee_id:
                    goal.th_employee_autocomplete_ids = False
                    goal.th_is_implicit_manager = False
                else:
                    child_ids = self.env.user.employee_id.child_ids
                    goal.th_employee_autocomplete_ids = child_ids + self.env.user.employee_id + self.env['th.appraisal.appraisal'].search([]).th_employee_id
                    goal.th_is_implicit_manager = len(goal.th_employee_autocomplete_ids) > 1

    @api.model
    def _search_is_implicit_manager(self, operator, value):
        """Hỗ trợ tìm kiếm theo người quản lý ngầm định."""
        if operator not in ['=', '!='] or not isinstance(value, bool):
            raise NotImplementedError(_('Operation not supported'))
        if not self.env.user.employee_id:
            managered_goals = self.env['th.appraisal.goal']
        else:
            managered_goals = self.env['th.appraisal.goal'].search([('th_manager_id', '=', self.env.user.employee_id.id)])

        if operator == '!=':
            value = not value
        return [('id', 'in' if value else 'not in', managered_goals.ids)]

    @api.depends('th_employee_id')
    def th_compute_manager_id(self):
        """Tự động điền thông tin người quản lý của nhân viên."""
        for goal in self:
            goal.th_manager_id = goal.th_employee_id.parent_id or self.env.user.employee_id


    def th_action_confirm(self):
        """Xác nhận hoàn thành mục tiêu (đạt 100%)."""
        self.ensure_one()
        self.write({'th_progression': '100'})
