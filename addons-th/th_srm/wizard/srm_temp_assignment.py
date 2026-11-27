from odoo import models, fields, api, _


class StudentTemporaryAssignment(models.Model):
    _name = "th.student.temp.assignment"
    _description = "Phân công tạm thời người phụ trách sinh viên"

    th_temp_user_id = fields.Many2one(
        "res.users",
        string="Người phụ trách tạm thời",
        required=True
    )
    th_start_date = fields.Date(string="Ngày bắt đầu", required=True)
    th_end_date = fields.Date(string="Ngày kết thúc", required=True)

    def action_assign_temp_user(self):
        active_ids = self.env.context.get('active_ids', [])
        students = self.env['th.student'].browse(active_ids)
        for rec in students:
            rec.sudo().write({
                'th_temp_user_id': self.th_temp_user_id.id,
                'th_start_date': self.th_start_date,
                'th_end_date': self.th_end_date,
            })
        return {'type': 'ir.actions.act_window_close'}