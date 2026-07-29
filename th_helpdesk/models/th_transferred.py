from odoo import fields, models, api

class Transferred(models.Model):
    _name = "th.transferred"
    _description = "Transferred"

    th_transferor_user = fields.Many2one(comodel_name="res.users", string="Transferor", default=lambda self: self.env.user)
    th_transfer_to_id = fields.Many2one(comodel_name="res.users", string="Transfer to" )
    th_transfer_date = fields.Datetime(string="Transfer Date", default=fields.Datetime.now())
    th_reason = fields.Char(string="Reason")
    th_ticket_id = fields.Many2one(comodel_name="helpdesk.ticket", string='Helpdesk Ticket')
    th_team_id = fields.Many2one(comodel_name="helpdesk.team", string='Transfer to team')
    th_type_ticket = fields.Selection(selection=[('external', 'External Help Ticket'), ('internal', 'Internal Help Ticket')], string="Help Ticket Type")
    th_support_area_id = fields.Many2one(comodel_name="th.support.area", string="Khu vực hỗ trợ")
    th_help_category = fields.Many2one(string="Help Category", comodel_name="th.helpdesk.category", domain="[('th_support_area_id', '=?', th_support_area_id)]")
    th_category_characteristic_id = fields.Many2one(comodel_name="th.category.characteristic", string="Đặc điểm danh mục", domain="[('th_helpdesk_category_id', '=?', th_help_category)]")
    th_help_topic = fields.Many2one(string="Help Topic", comodel_name="th.help.topic", domain="[('th_category_characteristic_id', '=?', th_category_characteristic_id)]",)
    th_transfer = fields.Boolean(string="Transfer", default=False)
    th_user_groups = fields.Boolean(string='🛒')

    @api.onchange('th_help_topic')
    def onchange_th_help_topic(self):
        if self.th_help_topic:
            self.th_team_id = self.th_help_topic.th_helpdesk_team.id

    @api.onchange('th_team_id')
    def onchange_th_team_id(self):
        if self.th_help_topic and self.th_team_id and self.th_help_topic.th_helpdesk_team != self.th_team_id:
            self.th_help_topic = False
        if self.th_team_id:
            return {'domain': {'th_transfer_to_id': [('id', 'in', self.th_team_id.member_ids.ids)]}}
        else:
            return {'domain': {'th_transfer_to_id': [(0, '=', 1)]}}

    def action_add(self):
        val = {'th_support_area_id': self.th_support_area_id.id,
               # 'th_type_ticket': self.th_type_ticket,
               'th_help_category': self.th_help_category.id,
               'th_category_characteristic_id': self.th_category_characteristic_id.id,
               'th_help_topic': self.th_help_topic.id,
               'th_user_id': self.th_transfer_to_id.id,
               'team_id': self.th_team_id.id}
        self.th_ticket_id.sudo().write(val)
