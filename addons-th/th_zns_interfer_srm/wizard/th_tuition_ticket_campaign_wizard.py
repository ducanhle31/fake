from odoo import models, fields
from odoo.exceptions import ValidationError

class TuitionTicketCampaignWizard(models.TransientModel):
    _name = "th.tuition.ticket.campaign.wizard"
    _description = "Tuition ticket campaign wizard"

    th_zns_campaign_id = fields.Many2one(comodel_name="th.zns.campaign", string="Chiến dịch", domain=[("state","=","draft")])

    # Hàm thêm phiếu chăm sóc học phí vào chiến dịch gửi tin ZNS
    def action_update_tuition_ticket_campaign(self):
        self.ensure_one()
        if self.th_zns_campaign_id.th_recipient_ids.sudo().mapped('th_learning_ticket_id'):
            raise ValidationError("Chiến dịch này đã có phiếu chăm sóc học tập, không thể thêm phiếu chăm sóc học phí!")
        tickets = self.env["th.tuition.ticket"].browse(self.env.context.get("active_ids"))
        for ticket in tickets:
            if ticket.th_zns_campaign_id:
                raise ValidationError("Phiếu bạn chọn đã tồn tại trong chiến dịch khác!")
            self.env['th.zns.recipient'].create({
                "th_campaign_id": self.th_zns_campaign_id.id,
                "th_customer_name": ticket.sudo().th_partner_id.th_student_name,
                "th_phone_number": ticket.sudo().th_partner_id.th_partner_phone,
                "th_address": ticket.sudo().th_partner_id.th_partner_id.street,
                "th_gender_title": ticket.sudo().th_partner_id.th_partner_id.th_gender,
                "th_quantity_amount": ticket.th_amount,
                "th_tuition_ticket_id": ticket.id
            })
        tickets.write({
            "th_zns_campaign_id" : self.th_zns_campaign_id
        })