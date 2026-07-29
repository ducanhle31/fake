from odoo import fields, models, _, api

class ProjectTask(models.Model):
    _inherit = "project.task"

    date_deadline = fields.Date(compute="_compute_date_deadline", store=True, compute_sudo=True)
    th_date_deadline_ids = fields.One2many("th.date.deadline.project","th_project_task_id", string="Tiến độ", copy=False)
    th_date_deadline = fields.Date("Hạn chót", copy=False, compute="_compute_date_deadline", compute_sudo=True)

    @api.depends("th_date_deadline_ids")
    def _compute_date_deadline(self):
        for rec in self:
            rec.th_date_deadline = False
            rec.date_deadline = False
            if rec.th_date_deadline_ids:
                deadline_stage = self.env['th.date.deadline.project'].search([("th_stage", "=", rec.stage_id.id), ("th_project_task_id", "=", rec.id)])
                if deadline_stage and deadline_stage.th_deadline_end:
                    rec.th_date_deadline = deadline_stage.th_deadline_end
                rec.date_deadline = max(rec.th_date_deadline_ids.mapped('th_deadline_end'))


    def action_convert_to_task(self):
        return {
            'name': _('Convert to Task'),
            'view_mode': 'form',
            'res_model': 'th.task.convert.wizard',
            'views': [(False, 'form')],
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {**self.env.context, 'to_convert': self.ids},
        }