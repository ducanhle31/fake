from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    th_helpdesk_ticket_ids = fields.One2many("th.helpdesk.ticket", "th_partner_id", string="Phiếu hỗ trợ")
    th_helpdesk_ticket_count = fields.Integer(compute="_compute_th_helpdesk_ticket_count")

    def _compute_th_helpdesk_ticket_count(self):
        Ticket = self.env["th.helpdesk.ticket"]
        for partner in self:
            partner.th_helpdesk_ticket_count = Ticket.search_count([("th_partner_id", "=", partner.id)])

    def action_th_view_helpdesk_tickets(self):
        self.ensure_one()
        action = self.env.ref("th_helpdesk_ce.action_th_helpdesk_ticket").sudo().read()[0]
        action["domain"] = [("th_partner_id", "=", self.id)]
        action["context"] = {"default_th_partner_id": self.id}
        return action
