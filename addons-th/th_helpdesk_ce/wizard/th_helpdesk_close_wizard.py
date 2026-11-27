from odoo import fields, models, _
from odoo.exceptions import UserError


class ThHelpdeskCloseWizard(models.TransientModel):
    _name = "th.helpdesk.close.wizard"
    _description = "TH Helpdesk Close Wizard"

    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Phiếu hỗ trợ", required=True)
    th_stage_id = fields.Many2one("th.helpdesk.stage", string="Giai đoạn đóng", domain=[("th_closed", "=", True)])
    th_reason = fields.Text(string="Lý do đóng", required=True)

    def action_th_close(self):
        self.ensure_one()
        stage = self.th_stage_id or self.env["th.helpdesk.stage"].search([("th_closed", "=", True)], limit=1)
        if not stage:
            raise UserError(_("Chưa cấu hình giai đoạn đóng."))
        self.th_ticket_id.write({"th_stage_id": stage.id})
        self.th_ticket_id.message_post(body=_("Đóng phiếu hỗ trợ: %s") % self.th_reason)
        return {"type": "ir.actions.act_window_close"}
