# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

class ApprovalConvertWizard(models.TransientModel):
    _name = 'th.approval.convert.wizard'
    _description = 'Convert Approvals to Tasks'

    @api.model
    def default_get(self, field_list):
        result = super().default_get(field_list)
        if 'th_project_id' in field_list and not result.get('th_project_id'):
            result['th_project_id'] = self._default_project_id() or self.env['th.project.project'].search([], limit=1).id
        return result

    def _default_project_id(self):
        # This method is meant to be overridden.
        return False

    project_id = fields.Many2one('project.project', string='Project')
    stage_id = fields.Many2one('project.task.type', string='Stage', domain="[('project_ids', 'in', project_id)]",
        compute='_compute_default_stage', readonly=False, store=True)
    th_project_id = fields.Many2one('th.project.project', string='Project')
    th_stage_id = fields.Many2one('th.project.task.type', string='Stage', domain="[('th_project_ids', 'in', th_project_id)]",
        compute='_compute_default_th_stage_id', readonly=False, store=True, required=True)

    @api.depends('project_id')
    def _compute_default_stage(self):
        self.stage_id = self.project_id.type_ids[0].id if self.project_id.type_ids else False
    @api.depends('th_project_id')
    def _compute_default_th_stage_id(self):
        self.th_stage_id = self.th_project_id.type_ids[0].id if self.th_project_id.type_ids else False

    def _get_approvals_to_convert(self):
        to_convert_ids = self.env.context.get('to_convert', [])
        return self.env['approval.request'].browse(to_convert_ids)

    def _get_task_values(self, approval):
        return {
            'name': approval.name,
            'description': approval.reason,
            'project_id': self.th_project_id.id,
            'stage_id': self.th_stage_id.id,
            'partner_id': approval.request_owner_id.partner_id.id,
            'user_ids': False,
        }
    def action_convert(self):
        approvals_to_convert = self._get_approvals_to_convert()

        created_tasks = self.env['th.project.task'].with_context(mail_create_nolog=True).create(
            [self._get_task_values(approval) for approval in approvals_to_convert]
        )

        subtype_id = self.env['ir.model.data']._xmlid_to_res_id('th_project_itc.th_mt_task_new')
        for approval, task in zip(approvals_to_convert, created_tasks):
            # approval.active = False

            approval.sudo().message_post(body=_("Phê duyệt được chuyển đổi thành nhiệm vụ %s", f"<a href='#' data-oe-model='th.project.task' data-oe-id='{task.id}'>{task.name}</a>"))
            approval.sudo().th_task_itc_ids = [(4, task.id)]
            task.sudo().message_post(
                body=_("Nhiệm vụ được tạo từ phê duyệt %s", f"<a href='#' data-oe-model='approval.request' data-oe-id='{approval.id}'>{approval.name}</a>"),
                is_internal=True,
                subtype_id=subtype_id,
            )
            task_attachment_ids = self.env['ir.attachment'].search([('id', '=', approval.message_ids.attachment_ids.ids)])
            for attach in task_attachment_ids:
                attach.copy()
            for attach in task_attachment_ids:
                attach.update({'res_id': task.id,
                               'res_model': 'th.project.task'})
            template = self.env.ref('th_project_approvals.th_project_approvals_mail_template_data1')
            template_ctx = {
                'object': task,
            }
            email_values = {
                'email_from': self.env.user.email_formatted,
            }
            template.with_context(lang=task.partner_id.lang or task.user_id.lang or self.env.user.lang,
                                  **template_ctx).send_mail(task.id, force_send=True, email_values=email_values)

        if len(created_tasks) == 1:
            return {
                'view_mode': 'form',
                'res_model': 'th.project.task',
                'res_id': created_tasks[0].id,
                'views': [(self.env.ref('th_project_itc.th_view_task_form2').id, 'form')],
                'type': 'ir.actions.act_window',
            }
        return {
            'name': _('Converted Tasks'),
            'view_mode': 'tree,form',
            'res_model': 'th_project.task',
            'views': [(self.env.ref('th_project_itc.th_view_task_tree2').id, 'tree'), (self.env.ref('th_project_itc.th_view_task_form2').id, 'form')],
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', created_tasks.ids)],
            'context': {'create': 0}
        }