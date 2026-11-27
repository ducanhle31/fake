from odoo import fields, models, tools


class ThHelpdeskTicketReport(models.Model):
    _name = "th.helpdesk.ticket.report"
    _description = "Phiếu hỗ trợ"
    _auto = False

    th_ticket_id = fields.Many2one("th.helpdesk.ticket", string="Phiếu hỗ trợ", readonly=True)
    th_number = fields.Char(readonly=True)
    name = fields.Char(readonly=True)
    th_team_id = fields.Many2one("th.helpdesk.team.ce", readonly=True)
    th_user_id = fields.Many2one("res.users", readonly=True)
    th_partner_id = fields.Many2one("res.partner", readonly=True)
    th_category_id = fields.Many2one("th.helpdesk.category.ce", readonly=True)
    th_topic_id = fields.Many2one("th.helpdesk.topic", readonly=True)
    th_stage_id = fields.Many2one("th.helpdesk.stage", readonly=True)
    th_ticket_rating = fields.Selection(
        [("1", "Xuất sắc"), ("2", "Rất tốt"), ("3", "Khá tốt"), ("4", "Tạm hài lòng"), ("5", "Không hài lòng")],
        readonly=True,
    )
    th_ticket_type = fields.Selection([("external", "Phiếu hỗ trợ bên ngoài"), ("internal", "Phiếu hỗ trợ nội bộ")], readonly=True)
    th_sla_status = fields.Selection([("none", "Không có SLA"), ("running", "Đang chạy"), ("ok", "Đúng hạn"), ("failed", "Không đúng hạn")], readonly=True)
    th_sla_expired = fields.Boolean(readonly=True)
    th_create_date = fields.Datetime(readonly=True)
    th_closed_date = fields.Datetime(readonly=True)
    th_in_progress_hours = fields.Integer(readonly=True)
    th_transfer_count = fields.Integer(readonly=True)
    th_company_id = fields.Many2one("res.company", readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    t.id AS id,
                    t.id AS th_ticket_id,
                    t.th_number AS th_number,
                    t.name AS name,
                    t.th_team_id AS th_team_id,
                    t.th_user_id AS th_user_id,
                    t.th_partner_id AS th_partner_id,
                    t.th_category_id AS th_category_id,
                    t.th_topic_id AS th_topic_id,
                    t.th_stage_id AS th_stage_id,
                    t.th_ticket_rating AS th_ticket_rating,
                    t.th_ticket_type AS th_ticket_type,
                    t.th_sla_status AS th_sla_status,
                    t.th_sla_expired AS th_sla_expired,
                    t.create_date AS th_create_date,
                    t.th_closed_date AS th_closed_date,
                    t.th_in_progress_hours AS th_in_progress_hours,
                    COALESCE(tr.transfer_count, 0) AS th_transfer_count,
                    t.th_company_id AS th_company_id
                FROM th_helpdesk_ticket t
                LEFT JOIN (
                    SELECT th_ticket_id, COUNT(*) AS transfer_count
                    FROM th_helpdesk_transfer
                    GROUP BY th_ticket_id
                ) tr ON tr.th_ticket_id = t.id
            )
        """ % self._table)
