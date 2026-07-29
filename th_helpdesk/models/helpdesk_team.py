from odoo import fields, models


class HelpdeskTeam(models.Model):
    _inherit = "helpdesk.team"

    def _domain_th_administrator(self):
        user_ids = self.env['res.users'].search([]).filtered(lambda u: u.has_group('th_helpdesk.group_helpdesk_care_manager'))
        return [('id', 'in', user_ids.ids)]

    th_type_ticket = fields.Selection(selection=[('external', 'External Help Ticket'), ('internal', 'Internal Help Ticket')], default='internal', string="Help Ticket Type", required=1)
    th_administrator = fields.Many2one(comodel_name="res.users", string="Administrator", domain=_domain_th_administrator)
    auto_assignment = fields.Boolean(default=True)
