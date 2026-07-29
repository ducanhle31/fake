from odoo import models, fields, _, api
from odoo.exceptions import UserError


class ThHelpdeskTicketCE(models.Model):
    """Mở rộng th.helpdesk.ticket (CE) với tính năng sửa chữa từ th_maintenance."""

    _inherit = 'th.helpdesk.ticket'

    th_requests_id = fields.Many2one(
        'th.fix.request',
        string="Phiếu sữa chữa",
        ondelete="cascade"
    )
    th_is_maintenance = fields.Boolean(
        default=False,
        compute="_compute_th_is_maintenance_ce"
    )

    @api.depends('th_user_id')
    def _compute_th_is_maintenance_ce(self):
        for rec in self:
            if (rec.th_user_id and rec.th_user_id == self.env.user) or self.user_has_groups(
                    'th_helpdesk_ce.th_helpdesk_group_care_team'):
                rec.th_is_maintenance = True
            else:
                rec.th_is_maintenance = False

    def action_open_maintenance_wizard_ce(self):
        """Mở wizard chuyển sang sửa chữa cho phiếu CE."""
        self.ensure_one()
        return {
            'name': _('Chuyển Sang Sửa Chữa'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.maintenance.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_th_ce_request_id': self.id},
        }
