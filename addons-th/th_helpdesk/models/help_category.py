from odoo import fields, models


class HelpdeskCategory(models.Model):
    _name = "th.helpdesk.category"
    _description = "Help Categories"


    name = fields.Char(string="Category name", translate=True)
    th_description = fields.Text(string="Description")
    th_help_topic = fields.One2many(comodel_name="th.help.topic", inverse_name="th_help_category", string="Help Topics")
    color = fields.Integer("Color Index", default=0)
    th_unassigned_tickets = fields.Integer(string='Unassigned Tickets', compute='_compute_th_unassigned_tickets')
    th_categ_of_tthl = fields.Boolean(string="Đánh dấu là của trung tâm học liệu")
    th_support_area_id = fields.Many2one(comodel_name="th.support.area", string="Khu vực hỗ trợ")

    def th_action_create_ticket(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Phiếu hỗ trợ',
            'view_mode': 'form',
            'res_model': 'helpdesk.ticket',
            'target': 'current',
            'context': {'default_th_help_category': self.id,
                        'default_th_support_area_id': self.th_support_area_id.id},
        }

    def action_view_ticket(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_helpdesk.helpdesk_ticket_action_category")
        action['display_name'] = self.name
        return action

    def _compute_th_unassigned_tickets(self):
        ticket_data = self.env['helpdesk.ticket'].read_group([('th_user_id', '=', False),('th_help_category', 'in', self.ids)],['th_help_category'],['th_help_category'])
        mapped_data = dict((data['th_help_category'][0], data['th_help_category_count']) for data in ticket_data)
        for category in self:
            category.th_unassigned_tickets = mapped_data.get(category.id, 0)


class HelpTopic(models.Model):
    _name = "th.help.topic"
    _description = "Help Topics"

    name = fields.Char(string="Topic name", translate=True)
    th_help_category = fields.Many2one(comodel_name="th.helpdesk.category", string="Help Category", ondelete="cascade")
    th_description = fields.Text(string="Description")
    th_helpdesk_team = fields.Many2one(comodel_name="helpdesk.team", string="Helpdesk Team")
    th_category_characteristic_id = fields.Many2one(comodel_name="th.category.characteristic", string="Đặc điểm danh mục")


class HelpProviderUnits(models.Model):
    _name = "th.help.provider.units"
    _description = "Help Provider Units"

    name = fields.Char(string="Title", translate=True)
    th_description = fields.Text(string="Description")
    th_helpdesk_team = fields.Many2one(comodel_name="helpdesk.team", domain=[('th_type_ticket', '=', 'external')], string="Helpdesk Team")
