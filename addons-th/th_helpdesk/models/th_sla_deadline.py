from odoo import fields, models


class SlaDeadline(models.Model):
    _name = "th.sla.deadline"
    _description = "SLA Policies"

    name = fields.Char(required=True, index=True, translate=True)
    team_id = fields.Many2one('helpdesk.team', string='Helpdesk Team', default=False)
    th_type_ticket = fields.Selection(selection=[('external', 'External Help Ticket'), ('internal', 'Internal Help Ticket')], string="Help Ticket Type")
    th_help_category = fields.Many2many(string="Help Category", comodel_name="th.helpdesk.category")
    th_help_topic = fields.Many2many(string="Help Topic", comodel_name="th.help.topic")
    th_hour = fields.Float(string="In")
    th_description = fields.Html(string="Description")
    th_support_area_id = fields.Many2one(comodel_name="th.support.area",
                                                    string="Khu vực hỗ trợ")
    th_category_characteristic_id = fields.Many2one(comodel_name="th.category.characteristic",
                                                    string="Đặc điểm danh mục")
