from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ThHelpdeskRatingWizard(models.TransientModel):
    _name = "th.helpdesk.rating.wizard"
    _description = "TH Helpdesk Rating Wizard"

    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Phiếu hỗ trợ", required=True)
    th_rating_id = fields.Many2one("th.helpdesk.rating", string="Đánh giá hiện tại")
    th_rating = fields.Selection(
        [("1", "Xuất sắc"), ("2", "Rất tốt"), ("3", "Khá tốt"), ("4", "Tạm hài lòng"), ("5", "Không hài lòng")],
        string="Mức độ hài lòng",
        required=True,
    )
    th_comment = fields.Html(string="Bình luận")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        ticket_id = res.get("th_ticket_id") or self.env.context.get("default_th_ticket_id")
        rating_id = res.get("th_rating_id") or self.env.context.get("default_th_rating_id")
        Rating = self.env["th.helpdesk.rating"]
        rating = Rating.browse(rating_id).exists() if rating_id else Rating
        if ticket_id and rating and rating.th_ticket_id.id != ticket_id:
            rating = Rating
        if ticket_id and not rating:
            rating = Rating.search([("th_ticket_id", "=", ticket_id)], limit=1)
        if ticket_id:
            res.setdefault("th_ticket_id", ticket_id)
        if rating:
            res.update({
                "th_rating_id": rating.id,
                "th_rating": rating.th_rating,
                "th_comment": rating.th_comment,
            })
        return res

    def _validate_rating_stage(self):
        for wizard in self:
            if wizard.th_ticket_id.th_ticket_stage != "test":
                raise ValidationError("Chỉ được đánh giá phiếu ở giai đoạn nghiệm thu.")

    def action_th_rate(self):
        self.ensure_one()
        self._validate_rating_stage()
        vals = {
            "th_ticket_id": self.th_ticket_id.id,
            "th_rating": self.th_rating,
            "th_comment": self.th_comment,
            "th_team_id": self.th_ticket_id.th_team_id.id,
            "th_user_id": self.th_ticket_id.th_user_id.id,
            "th_partner_id": self.th_ticket_id.th_partner_id.id,
            "th_rated_date": fields.Datetime.now(),
        }
        rating = self.th_rating_id.filtered(lambda rec: rec.th_ticket_id == self.th_ticket_id)
        if not rating:
            rating = self.env["th.helpdesk.rating"].search([("th_ticket_id", "=", self.th_ticket_id.id)], limit=1)
        if rating:
            rating.write(vals)
        else:
            self.env["th.helpdesk.rating"].create(vals)
        return {"type": "ir.actions.act_window_close"}
