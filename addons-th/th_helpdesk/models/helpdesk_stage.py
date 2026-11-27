from odoo import models, fields, _, api, exceptions


class HelpdeskStage(models.Model):
    _inherit = 'helpdesk.stage'

    x_is_done_stage = fields.Boolean('Is Done stage')
    x_is_new_stage = fields.Boolean('Is New stage')
    th_ticket_stage = fields.Selection(selection=[('new', 'New'), ('in_progress', 'In Progress'), ('solved', 'Solved'), ('test', 'Test'), ('close', 'Close')], string='Ticket Stage')

    # @api.constrains('team_ids', 'x_is_done_stage', 'x_is_new_stage', 'is_close')
    # def _constrains_helpdesk_stage(self):
    #     stage_data = self.env['helpdesk.stage'].sudo().read_group([('is_close', '=', True)], ['team_ids'], ['team_ids'])
    #     for data in stage_data:
    #         if data.get('team_ids_count', 0) > 1:
    #             raise exceptions.ValidationError(_('No more record for this stage!'))

    @api.constrains('team_ids', 'th_ticket_stage')
    def _constraint_th_ticket_stage(self):
        for rec in self:
            stage_data = self.env['helpdesk.stage'].sudo().read_group([('th_ticket_stage', '!=', False), ('th_ticket_stage', '=', rec.th_ticket_stage)], ['team_ids'], ['team_ids'])
            for data in stage_data:
                if data.get('team_ids_count', 0) > 1:
                    raise exceptions.ValidationError(_('No more record for this stage!'))