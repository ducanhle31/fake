# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

class ApprovalConvertWizard(models.TransientModel):
    _name = 'th.task.convert.wizard'
    _description = 'Convert Task to Tasks'

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if 'project_id' in field_list and not result.get('project_id'):
            result['project_id'] = self._default_project_id() or self.env['project.project'].search([], limit=1).id
        return result

    def _default_project_id(self):
        # This method is meant to be overridden.
        return False

    project_id = fields.Many2one('project.project', string='Project')
    stage_id = fields.Many2one('project.task.type', string='Stage', domain="[('project_ids', 'in', project_id)]",
        compute='_compute_default_stage', readonly=False, store=True, required=True)

    @api.depends('project_id')
    def _compute_default_stage(self):
        self.stage_id = self.project_id.type_ids[0].id if self.project_id.type_ids else False

    def _get_task_to_convert(self):
        to_convert_ids = self.env.context.get('to_convert', [])
        return self.env['project.task'].browse(to_convert_ids)

    def _get_task_values(self, task):
        return {
            'name': task.name,
            'description': task.description,
            'project_id': self.project_id.id,
            'display_project_id': self.project_id.id,
            'stage_id': self.stage_id.id,
            'partner_id': task.partner_id.id,
            'user_ids': False,
            'parent_id': task.id,
        }

    def action_convert(self):
        tasks_to_convert = self._get_task_to_convert()

        created_tasks = self.env['project.task'].with_context(mail_create_nolog=True, default_project_id=self.project_id.id).create(
            [self._get_task_values(task) for task in tasks_to_convert]
        )
        created_tasks.project_id = self.project_id.id

        subtype_id = self.env['ir.model.data']._xmlid_to_res_id('project.mt_task_new')
        for task, new_task in zip(tasks_to_convert, created_tasks):
            task.sudo().message_post(body=_("Task converted"))
            new_task.sudo().message_post(
                body=_("Task created from task %s of %s", task.name, task.project_id.name),
                is_internal=True,
                subtype_id=subtype_id,
            )
            task_attachment_ids = self.env['ir.attachment'].search([('res_id', '=', task.id)])
            for attach in task_attachment_ids:
                attach.copy()
            for attach in task_attachment_ids:
                attach.update({'res_id': new_task.id,
                               'res_model': 'project.task'})

        if len(created_tasks) == 1:
            return {
                'view_mode': 'form',
                'res_model': 'project.task',
                'res_id': created_tasks[0].id,
                'views': [(self.env.ref('project.view_task_form2').id, 'form')],
                'type': 'ir.actions.act_window',
            }
        return {
            'name': _('Converted Tasks'),
            'view_mode': 'tree,form',
            'res_model': 'project.task',
            'views': [(self.env.ref('project.view_task_tree2').id, 'tree'), (self.env.ref('project.view_task_form2').id, 'form')],
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', created_tasks.ids)],
        }