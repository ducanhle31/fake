from odoo import fields, models, api, _


class ThTestcase(models.Model):
    _name = "th.testcase"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Quản lý testcase"

    name = fields.Char("ID", required=True, tracking=True)
    th_description = fields.Text("Mô tả trường hợp kiểm tra", tracking=True)
    th_steps = fields.Text("Các bước thực hiện",tracking=True)
    th_expect_result = fields.Text("Kết quả mong muốn", tracking=True)
    th_result_1 = fields.Text("Kết quả thực tế lần 1", tracking=True)
    th_result_2 = fields.Text("Kết quả thực tế lần 2", tracking=True)
    th_result_3 = fields.Text("Kết quả thực tế lần 3", tracking=True)
    th_test_data = fields.Text("Dữ liệu test", tracking=True)
    stage = fields.Selection(selection=[('passed', 'Passed'), ('failed', 'Failed'), ('processing', 'Processing'), ('done', 'Done')], string="Trạng thái", tracking=True)
    th_project_task_id = fields.Many2one("th.project.task", string="Nhiệm vụ")
    th_project_task_bug_id = fields.Many2one("th.project.task", string="Task bug")
    th_user_test_id = fields.Many2one("res.users", string="Người tạo", default=lambda self: self.env.user)
    th_user_test_ids = fields.Many2many("res.users", string="Người kiểm thử", relation='th_user_testcase_ref')
    create_date = fields.Datetime(string="Ngày tạo")

    def action_open_testcase(self):
        return {
            'view_mode': 'form',
            'res_model': 'th.testcase',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
            'context': self._context
        }

    def action_view_task_bug(self):
        return {
            'view_mode': 'form',
            'res_model': 'th.project.task',
            'res_id': self.th_project_task_bug_id.id,
            'type': 'ir.actions.act_window',
            'context': self._context
        }

    def action_view_task_original(self):
        return {
            'view_mode': 'form',
            'res_model': 'th.project.task',
            'res_id': self.th_project_task_id.id,
            'type': 'ir.actions.act_window',
            'context': self._context
        }

    def action_th_create_task_bug(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tạo Bug',
            'view_mode': 'form',
            'res_model': 'th.project.task',
            'target': 'new',
            'views': [[self.env.ref('th_project_itc.th_view_task_form2').id, 'form']],
            'context': {
                'id_testcase': self.id,
                'default_parent_id': self.th_project_task_id.id,
                'default_project_id': self.th_project_task_id.project_id.id,
                'default_display_project_id': self.th_project_task_id.project_id.id,
                'default_th_is_bug': True,
                'default_partner_id': self.th_project_task_id.partner_id.id,
                'default_th_testcase_id': self.id,
                'default_user_ids': [(6, 0, self.th_project_task_id.user_ids.ids)],
                'default_th_user_test_ids': [(6, 0, self.th_project_task_id.th_user_test_ids.ids)],
            }
        }