from odoo import fields, models, api
from odoo.tools.safe_eval import safe_eval

class ThUniversity(models.Model):
    _inherit = "th.origin"

    th_total_projects = fields.Integer(string='Tổng số dự án', compute='_compute_total_projects')
    th_total_courses = fields.Integer(string='Tổng số khóa học', compute='_compute_total_courses')
    th_project_ids = fields.One2many('th.project.lpm2', 'th_origin_id', string='Dự án học liệu')
    th_total_contract = fields.Integer(string='Tổng hợp đồng', default=0)
    th_total_produced = fields.Integer(string='Tổng hoàn thành sản xuất', default=0)
    th_total_paid = fields.Integer(string='Tổng thanh toán', default=0)

    # mở kanban dự án
    def th_lpm_project_kanban_view_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_project_kanban_action")

        # Xử lý context an toàn
        current_context = action.get('context', {})
        if isinstance(current_context, str):
            # Sử dụng safe_eval với context chứa active_id
            eval_context = {'active_id': self.id}
            try:
                current_context = safe_eval(current_context, eval_context) if current_context else {}
            except:
                # Nếu eval thất bại, sử dụng context mặc định
                current_context = {}

        # Merge context với thông tin project
        action['context'] = dict(current_context, **{
            'active_id': self.id,
            'active_model': 'th.origin',
            'default_th_project_id': self.id,
            'create': 1,
        })
        return action


    # tính tổng dự án theo trường
    @api.depends('th_project_ids')
    def _compute_total_projects(self):
        for rec in self:
            rec.th_total_projects = len(rec.th_project_ids)

    # tính tổng khóa học theo dự án
    @api.depends('th_project_ids.th_course_ids')
    def _compute_total_courses(self):
        for rec in self:
            rec.th_total_courses = sum(len(proj.th_course_ids) for proj in rec.th_project_ids)

    # mở kanban dự án dài hạn
    def th_lpm_long_project_kanban_view_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_lpm2.th_lpm_long_project_kanban_action")

        # Xử lý context an toàn
        current_context = action.get('context', {})
        if isinstance(current_context, str):
            # Sử dụng safe_eval với context chứa active_id
            eval_context = {'active_id': self.id}
            try:
                current_context = safe_eval(current_context, eval_context) if current_context else {}
            except:
                # Nếu eval thất bại, sử dụng context mặc định
                current_context = {}

        # Merge context với thông tin project
        action['context'] = dict(current_context, **{
            'active_id': self.id,
            'active_model': 'th.origin',
            'default_th_project_id': self.id,
            'create': 1,
        })
        return action
