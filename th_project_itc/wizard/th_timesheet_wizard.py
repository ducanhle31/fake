# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class ProjectShareWizard(models.TransientModel):
    _name = 'th.project.timesheet.wizard'
    _description = 'Xác nhận thời gian đã dùng'

    th_project_task_id = fields.Many2one('th.project.task', string="Nhiệm vụ")
    th_time_spent = fields.Float("Thời gian")
    th_task_description = fields.Text("Mô tả nhiệm vụ")

    def th_action_create_new_timesheet(self):
        if self.th_time_spent:
            values = {
                'create_date': fields.Datetime.now(),
                'th_user_id': self.env.user.id,
                'description': self.th_task_description,
                'th_time_spent': self.th_time_spent,
                'th_project_task_id': self.th_project_task_id.id,
            }
            self.env['th.timesheet.task'].create(values)
            self.th_project_task_id.write({'timer_start': False, 'timer_pause': False})