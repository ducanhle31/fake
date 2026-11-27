from odoo import fields, models, _
from odoo.exceptions import UserError


class ThHelpdeskAssignWizard(models.TransientModel):
    _name = "th.helpdesk.assign.wizard"
    _description = "TH Helpdesk Assign Wizard"

    th_ticket_ids = fields.Many2many("th.helpdesk.ticket", string="Phiếu hỗ trợ")
    th_user_id = fields.Many2one("res.users", string="Phân công cho", required=True)
    th_note = fields.Text(string="Note")

    def action_th_assign(self):
        tickets = self.th_ticket_ids or self.env["th.helpdesk.ticket"].browse(self.env.context.get("active_ids", []))
        if not tickets:
            raise UserError(_("Không có phiếu hỗ trợ để phân công."))
        tickets.write({"th_user_id": self.th_user_id.id})
        for ticket in tickets:
            body = _("Phiếu hỗ trợ đã được phân công cho %s") % self.th_user_id.display_name
            if self.th_note:
                body += "<br/>%s" % self.th_note
            ticket.message_post(body=body)
        return {"type": "ir.actions.act_window_close"}
