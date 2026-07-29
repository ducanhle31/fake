from odoo import models, fields, api
from odoo.exceptions import UserError


class RollbackWizard(models.TransientModel):
    _name = 'th.project.update.plan.rollback.wizard'
    _description = 'Wizard Rollback Nhiệm vụ'

    th_plan_id = fields.Many2one('th.project.update.plan', string='Kế hoạch', required=True, readonly=True)
    th_task_ids = fields.Many2many(
        'th.project.task',
        string='Nhiệm vụ',
        domain="[('id', 'in', th_parent_task_ids), ('th_deploy_state', 'in', ['uat', 'staging']), ('id', 'not in', th_parent_rolled_back_task_ids)]"
    )
    th_parent_task_ids = fields.Many2many('th.project.task', string='Nhiệm vụ cha', compute='_compute_th_parent_task_ids')
    th_parent_rolled_back_task_ids = fields.Many2many('th.project.task', string='Nhiệm vụ đã Roll Back',
                                                   compute='_compute_th_parent_rolled_back_task_ids')
    th_previous_state = fields.Selection([('samdev','Samdev'),('uat','UAT')], 'Trạng thái roll back', required=True)

    @api.depends('th_plan_id')
    def _compute_th_parent_task_ids(self):
        for wizard in self:
            wizard.th_parent_task_ids = wizard.th_plan_id.th_task_ids

    @api.depends('th_plan_id')
    def _compute_th_parent_rolled_back_task_ids(self):
        for wizard in self:
            wizard.th_parent_rolled_back_task_ids = wizard.th_plan_id.th_rolled_back_task_ids

    def th_action_confirm_rollback(self):
        self.ensure_one()
        if not self.th_task_ids:
            raise UserError("Vui lòng chọn ít nhất một nhiệm vụ để rollback.")

        for task in self.th_task_ids:
            if task.th_deploy_state not in ('uat', 'staging'):
                raise UserError(f"Nhiệm vụ {task.name} không ở trạng thái UAT hoặc Staging để rollback.")

            th_previous_state = self.th_previous_state
            task.write({'th_deploy_state': th_previous_state})
            task.th_pr_ids.write({'state': th_previous_state})
            task.message_post(
                body=f"Task đã được rollback từ {task.th_deploy_state} về {th_previous_state} trong kế hoạch {self.th_plan_id.name}.")

        self.th_plan_id.write({
            'th_rolled_back_task_ids': [(4, task.id) for task in self.th_task_ids],
        })
        self.th_plan_id._compute_th_pr_ids()
        self.th_plan_id.message_post(
            body=f'Đã rollback {len(self.th_task_ids)} nhiệm vụ.'
        )
