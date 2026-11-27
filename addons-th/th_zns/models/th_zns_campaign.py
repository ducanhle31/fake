from odoo import models, fields, api
import json

class ZnsCampaign(models.Model):
    _name = "th.zns.campaign"
    _description = "Zns Campaign"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Tên chiến dịch", store=True, required=True)
    th_campaign_type = fields.Selection(
        selection=[
            ("schedule", "Lịch học"),
            ("exam", "Thi"),
            ("tuition", "Học phí"),
            ("course_opening", "Mở môn"),
        ],
        string="Loại chiến dịch",
        store=True,
    )
    th_zns_template_id = fields.Many2one(
        comodel_name="th.zns.template", string="Mẫu ZNS", required=True, domain="[('active','=',True), ('state', '=', 'approved')]"
    )
    state = fields.Selection(
        selection=[
            ("draft", "Nháp"),
            ("waiting_internal", "Chờ duyệt nội bộ"),
            ("rejected_internal", "Từ chối nội bộ"),
            ("waiting_inprogress", "Chờ triển khai"),
            ("in_progress", "Đang triển khai"),
            ("done", "Đã hoàn thành"),
        ],
        string="Trạng thái",
        store=True,
        default="draft", tracking=True
    )
    th_expected_costs = fields.Float(string="Chi phí dự kiến", default=0.0, store=True)
    th_actual_costs = fields.Float(string="Chi phí thực tế", default=0.0, store=True)
    th_oa_id = fields.Many2one(comodel_name="th.zalo.account", string="Tài khoản OA", required=True, store=True)
    th_oa_domain = fields.Char(compute='_compute_th_team_and_oa')
    th_team_id = fields.Many2one(comodel_name="th.zns.team", string="Đội nhóm", store=True)
    th_team_domain = fields.Char(compute='_compute_th_team_and_oa')
    th_recipient_ids = fields.One2many(comodel_name="th.zns.recipient", inverse_name="th_campaign_id", string="Danh sách người nhận")
    th_recipient_count = fields.Integer(string="Số người nhận", compute="_compute_recipient_count")
    readonly_domain = fields.Char(compute="_compute_readonly_domain")

    def _compute_readonly_domain(self):
        for rec in self:
            if rec.create_uid.id != self.env.uid:
                rec.readonly_domain = json.dumps([])
            else:
                rec.readonly_domain = False

    def _compute_recipient_count(self):
        for rec in self:
            rec.th_recipient_count = self.env["th.zns.recipient"].search_count([
                ("th_campaign_id", "=", rec.id)
            ])

    # Hàm tính số tiền tạm tính của chiến dịch
    # @api.depends("th_recipient_ids")
    # def _compute_expected_costs(self):
    #     for rec in self:
    #         # Tạm tính chi phí chiến dịch, tính thêm 10% phí VAT
    #         if rec.th_recipient_count > 0:
    #             campaign_cost = rec.th_recipient_count * rec.th_zns_template_id.th_cost_template
    #             rec.th_expected_costs = campaign_cost + campaign_cost * 0.1
    #         else:
    #             rec.th_expected_costs = 0

    def action_view_recipient(self):
        """Mở danh sách người nhận"""
        return {
            "type": "ir.actions.act_window",
            "name": "Người nhận",
            "res_model": "th.zns.recipient",
            "view_mode": "tree,form",
            'target': 'new',
            "domain": [("th_campaign_id", "=", self.id)],
            'context': {
                'default_th_campaign_id': self.id,
                'create': False,
                'edit': False,
            },
        }

    @api.depends('th_team_id')
    def _compute_th_team_and_oa(self):
        for rec in self:
            user = self.env.user
            team_ids = self.env["th.zns.team"].search([
                '|',
                ('th_leader_id', '=', user.id),
                ('th_member_ids', 'in', [user.id])
            ]).ids

            if team_ids:
                domain = [('id', 'in', team_ids)]
                oa_ids = self.env['th.zns.team'].browse(team_ids).mapped('th_oa_ids').ids
            else:
                domain = [('id', '=', False)]
                oa_ids = []

            rec.th_team_domain = json.dumps(domain)
            rec.th_oa_domain = json.dumps([('id', 'in', oa_ids)])
