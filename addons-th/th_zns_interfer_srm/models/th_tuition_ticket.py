from odoo import models, fields

class TuitionTicket(models.Model):
    _inherit = "th.tuition.ticket"

    th_zns_campaign_id = fields.Many2one(comodel_name="th.zns.campaign", string="Chiến dịch gửi tin ZNS")
    th_state_message_zns = fields.Selection(
        selection=[
            ("-1", "Gửi lên server ZCA thất bại"),
            ("0", "Server ZCA đã tiếp nhận tin ZNS (chờ gửi đến user)"),
            ("1", "Gửi thành công tin ZNS đến người dùng"),
        ],
        string="Trạng thái gửi tin",
        store=True
    )
    th_sending_time = fields.Datetime(string="Thời gian gửi tin", store=True)
    th_receiving_time = fields.Datetime(string="Thời gian nhận tin", store=True)

    # Hàm mở popup thêm phiếu chăm sóc học phí vào chiến dịch gửi tin ZNS trong list view của phiếu chăm sóc học phí
    def action_server_tuition_ticket_campaign(self):
        self.ensure_one()
        return {
            "name":"Thêm người nhận",
            "type":"ir.actions.act_window",
            "res_model":"th.tuition.ticket.campaign.wizard",
            "view_mode":"form",
            "target":"new",
            "context": {
                "default_th_zns_campaign_id": self.th_zns_campaign_id
            }
        }

    # Hàm thêm phiếu chăm sóc học phí vào chiến dịch gửi tin ZNS trong from view của chiến dịch
    def action_add_tuition_ticket_campaign(self):
        for rec in self:
            rec.write({
                "th_zns_campaign_id" : self.env.context.get("default_th_zns_campaign_id")
            })
            self.env['th.zns.recipient'].create({
                "th_campaign_id": rec.th_zns_campaign_id.id,
                "th_customer_name": rec.sudo().th_partner_id.th_student_name,
                "th_phone_number": rec.sudo().th_partner_id.th_partner_phone,
                "th_address": rec.sudo().th_partner_id.th_partner_id.street,
                "th_gender_title": rec.sudo().th_partner_id.th_partner_id.th_gender,
                "th_quantity_amount": rec.th_amount,
                "th_tuition_ticket_id": rec.id
            })