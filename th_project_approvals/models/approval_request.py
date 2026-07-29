from odoo import  fields, models, api, _

class ThApprovalRequest(models.Model):
    _inherit = "th.custom.approval.request"

    th_task_ids = fields.Many2many(comodel_name="project.task", relation="th_project_approval_ref", string="Nhiệm vụ")
    th_task_itc_ids = fields.Many2many(comodel_name="th.project.task", relation="th_project_itc_approval_ref", string="Nhiệm vụ ITC")

    def th_open_task(self):
        if len(self.th_task_itc_ids) == 1:
            return {
                'view_mode': 'form',
                'res_model': 'th.project.task',
                'res_id': self.th_task_itc_ids.id,
                'views': [(self.env.ref('th_project_itc.th_view_task_form2').id, 'form')],
                'type': 'ir.actions.act_window',
            }
        return {
            'name': _('Nhiệm vụ đã chuyển đổi'),
            'view_mode': 'tree,form',
            'res_model': 'th.project.task',
            'views': [(self.env.ref('th_project_itc.th_view_task_tree2').id, 'tree'),
                      (self.env.ref('th_project_itc.th_view_task_form2').id, 'form')],
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', self.th_task_itc_ids.ids)],
            'context': {'create': 0}
        }

    def action_convert_to_task(self):
        return {
            'name': 'Chuyển thành nhiệm vụ IT',
            'view_mode': 'form',
            'res_model': 'th.approval.convert.wizard',
            'views': [(False, 'form')],
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {**self.env.context, 'to_convert': self.ids},
        }
