from odoo import api, fields, models, _


class OpportunityListPartnerCRM(models.Model):
    _name = "crm.lead.opportunity.list.partner"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Danh sách cơ hội"

    name = fields.Char(string='Tên cơ hội', readonly=True, required=True, default="MỚI", copy=False)
    th_partner_id = fields.Many2one(comodel_name="res.partner", string="Khách hàng", index=True, required=True,
                                    tracking=True)
    th_origin_id = fields.Many2one(comodel_name='th.origin', string="Trường")
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(), tracking=True)
    th_stage_id = fields.Many2one(comodel_name='crm.stage', domain="[('th_type', '=', 'crm'),('th_auto', '=', False)]",
                                  string="Mối quan hệ", tracking=True, readonly=False, store=True)
    crm_lead_id = fields.Many2one(comodel_name="crm.lead")
