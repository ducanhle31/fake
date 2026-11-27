from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ThHelpdeskRating(models.Model):
    _name = "th.helpdesk.rating"
    _description = "Đánh giá phiếu hỗ trợ"
    _order = "th_rated_date desc, id desc"
    _rec_name = "th_ticket_id"

    th_rating = fields.Selection(
        [("1", "Xuất sắc"), ("2", "Rất tốt"), ("3", "Khá tốt"), ("4", "Tạm hài lòng"), ("5", "Không hài lòng")],
        string="Mức độ hài lòng",
        required=True,
    )
    th_comment = fields.Html(string="Bình luận")
    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Phiếu hỗ trợ", required=True, ondelete="cascade")
    th_team_id = fields.Many2one("th.helpdesk.team.ce", string="Nhóm hỗ trợ")
    th_user_id = fields.Many2one("res.users", string="Phân công cho")
    th_partner_id = fields.Many2one("res.partner", string="Khách hàng")
    th_readonly = fields.Boolean(default=False, string="Readonly")
    th_rated_date = fields.Datetime(default=fields.Datetime.now, string="Ngày đánh giá")

    @api.constrains("th_ticket_id")
    def _check_unique_ticket_rating(self):
        for rec in self:
            if rec.th_ticket_id and self.search_count([
                ("th_ticket_id", "=", rec.th_ticket_id.id),
                ("id", "!=", rec.id),
            ]):
                raise ValidationError(_("Mỗi phiếu hỗ trợ chỉ được có một đánh giá."))

    def _close_rated_tickets(self):
        done_stage = self.env["th.helpdesk.stage"].search([("th_is_done_stage", "=", True)], limit=1)
        if done_stage:
            self.mapped("th_ticket_id").filtered(lambda ticket: ticket.th_stage_id != done_stage).write({
                "th_stage_id": done_stage.id,
            })

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            ticket = rec.th_ticket_id
            if ticket:
                vals = {}
                if not rec.th_team_id:
                    vals["th_team_id"] = ticket.th_team_id.id
                if not rec.th_user_id:
                    vals["th_user_id"] = ticket.th_user_id.id
                if not rec.th_partner_id:
                    vals["th_partner_id"] = ticket.th_partner_id.id
                vals["th_readonly"] = True
                if vals:
                    rec.write(vals)
                rec._close_rated_tickets()
        return records

    def write(self, vals):
        res = super().write(vals)
        if vals.get("th_rating"):
            self._close_rated_tickets()
        return res
