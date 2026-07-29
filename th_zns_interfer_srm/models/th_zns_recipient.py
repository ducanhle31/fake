from odoo import fields, models, api


class ZnsRecipient(models.Model):
    _inherit = "th.zns.recipient"

    th_tuition_ticket_id = fields.Many2one(comodel_name="th.tuition.ticket", string="Phiếu chăm sóc học phí")
    th_learning_ticket_id = fields.Many2one(comodel_name="th.learning.ticket", string="Phiếu chăm sóc học tập")

    def action_remove_from_campaign(self):
        """Kế thừa: xóa người nhận + gỡ liên kết ticket"""
        for rec in self:
            # gỡ ở học phí
            if rec.sudo().th_tuition_ticket_id:
                rec.th_tuition_ticket_id.sudo().write({"th_zns_campaign_id": False})
            # gỡ ở học tập
            if rec.sudo().th_learning_ticket_id:
                rec.th_learning_ticket_id.sudo().write({"th_zns_campaign_id": False})

        # gọi lại hàm gốc để xóa bản ghi người nhận
        return super().action_remove_from_campaign()
